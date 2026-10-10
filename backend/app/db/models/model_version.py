import uuid
from sqlalchemy import Column, String, Boolean, DateTime
from sqlalchemy.dialects.postgresql import UUID
from app.db.base import Base, TimestampMixin


class ModelVersion(Base, TimestampMixin):
    """
    Registry of trained model artifacts. predictions.model_version stores the
    matching `version` string as plain text (unchanged, not a foreign key) —
    this table is an additive lookup/registry alongside it, not a constraint
    on it.
    """
    __tablename__ = "model_versions"
    id            = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    version       = Column(String(20), unique=True, nullable=False, index=True)
    description   = Column(String(255), nullable=True)
    artifact_path = Column(String(500), nullable=True)
    is_active     = Column(Boolean, default=False, nullable=False, index=True)
    trained_at    = Column(DateTime(timezone=True), nullable=True)