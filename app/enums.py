from enum import Enum


class UserStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"


class Role(str, Enum):
    ADMIN = "admin"
    MODERATOR = "moderator"
    USER = "user"
    GUEST = "guest"


class WalletStatus(str, Enum):
    ACTIVE = "active"
    BLOCKED = "blocked"


class SellerAccountStatus(str, Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"


class SellerMembershipRole(str, Enum):
    OWNER = "owner"
    MANAGER = "manager"


# Filters sorting


class SortOrder(str, Enum):
    ASC = "asc"
    DESC = "desc"


class UserSortBy(str, Enum):
    ID = "id"
    EMAIL = "email"
    BALANCE = "balance"
    CREATED_AT = "created_at"


class ModeratorSortBy(str, Enum):
    ID = "id"
    EMAIL = "email"
    CREATED_AT = "created_at"


class AuctionSortBy(str, Enum):
    ID = "id"
    TITLE = "title"
    START_TIME = "start_time"
    END_TIME = "end_time"
    CREATED_AT = "created_at"


class AuctionStatus(str, Enum):
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    OPEN = "open"
    CLOSED = "closed"
    CANCELLED = "cancelled"


class VerificationStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    MANUAL_REVIEW = "manual_review"


class RejectionSource(str, Enum):
    USER = "user"
    AI = "ai"
    MODERATOR = "moderator"


class ModeratorAssignmentStrategy(str, Enum):
    ROUND_ROBIN = "round_robin"
    LEAST_ASSIGNED = "least_assigned"


class AppealStatus(str, Enum):
    OPEN = "open"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


class AppealReasonCode(str, Enum):
    INCORRECT_DETAILS = "incorrect_details"
    POLICY_VIOLATION = "policy_violation"
    DUPLICATE_AUCTION = "duplicate_auction"
    FRAUD_SUSPECTED = "fraud_suspected"
    OTHER = "other"
