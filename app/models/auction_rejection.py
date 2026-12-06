from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.enums import RejectionSource
from app.models.base import Base

if TYPE_CHECKING:
    from app.models.auction import Auction


class AuctionRejection(Base):
    __tablename__ = "auction_rejections"
    __table_args__ = (
        Index(
            "ix_auction_rejections_seller_account_rejected_at",
            "seller_account_id",
            "rejected_at",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    auction_id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        ForeignKey("auctions.id", ondelete="CASCADE"),
        nullable=False,
    )
    seller_account_id: Mapped[int] = mapped_column(
        ForeignKey("seller_accounts.id"), nullable=False
    )
    source: Mapped[RejectionSource] = mapped_column(
        Enum(RejectionSource, name="rejectionsource"), nullable=False
    )
    rejected_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    rejected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
        nullable=False,
    )
    auction: Mapped["Auction"] = relationship(back_populates="rejections")

    @classmethod
    def create(
        cls,
        *,
        auction_id: int,
        seller_account_id: int,
        source: RejectionSource,
        reason: str,
        rejected_by_id: int | None = None,
        rejected_at: datetime | None = None,
    ) -> "AuctionRejection":
        normalized_reason = reason.strip()
        if not normalized_reason:
            raise ValueError("A rejection reason is required")
        if (
            source in (RejectionSource.USER, RejectionSource.MODERATOR)
            and rejected_by_id is None
        ):
            raise ValueError("A human rejection requires rejected_by_id")
        if source == RejectionSource.AI and rejected_by_id is not None:
            raise ValueError("An AI rejection cannot have rejected_by_id")

        return cls(
            auction_id=auction_id,
            seller_account_id=seller_account_id,
            source=source,
            rejected_by_id=rejected_by_id,
            reason=normalized_reason,
            rejected_at=rejected_at or datetime.now(UTC),
        )
