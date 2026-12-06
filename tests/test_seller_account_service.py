import unittest

from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import SellerAccountLimitExceededError
from app.enums import SellerMembershipRole
from app.models.base import Base
from app.models.seller_account import SellerAccount, SellerMembership
from app.models.user import User
from app.services.seller_account_service import SellerAccountService
from app.value_objects.seller_plan import SellerPlan


class SellerAccountServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.user = User(email="owner@example.com", hashed_password="hashed")
        self.db.add(self.user)
        self.db.commit()
        self.service = SellerAccountService(self.db)

    def tearDown(self) -> None:
        self.db.close()
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()

    def test_account_creation_is_explicit_and_assigns_creator_as_owner(self) -> None:
        self.assertEqual(self.service.list_for_user(self.user.id), [])

        account = self.service.create_account(
            user_id=self.user.id,
            name="  Camera store  ",
        )

        self.assertEqual(account.name, "Camera store")
        self.assertEqual(SellerPlan(account.plan), SellerPlan.BROWN)
        self.assertEqual(len(account.memberships), 1)
        self.assertEqual(account.memberships[0].user_id, self.user.id)
        self.assertEqual(
            account.memberships[0].role,
            SellerMembershipRole.OWNER,
        )

    def test_user_can_create_only_one_seller_account(self) -> None:
        self.service.create_account(user_id=self.user.id, name="First store")

        with self.assertRaises(SellerAccountLimitExceededError):
            self.service.create_account(user_id=self.user.id, name="Second store")

        accounts = self.service.list_for_user(self.user.id)
        self.assertEqual(len(accounts), 1)

    def test_membership_in_another_account_does_not_consume_owner_limit(self) -> None:
        other_user = User(
            email="other-owner@example.com",
            hashed_password="hashed",
        )
        self.db.add(other_user)
        self.db.commit()
        other_account = self.service.create_account(
            user_id=other_user.id,
            name="Other store",
        )
        self.db.add(
            SellerMembership(
                seller_account_id=other_account.id,
                user_id=self.user.id,
                role=SellerMembershipRole.MANAGER,
            )
        )
        self.db.commit()

        owned_account = self.service.create_account(
            user_id=self.user.id,
            name="My store",
        )

        self.assertEqual(owned_account.name, "My store")

    def test_database_prevents_owning_multiple_accounts(self) -> None:
        self.service.create_account(user_id=self.user.id, name="First store")
        second_account = SellerAccount(
            name="Second store",
            memberships=[
                SellerMembership(
                    user_id=self.user.id,
                    role=SellerMembershipRole.OWNER,
                )
            ],
        )
        self.db.add(second_account)

        with self.assertRaises(IntegrityError):
            self.db.commit()
        self.db.rollback()


if __name__ == "__main__":
    unittest.main()
