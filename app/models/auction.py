from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.enums import AuctionStatus, RejectionSource, VerificationStatus
from app.models.base import Base

if TYPE_CHECKING:
    from app.models.auction_appeal import AuctionAppeal
    from app.models.auction_image import AuctionImage
    from app.models.auction_rejection import AuctionRejection

UTC = UTC


class Auction(Base):
    __tablename__ = "auctions"

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"), primary_key=True
    )
    seller_account_id: Mapped[int] = mapped_column(
        ForeignKey("seller_accounts.id"), index=True
    )
    created_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    starting_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    minimum_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    current_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=True)
    bid_increment: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=True)
    _status: Mapped[AuctionStatus] = mapped_column(
        "status",
        SQLEnum(AuctionStatus),
        default=AuctionStatus.DRAFT,
        nullable=False,
    )
    _verification_status: Mapped[VerificationStatus] = mapped_column(
        "verification_status",
        Enum(VerificationStatus),
        default=VerificationStatus.PENDING,
        nullable=False,
    )
    review_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    moderator_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True, index=True
    )
    currency: Mapped[str] = mapped_column(String(3), default="PLN")
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    winner_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True, index=True
    )
    version: Mapped[int] = mapped_column(default=1, server_default="1", nullable=False)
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

    images: Mapped[list["AuctionImage"]] = relationship(back_populates="auction")
    appeal: Mapped["AuctionAppeal | None"] = relationship(
        back_populates="auction",
        uselist=False,
        cascade="all, delete-orphan",
    )
    rejections: Mapped[list["AuctionRejection"]] = relationship(
        back_populates="auction",
        cascade="all, delete-orphan",
        order_by="AuctionRejection.rejected_at, AuctionRejection.id",
    )

    @property
    def status(self) -> AuctionStatus:
        return self._status

    @property
    def verification_status(self) -> VerificationStatus:
        return self._verification_status

    @property
    def rejection_reason(self) -> str | None:
        latest_rejection = self.rejections[-1] if self.rejections else None
        return latest_rejection.reason if latest_rejection is not None else None

    @property
    def rejection_source(self) -> RejectionSource | None:
        latest_rejection = self.rejections[-1] if self.rejections else None
        return latest_rejection.source if latest_rejection is not None else None

    @property
    def rejected_by_id(self) -> int | None:
        latest_rejection = self.rejections[-1] if self.rejections else None
        return latest_rejection.rejected_by_id if latest_rejection is not None else None

    @property
    def allow_appeal(self) -> bool:
        if self.appeal is not None:
            return False

        created_at = self.created_at
        if created_at is None:
            return False
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=UTC)

        return datetime.now(UTC) - created_at < timedelta(days=30)

    def reject(self) -> None:
        self._verification_status = VerificationStatus.REJECTED

    def mark_for_manual_review(self, reason: str) -> None:
        self._verification_status = VerificationStatus.MANUAL_REVIEW
        self.review_reason = reason

    def approve_manual_review(self, moderator_id: int, reason: str) -> None:
        if self._verification_status != VerificationStatus.MANUAL_REVIEW:
            raise ValueError("Only auctions in manual review can be approved")

        self._verification_status = VerificationStatus.APPROVED
        self.review_reason = reason
        self.moderator_id = moderator_id
