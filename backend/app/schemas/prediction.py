from typing import Optional, List
import uuid
from pydantic import BaseModel, field_serializer, model_validator
from datetime import datetime, timezone

class TopFeature(BaseModel):
    raw_feature_name: str
    clinical_name: str
    unit: str
    normal_range: str
    value: float
    shap_impact: float
    direction: str
    is_abnormal: bool = False

    @model_validator(mode="before")
    @classmethod
    def _backfill_legacy_shape(cls, data):
        """
        Predictions saved before the clinical-naming change only stored
        {feature, value, shap_impact, direction}. Run those through the
        same enrichment helper used for new predictions so old rows keep
        rendering correctly instead of failing validation.
        """
        if isinstance(data, dict) and "clinical_name" not in data:
            from app.core.clinical_features import enrich_feature
            raw_name = data.get("raw_feature_name") or data.get("feature")
            return enrich_feature(
                raw_feature_name=raw_name,
                value=data.get("value"),
                shap_impact=data.get("shap_impact"),
                direction=data.get("direction"),
            )
        return data

class PredictionResponse(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    sepsis_probability: float
    risk_level: str
    top_features: Optional[List[TopFeature]] = None
    model_version: str
    predicted_at: datetime

    @field_serializer('predicted_at')
    def serialize_predicted_at(self, dt: datetime) -> str:
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.isoformat().replace('+00:00', 'Z')

    class Config:
        from_attributes = True

class TimelinePoint(BaseModel):
    time: str
    probability: float
    risk_level: str