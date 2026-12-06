from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.enums import SellerAccountStatus, SellerMembershipRole
from app.models.base import Base
from app.value_objects.seller_plan import SellerPlan

if TYPE_CHECKING:
    from app.models.user import User


class SellerAccount(Base):
    __tablename__ = "seller_accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    plan: Mapped[SellerPlan] = mapped_column(
        String(20),
        default=SellerPlan.BROWN,
        server_default=SellerPlan.BROWN.value,
        nullable=False,
    )
    status: Mapped[SellerAccountStatus] = mapped_column(
        String(20),
        default=SellerAccountStatus.ACTIVE,
        server_default=SellerAccountStatus.ACTIVE.value,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        default=lambda: datetime.now(UTC),
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=lambda: datetime.now(UTC),
    )

    memberships: Mapped[list["SellerMembership"]] = relationship(
        back_populates="seller_account",
        cascade="all, delete-orphan",
    )


class SellerMembership(Base):
    __tablename__ = "seller_memberships"
    __table_args__ = (
        Index(
            "uq_seller_memberships_owner_user_id",
            "user_id",
            unique=True,
            postgresql_where=text("role = 'owner'"),
            sqlite_where=text("role = 'owner'"),
        ),
    )

    seller_account_id: Mapped[int] = mapped_column(
        ForeignKey("seller_accounts.id", ondelete="CASCADE"),
        primary_key=True,
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    role: Mapped[SellerMembershipRole] = mapped_column(
        String(20),
        default=SellerMembershipRole.OWNER,
        server_default=SellerMembershipRole.OWNER.value,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        default=lambda: datetime.now(UTC),
    )

    seller_account: Mapped[SellerAccount] = relationship(
        back_populates="memberships"
    )
    user: Mapped["User"] = relationship(back_populates="seller_memberships")
