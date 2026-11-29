from datetime import UTC, datetime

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
from sqlalchemy.orm import Mapped, mapped_column

from app.enums import RejectionSource
from app.models.base import Base


class AuctionRejection(Base):
    __tablename__ = "auction_rejections"
    __table_args__ = (
        Index("ix_auction_rejections_seller_rejected_at", "seller_id", "rejected_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    auction_id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        ForeignKey("auctions.id", ondelete="CASCADE"),
        nullable=False,
    )
    seller_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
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
