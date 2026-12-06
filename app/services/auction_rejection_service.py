from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import AuctionRejectionConflictError
from app.enums import RejectionSource, UserStatus, VerificationStatus
from app.models.auction import Auction
from app.models.auction_rejection import AuctionRejection
from app.models.user import User

UTC = UTC


class AuctionRejectionService:
    REJECTION_LIMIT = 3
    REJECTION_WINDOW = timedelta(days=7)

    def __init__(self, db: Session) -> None:
        self.db = db

    def reject_auction(
        self,
        auction_id: int,
        source: RejectionSource,
        reason: str,
        expected_status: VerificationStatus,
        rejected_by_id: int | None = None,
    ) -> Auction | None:
        try:
            auction = self.db.scalar(
                select(Auction)
                .where(Auction.id == auction_id)
                .with_for_update()
                .execution_options(populate_existing=True)
            )
            if auction is None:
                self.db.rollback()
                return None

            seller = self.db.scalar(
                select(User).where(User.id == auction.seller_id).with_for_update()
            )
            if seller is None:
                raise ValueError(f"Seller {auction.seller_id} not found")
            if auction._verification_status != expected_status:
                raise AuctionRejectionConflictError(
                    f"Auction must be {expected_status.value} before rejection"
                )

            now = datetime.now(UTC)
            rejection = AuctionRejection.create(
                auction_id=auction.id,
                seller_id=auction.seller_id,
                source=source,
                rejected_by_id=rejected_by_id,
                reason=reason,
                rejected_at=now,
            )
            auction.reject()
            self.db.add(rejection)
            self.db.flush()

            recent_rejection_count = self._count_recent_rejections_for_seller(
                seller.id, now
            )
            if (
                recent_rejection_count >= self.REJECTION_LIMIT
                and seller.status != UserStatus.SUSPENDED
            ):
                seller.status = UserStatus.SUSPENDED
                seller.token_version += 1

            self.db.commit()
            self.db.refresh(auction)
            return auction
        except Exception:
            self.db.rollback()
            raise

    def _count_recent_rejections_for_seller(
        self, seller_id: int, now: datetime
    ) -> int:
        return (
            self.db.scalar(
                select(func.count(AuctionRejection.id)).where(
                    AuctionRejection.seller_id == seller_id,
                    AuctionRejection.rejected_at >= now - self.REJECTION_WINDOW,
                )
            )
            or 0
        )
