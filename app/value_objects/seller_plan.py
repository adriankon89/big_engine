from enum import Enum


class SellerPlan(str, Enum):
    BROWN = "brown"
    SILVER = "silver"
    GOLD = "gold"
    PLATINUM = "platinum"

    @property
    def max_images_per_auction(self) -> int:
        return _SELLER_PLAN_IMAGE_LIMITS[self]

    @property
    def max_auctions_per_seller_account(self) -> int:
        return _SELLER_PLAN_AUCTION_LIMITS[self]


_SELLER_PLAN_IMAGE_LIMITS: dict[SellerPlan, int] = {
    SellerPlan.BROWN: 5,
    SellerPlan.SILVER: 10,
    SellerPlan.GOLD: 15,
    SellerPlan.PLATINUM: 20,
}

_SELLER_PLAN_AUCTION_LIMITS: dict[SellerPlan, int] = {
    SellerPlan.BROWN: 10,
    SellerPlan.SILVER: 20,
    SellerPlan.GOLD: 30,
    SellerPlan.PLATINUM: 50,
}
