from datetime import UTC, datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.enums import Role, UserStatus
from app.models.base import Base

UTC = UTC


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    status: Mapped[UserStatus] = mapped_column(
        String(50), default=UserStatus.ACTIVE, server_default=UserStatus.ACTIVE
    )
    role: Mapped[Role] = mapped_column(String(50), default=Role.USER)
    token_version: Mapped[int] = mapped_column(
        default=1, server_default="1", nullable=False
    )
    hashed_password: Mapped[str] = mapped_column(String(200))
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

    wallet: Mapped["Wallet | None"] = relationship(
        "Wallet", back_populates="user", uselist=False
    )
    seller_memberships: Mapped[list["SellerMembership"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
