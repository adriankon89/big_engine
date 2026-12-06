import unittest
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import create_engine, event, func, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import AuctionRejectionConflictError
from app.enums import (
    AuctionStatus,
    RejectionSource,
    Role,
    SellerAccountStatus,
    SellerMembershipRole,
    UserStatus,
    VerificationStatus,
)
from app.models.auction import Auction
from app.models.auction_rejection import AuctionRejection
from app.models.base import Base
from app.models.seller_account import SellerAccount, SellerMembership
from app.models.user import User
from app.services.auction_rejection_service import AuctionRejectionService


class AuctionRejectionServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.seller_user = User(
            email="seller@example.com",
            hashed_password="hashed",
            role=Role.USER,
            status=UserStatus.ACTIVE,
        )
        self.seller = SellerAccount(
            name="Seller",
            status=SellerAccountStatus.ACTIVE,
        )
        self.db.add_all([self.seller_user, self.seller])
        self.db.flush()
        self.db.add(
            SellerMembership(
                seller_account_id=self.seller.id,
                user_id=self.seller_user.id,
                role=SellerMembershipRole.OWNER,
            )
        )
        self.db.flush()

    def tearDown(self) -> None:
        self.db.close()
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()

    def test_third_rejection_in_rolling_week_suspends_seller(self) -> None:
        now = datetime.now(UTC)
        for days_ago in (1, 6):
            auction = self._auction(VerificationStatus.REJECTED)
            self.db.add(auction)
            self.db.flush()
            self.db.add(
                AuctionRejection(
                    auction_id=auction.id,
                    seller_account_id=self.seller.id,
                    source=RejectionSource.AI,
                    reason="Earlier rejection",
                    rejected_at=now - timedelta(days=days_ago),
                )
            )
        auction = self._auction(VerificationStatus.PENDING)
        self.db.add(auction)
        self.db.commit()
        original_token_version = self.seller_user.token_version

        rejected = AuctionRejectionService(self.db).reject_auction(
            auction_id=auction.id,
            source=RejectionSource.AI,
            reason="Current rejection",
            expected_status=VerificationStatus.PENDING,
        )

        self.assertIsNotNone(rejected)
        self.assertEqual(rejected.verification_status, VerificationStatus.REJECTED)
        self.assertEqual(rejected.rejection_reason, "Current rejection")
        self.assertEqual(rejected.rejection_source, RejectionSource.AI)
        self.assertEqual(self.seller.status, SellerAccountStatus.SUSPENDED)
        self.assertEqual(self.seller_user.status, UserStatus.ACTIVE)
        self.assertEqual(self.seller_user.token_version, original_token_version)
        self.assertEqual(self._recent_rejection_count(), 3)

    def test_rejections_older_than_seven_days_do_not_count(self) -> None:
        old_auction = self._auction(VerificationStatus.REJECTED)
        recent_auction = self._auction(VerificationStatus.REJECTED)
        current_auction = self._auction(VerificationStatus.PENDING)
        self.db.add_all([old_auction, recent_auction, current_auction])
        self.db.flush()
        now = datetime.now(UTC)
        self.db.add_all(
            [
                AuctionRejection(
                    auction_id=old_auction.id,
                    seller_account_id=self.seller.id,
                    source=RejectionSource.AI,
                    reason="Old rejection",
                    rejected_at=now - timedelta(days=8),
                ),
                AuctionRejection(
                    auction_id=recent_auction.id,
                    seller_account_id=self.seller.id,
                    source=RejectionSource.MODERATOR,
                    rejected_by_id=2,
                    reason="Recent rejection",
                    rejected_at=now - timedelta(days=6),
                ),
            ]
        )
        self.db.commit()

        AuctionRejectionService(self.db).reject_auction(
            auction_id=current_auction.id,
            source=RejectionSource.AI,
            reason="Current rejection",
            expected_status=VerificationStatus.PENDING,
        )

        self.assertEqual(self.seller.status, SellerAccountStatus.ACTIVE)
        self.assertEqual(self._recent_rejection_count(), 2)

    def test_rejection_from_unexpected_state_is_not_recorded(self) -> None:
        auction = self._auction(VerificationStatus.APPROVED)
        self.db.add(auction)
        self.db.commit()

        with self.assertRaises(AuctionRejectionConflictError):
            AuctionRejectionService(self.db).reject_auction(
                auction_id=auction.id,
                source=RejectionSource.AI,
                reason="Should not be recorded",
                expected_status=VerificationStatus.PENDING,
            )

        self.assertEqual(self._recent_rejection_count(), 0)
        self.assertEqual(self.seller.status, SellerAccountStatus.ACTIVE)

    def test_manual_review_rejection_records_moderator(self) -> None:
        auction = self._auction(VerificationStatus.MANUAL_REVIEW)
        self.db.add(auction)
        self.db.commit()

        rejected = AuctionRejectionService(self.db).reject_auction(
            auction_id=auction.id,
            source=RejectionSource.MODERATOR,
            reason="Policy violation",
            expected_status=VerificationStatus.MANUAL_REVIEW,
            rejected_by_id=self.seller_user.id,
        )

        self.assertIsNotNone(rejected)
        self.assertEqual(rejected.rejection_source, RejectionSource.MODERATOR)
        self.assertEqual(rejected.rejected_by_id, self.seller_user.id)

    def test_rejection_properties_batch_load_history(self) -> None:
        auctions = [
            self._auction(VerificationStatus.REJECTED),
            self._auction(VerificationStatus.REJECTED),
        ]
        self.db.add_all(auctions)
        self.db.flush()
        for index, auction in enumerate(auctions):
            self.db.add(
                AuctionRejection.create(
                    auction_id=auction.id,
                    seller_account_id=self.seller.id,
                    source=RejectionSource.AI,
                    reason=f"Reason {index}",
                )
            )
        self.db.commit()
        auction_ids = [auction.id for auction in auctions]
        self.db.expire_all()

        statements: list[str] = []

        def capture_selects(
            connection, cursor, statement, parameters, context, executemany
        ):
            if statement.lstrip().upper().startswith("SELECT"):
                statements.append(statement)

        event.listen(self.engine, "before_cursor_execute", capture_selects)
        try:
            loaded_auctions = self.db.scalars(
                select(Auction)
                .options(selectinload(Auction.rejections))
                .where(Auction.id.in_(auction_ids))
            ).all()
            reasons = [auction.rejection_reason for auction in loaded_auctions]
        finally:
            event.remove(self.engine, "before_cursor_execute", capture_selects)

        self.assertEqual(sorted(reasons), ["Reason 0", "Reason 1"])
        self.assertEqual(len(statements), 2)

    def _recent_rejection_count(self) -> int:
        return self.db.scalar(
            select(func.count(AuctionRejection.id)).where(
                AuctionRejection.seller_account_id == self.seller.id,
                AuctionRejection.rejected_at >= datetime.now(UTC) - timedelta(days=7),
            )
        )

    def _auction(self, verification_status: VerificationStatus) -> Auction:
        now = datetime.now(UTC)
        return Auction(
            seller_account_id=self.seller.id,
            created_by_user_id=self.seller_user.id,
            title="Test auction",
            description="Test description",
            starting_price=Decimal("1.00"),
            minimum_price=Decimal("1.00"),
            starts_at=now,
            ends_at=now + timedelta(days=1),
            _status=AuctionStatus.DRAFT,
            _verification_status=verification_status,
        )


if __name__ == "__main__":
    unittest.main()
