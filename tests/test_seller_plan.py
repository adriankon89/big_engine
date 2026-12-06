import unittest
from datetime import UTC, datetime
from io import BytesIO
from unittest.mock import MagicMock

from fastapi import UploadFile
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.exceptions import UploadValidationError
from app.core.upload_validation import IMAGE_UPLOAD_POLICY, validate_uploads
from app.enums import Role, SellerAccountStatus, UserStatus
from app.models.seller_account import SellerAccount
from app.models.user import User
from app.schemas.user import UserResponse
from app.services.auction_service import AuctionService
from app.value_objects.seller_plan import SellerPlan


class SellerPlanTests(unittest.TestCase):
    def test_image_limits_allow_exact_cap_and_reject_one_over(self) -> None:
        expected_limits = {
            SellerPlan.BROWN: 5,
            SellerPlan.SILVER: 10,
            SellerPlan.GOLD: 15,
            SellerPlan.PLATINUM: 20,
        }

        for plan, expected_limit in expected_limits.items():
            with self.subTest(plan=plan):
                limit = plan.max_images_per_auction
                self.assertEqual(limit, expected_limit)
                self.assertEqual(
                    SellerPlan(plan.value).max_images_per_auction,
                    expected_limit,
                )

                uploads = [self._image_upload() for _ in range(limit)]
                validate_uploads(
                    uploads,
                    policy=IMAGE_UPLOAD_POLICY,
                    max_files=limit,
                )

                uploads.append(self._image_upload())
                with self.assertRaisesRegex(
                    UploadValidationError,
                    f"A maximum of {limit} files is allowed.",
                ):
                    validate_uploads(
                        uploads,
                        policy=IMAGE_UPLOAD_POLICY,
                        max_files=limit,
                    )

    def test_user_response_does_not_expose_seller_plan(self) -> None:
        user = User(
            id=1,
            email="seller@example.com",
            created_at=datetime.now(UTC),
            role=Role.USER,
            status=UserStatus.ACTIVE,
        )

        response = UserResponse.model_validate(user)

        self.assertFalse(hasattr(response, "seller_plan"))

    def test_new_seller_account_defaults_to_brown(self) -> None:
        engine = create_engine("sqlite://")
        SellerAccount.__table__.create(engine)

        with Session(engine) as session:
            account = SellerAccount(name="Seller")
            session.add(account)
            session.commit()
            session.refresh(account)

            self.assertEqual(SellerPlan(account.plan), SellerPlan.BROWN)

    def test_auction_limit_comes_from_seller_account_plan(self) -> None:
        expected_limits = {
            SellerPlan.BROWN: 10,
            SellerPlan.SILVER: 20,
            SellerPlan.GOLD: 30,
            SellerPlan.PLATINUM: 50,
        }

        for plan, expected_limit in expected_limits.items():
            with self.subTest(plan=plan):
                account = SellerAccount(
                    id=1,
                    name="Seller",
                    plan=plan,
                    status=SellerAccountStatus.ACTIVE,
                )
                db = MagicMock()
                db.scalar.return_value = expected_limit

                service = AuctionService(
                    db=db,
                    storage=MagicMock(),
                    moderator_assignment=MagicMock(),
                )

                with self.assertRaisesRegex(
                    UploadValidationError,
                    f"A maximum of {expected_limit} auctions is allowed",
                ):
                    service.create(
                        payload=MagicMock(),
                        images=[],
                        seller_account=account,
                        created_by_user_id=1,
                    )

                db.add.assert_not_called()

    def test_auction_image_limit_comes_from_seller_account_plan(self) -> None:
        storage = MagicMock()
        service = AuctionService(
            db=MagicMock(),
            storage=storage,
            moderator_assignment=MagicMock(),
        )
        account = SellerAccount(
            id=1,
            name="Basic seller",
            plan=SellerPlan.BROWN,
            status=SellerAccountStatus.ACTIVE,
        )

        with self.assertRaisesRegex(
            UploadValidationError,
            "A maximum of 5 files is allowed.",
        ):
            service.create(
                payload=MagicMock(),
                images=[MagicMock() for _ in range(6)],
                seller_account=account,
                created_by_user_id=1,
            )

        storage.save.assert_not_called()

    @staticmethod
    def _image_upload() -> UploadFile:
        return UploadFile(
            filename="image.jpg",
            file=BytesIO(b"\xff\xd8\xffimage-data"),
        )


if __name__ == "__main__":
    unittest.main()
