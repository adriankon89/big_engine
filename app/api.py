from fastapi import APIRouter

from app.routers import (
    auctions,
    auth,
    bids,
    health,
    moderation,
    seller_accounts,
    users,
    wallets,
)

router = APIRouter()
router.include_router(health.router, tags=["Health"])
router.include_router(auth.router, tags=["Auth"])
router.include_router(users.router, tags=["Users"])
router.include_router(seller_accounts.router, tags=["Seller accounts"])
router.include_router(wallets.router, tags=["Wallets"])
router.include_router(auctions.router, tags=["Auctions"])
router.include_router(bids.router, tags=["Bids"])
router.include_router(moderation.router, tags=["Moderation"])
