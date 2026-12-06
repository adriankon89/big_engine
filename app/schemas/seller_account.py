from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.enums import SellerAccountStatus
from app.value_objects.seller_plan import SellerPlan


class SellerAccountCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, name: str) -> str:
        normalized_name = name.strip()
        if not normalized_name:
            raise ValueError("A seller account name is required")
        return normalized_name


class SellerAccountRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    plan: SellerPlan
    status: SellerAccountStatus
    created_at: datetime
