from enum import Enum


class SellerPlan(str, Enum):
    BROWN = "brown"
    SILVER = "silver"
    GOLD = "gold"
    PLATINUM = "platinum"

    @property
    def max_images_per_auction(self) -> int:
        return _SELLER_PLAN_IMAGE_LIMITS[self]


_SELLER_PLAN_IMAGE_LIMITS: dict[SellerPlan, int] = {
    SellerPlan.BROWN: 5,
    SellerPlan.SILVER: 10,
    SellerPlan.GOLD: 15,
    SellerPlan.PLATINUM: 20,
}
