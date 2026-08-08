import uuid, enum
from sqlalchemy import Column, String, Boolean, Enum
from sqlalchemy.dialects.postgresql import UUID
from app.db.base import Base, TimestampMixin


class UserRole(str, enum.Enum):
    NURSE = "NURSE"
    DOCTOR = "DOCTOR"
    ADMIN = "ADMIN"


class User(Base, TimestampMixin):
    __tablename__ = "users"
    id              = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email           = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name       = Column(String(100), nullable=False)
    role            = Column(Enum(UserRole), nullable=False, index=True)
    ward            = Column(String(50), nullable=True)  # nurse ward scoping; null for doctors/admins
    is_active       = Column(Boolean, default=True, nullable=False)
