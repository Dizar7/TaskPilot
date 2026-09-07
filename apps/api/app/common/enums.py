from enum import StrEnum


class Role(StrEnum):
    EMPLOYEE = "EMPLOYEE"
    APPROVER = "APPROVER"
    ADMIN = "ADMIN"


UserRole = Role


class RequestType(StrEnum):
    PURCHASE = "PURCHASE"
    VACATION = "VACATION"
    EQUIPMENT = "EQUIPMENT"
    GENERAL = "GENERAL"


class RequestStatus(StrEnum):
    DRAFT = "DRAFT"
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"


class EmbeddingStatus(StrEnum):
    PENDING = "PENDING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
