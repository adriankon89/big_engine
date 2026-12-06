from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.auth.dependencies import get_current_user
from app.dependencies import get_seller_account_service
from app.models.seller_account import SellerAccount
from app.models.user import User
from app.schemas.seller_account import SellerAccountCreate, SellerAccountRead
from app.services.seller_account_service import SellerAccountService

router = APIRouter(prefix="/seller-accounts")


@router.post(
    "",
    response_model=SellerAccountRead,
    status_code=status.HTTP_201_CREATED,
)
def create_seller_account(
    payload: SellerAccountCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    seller_account_service: Annotated[
        SellerAccountService, Depends(get_seller_account_service)
    ],
) -> SellerAccount:
    return seller_account_service.create_account(
        user_id=current_user.id,
        name=payload.name,
    )


@router.get(
    "",
    response_model=list[SellerAccountRead],
    status_code=status.HTTP_200_OK,
)
def list_seller_accounts(
    current_user: Annotated[User, Depends(get_current_user)],
    seller_account_service: Annotated[
        SellerAccountService, Depends(get_seller_account_service)
    ],
) -> list[SellerAccount]:
    return seller_account_service.list_for_user(current_user.id)
