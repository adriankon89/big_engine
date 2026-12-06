from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.config import get_settings
from app.core.security import PasswordHasher
from app.database import get_db
from app.enums import ModeratorAssignmentStrategy
from app.models.seller_account import SellerAccount
from app.models.user import User
from app.services.auction_appeal_service import AuctionAppealService
from app.services.auction_service import AuctionService
from app.services.auth import AuthService
from app.services.file_storage import LocalFileStorage
from app.services.moderator_assignment_service import ModeratorAssignmentService
from app.services.seller_account_service import SellerAccountService
from app.services.user import UserService
from app.services.wallet_service import WalletService


def get_user_service(db: Annotated[Session, Depends(get_db)]) -> UserService:
    return UserService(db=db, hasher=PasswordHasher())


def get_seller_account_service(
    db: Annotated[Session, Depends(get_db)],
) -> SellerAccountService:
    return SellerAccountService(db=db)


def get_current_seller_account(
    current_user: Annotated[User, Depends(get_current_user)],
    seller_account_service: Annotated[
        SellerAccountService, Depends(get_seller_account_service)
    ],
    seller_account_id: Annotated[int | None, Header(alias="X-Seller-Account-ID")] = None,
) -> SellerAccount:
    accounts = seller_account_service.list_for_user(current_user.id)
    if seller_account_id is not None:
        for account in accounts:
            if account.id == seller_account_id:
                return account
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this seller account",
        )

    if not accounts:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Create or join a seller account before using seller features",
        )
    if len(accounts) > 1:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Set X-Seller-Account-ID to select a seller account",
        )
    return accounts[0]


def get_auction_service(db: Annotated[Session, Depends(get_db)]) -> AuctionService:
    settings = get_settings()
    storage = LocalFileStorage(root=settings.UPLOAD_DIR)
    moderator_assignment = ModeratorAssignmentService(
        db=db,
        strategy=ModeratorAssignmentStrategy(settings.MODERATOR_ASSIGNMENT_STRATEGY),
    )
    return AuctionService(
        db=db, storage=storage, moderator_assignment=moderator_assignment
    )


def get_auth_service(
    user_service: Annotated[UserService, Depends(get_user_service)],
) -> AuthService:
    return AuthService(user_service=user_service, hasher=PasswordHasher())


def get_wallet_service(db: Annotated[Session, Depends(get_db)]) -> WalletService:
    return WalletService(db=db)


def get_auction_appeal_service(
    db: Annotated[Session, Depends(get_db)],
) -> AuctionAppealService:
    return AuctionAppealService(db=db)
