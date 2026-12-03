from typing import Any, Literal

from pydantic import BaseModel, Field

SupportedLanguage = Literal["en", "hi", "kn", "te", "ta"]


class CropRecommendRequest(BaseModel):
    N: float = Field(..., ge=0, le=300, description="Nitrogen content in soil (kg/ha)")
    P: float = Field(..., ge=0, le=300, description="Phosphorous content in soil (kg/ha)")
    K: float = Field(..., ge=0, le=350, description="Potassium content in soil (kg/ha)")
    ph: float = Field(..., ge=3.0, le=10.0, description="Soil pH")
    temperature: float = Field(..., ge=-5, le=60, description="Temperature in Celsius")
    humidity: float = Field(..., ge=0, le=100, description="Relative humidity (%)")
    rainfall: float = Field(..., ge=0, le=1000, description="Rainfall in mm")


class CropCandidate(BaseModel):
    crop: str
    confidence: float
    season_note: str


class CropRecommendResponse(BaseModel):
    top_crops: list[CropCandidate]
    model_type: str
    input_summary: dict[str, float]


class FertilizerSuggestRequest(BaseModel):
    crop: str = Field(..., min_length=2, max_length=80)
    soil_type: str = Field(..., min_length=2, max_length=50)
    nitrogen: float = Field(..., ge=0, le=300)
    phosphorous: float = Field(..., ge=0, le=300)
    potassium: float = Field(..., ge=0, le=350)
    temperature: float = Field(default=28.0, ge=-5, le=60)
    humidity: float = Field(default=62.0, ge=0, le=100)
    moisture: float = Field(default=42.0, ge=0, le=100)


class FertilizerSuggestResponse(BaseModel):
    recommended_fertilizer: str
    confidence: float
    quantity_per_hectare: str
    application_tips: list[str]
    alternatives: list[dict[str, Any]]


class YieldPredictRequest(BaseModel):
    state: str = Field(..., min_length=2, max_length=100)
    district: str = Field(default="All Districts", min_length=2, max_length=100)
    crop: str = Field(..., min_length=2, max_length=100)
    season: str = Field(..., min_length=2, max_length=50)
    area: float = Field(..., gt=0, le=100000, description="Area in hectares")


class YieldPredictResponse(BaseModel):
    predicted_yield_per_hectare: float
    total_expected_production: float
    unit: str = "tonnes"
    model_metrics: dict[str, Any]


class DiseasePredictionItem(BaseModel):
    class_name: str
    display_name: str
    confidence: float


class DiseaseDetails(BaseModel):
    name: str
    severity: str
    causes: str
    organic_treatment: list[str]
    chemical_treatment: list[str]
    prevention_tips: list[str]


class DiseasePredictResponse(BaseModel):
    uncertain: bool
    confidence_threshold: float = 0.70
    message: str
    top_predictions: list[DiseasePredictionItem]
    details: DiseaseDetails | None = None
    gradcam_overlay: str | None = None
    language: str
