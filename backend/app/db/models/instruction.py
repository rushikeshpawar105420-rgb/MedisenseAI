import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from app.db.base import Base, TimestampMixin


class Instruction(Base, TimestampMixin):
    __tablename__ = "instructions"
    id             = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sender_id      = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    recipient_id   = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    recipient_role = Column(String(20), nullable=True)  # e.g. "NURSE" — used for role-wide broadcasts instead of recipient_id
    patient_id     = Column(UUID(as_uuid=True), ForeignKey("patients.id", ondelete="SET NULL"), nullable=True, index=True)
    message        = Column(String(1000), nullable=False)
    read_at        = Column(DateTime(timezone=True), nullable=True)

    sender    = relationship("User", foreign_keys=[sender_id])
    recipient = relationship("User", foreign_keys=[recipient_id])
    patient   = relationship("Patient")

    __table_args__ = (
        Index("ix_instructions_recipient_read", "recipient_id", "read_at"),
        Index("ix_instructions_role_read", "recipient_role", "read_at"),
    )