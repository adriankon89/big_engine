from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import SellerAccountLimitExceededError
from app.enums import SellerMembershipRole
from app.models.seller_account import SellerAccount, SellerMembership
from app.value_objects.seller_plan import SellerPlan


class SellerAccountService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_account(self, *, user_id: int, name: str) -> SellerAccount:
        normalized_name = name.strip()
        if not normalized_name:
            raise ValueError("A seller account name is required")

        owner_membership = select(SellerMembership.seller_account_id).where(
            SellerMembership.user_id == user_id,
            SellerMembership.role == SellerMembershipRole.OWNER,
        )
        if self.db.scalar(owner_membership) is not None:
            raise SellerAccountLimitExceededError()

        account = SellerAccount(
            name=normalized_name,
            plan=SellerPlan.BROWN,
            memberships=[
                SellerMembership(
                    user_id=user_id,
                    role=SellerMembershipRole.OWNER,
                )
            ],
        )
        try:
            self.db.add(account)
            self.db.commit()
        except IntegrityError as error:
            self.db.rollback()
            if self.db.scalar(owner_membership) is not None:
                raise SellerAccountLimitExceededError() from error
            raise
        self.db.refresh(account)
        return account

    def list_for_user(self, user_id: int) -> list[SellerAccount]:
        statement = (
            select(SellerAccount)
            .join(SellerMembership)
            .where(SellerMembership.user_id == user_id)
            .order_by(SellerAccount.id)
        )
        return list(self.db.scalars(statement).all())

    def is_member(self, *, user_id: int, seller_account_id: int) -> bool:
        statement = select(SellerMembership.seller_account_id).where(
            SellerMembership.user_id == user_id,
            SellerMembership.seller_account_id == seller_account_id,
        )
        return self.db.scalar(statement) is not None
