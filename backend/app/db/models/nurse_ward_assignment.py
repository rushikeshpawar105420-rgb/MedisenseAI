import uuid
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from app.db.base import Base, TimestampMixin, utcnow


class NurseWardAssignment(Base, TimestampMixin):
    __tablename__ = "nurse_ward_assignments"
    id            = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nurse_id      = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    ward          = Column(String(50), nullable=False, index=True)
    assigned_at   = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    unassigned_at = Column(DateTime(timezone=True), nullable=True)
    is_active     = Column(Boolean, default=True, nullable=False, index=True)

    nurse = relationship("User")

    __table_args__ = (
        Index("ix_nwa_ward_active", "ward", "is_active"),
        Index("ix_nwa_nurse_active", "nurse_id", "is_active"),
    )