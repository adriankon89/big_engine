from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import AuctionRejectionConflictError
from app.enums import RejectionSource, SellerAccountStatus, VerificationStatus
from app.models.auction import Auction
from app.models.auction_rejection import AuctionRejection
from app.models.seller_account import SellerAccount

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

            seller_account = self.db.scalar(
                select(SellerAccount)
                .where(SellerAccount.id == auction.seller_account_id)
                .with_for_update()
            )
            if seller_account is None:
                raise ValueError(
                    f"Seller account {auction.seller_account_id} not found"
                )
            if auction._verification_status != expected_status:
                raise AuctionRejectionConflictError(
                    f"Auction must be {expected_status.value} before rejection"
                )

            now = datetime.now(UTC)
            rejection = AuctionRejection.create(
                auction_id=auction.id,
                seller_account_id=auction.seller_account_id,
                source=source,
                rejected_by_id=rejected_by_id,
                reason=reason,
                rejected_at=now,
            )
            auction.reject()
            self.db.add(rejection)
            self.db.flush()

            recent_rejection_count = self._count_recent_rejections_for_seller_account(
                seller_account.id, now
            )
            if (
                recent_rejection_count >= self.REJECTION_LIMIT
                and SellerAccountStatus(seller_account.status)
                != SellerAccountStatus.SUSPENDED
            ):
                seller_account.status = SellerAccountStatus.SUSPENDED

            self.db.commit()
            self.db.refresh(auction)
            return auction
        except Exception:
            self.db.rollback()
            raise

    def _count_recent_rejections_for_seller_account(
        self, seller_account_id: int, now: datetime
    ) -> int:
        return (
            self.db.scalar(
                select(func.count(AuctionRejection.id)).where(
                    AuctionRejection.seller_account_id == seller_account_id,
                    AuctionRejection.rejected_at >= now - self.REJECTION_WINDOW,
                )
            )
            or 0
        )
