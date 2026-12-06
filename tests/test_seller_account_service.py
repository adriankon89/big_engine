import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.enums import SellerMembershipRole
from app.models.base import Base
from app.models.seller_account import SellerAccount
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

    def test_user_can_belong_to_multiple_seller_accounts(self) -> None:
        first = self.service.create_account(
            user_id=self.user.id,
            name="First store",
        )
        second = self.service.create_account(
            user_id=self.user.id,
            name="Second store",
        )

        accounts = self.service.list_for_user(self.user.id)

        self.assertEqual([account.id for account in accounts], [first.id, second.id])


if __name__ == "__main__":
    unittest.main()
