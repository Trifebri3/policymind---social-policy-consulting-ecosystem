"""Multi-label Issue Classification API endpoints (Sprint 3B)."""

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.services.intelligence.deep_predictor import predict_deep_intelligence

from app.core.config import Settings
from app.nlp.classification import ClassificationError, IssueClassificationService
from app.schemas.nlp.classification import (
    EvaluationReport,
    LabelRegistryResponse,
    ModelListResponse,
    PredictRequest,
    PredictResponse,
    TrainRequest,
    TrainResponse,
)
from app.schemas.nlp.document import ErrorResponse

router = APIRouter(prefix="/classification", tags=["Classification"])


def get_classification_service(request: Request) -> IssueClassificationService:
    """Provide IssueClassificationService wired with application settings."""
    settings: Settings = request.app.state.settings
    return IssueClassificationService(settings=settings)


def _error_response(status_code: int, error_code: str, detail: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(error_code=error_code, detail=detail).model_dump(),
    )


@router.get(
    "/labels",
    response_model=LabelRegistryResponse,
    summary="List registered issue classification domains",
)
def list_labels(
    service: IssueClassificationService = Depends(get_classification_service),
) -> LabelRegistryResponse:
    """Return the centralized development issue label registry."""
    return service.get_labels()


@router.post(
    "/predict",
    response_model=PredictResponse,
    summary="Predict multi-label development issues for text",
)
def predict_issues(
    payload: PredictRequest,
    service: IssueClassificationService = Depends(get_classification_service),
):
    """Classify input text across registered development issue domains."""
    try:
        return service.predict(payload)
    except ClassificationError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


class DeepPredictRequest(BaseModel):
    text: str = Field(..., min_length=3, max_length=8000)


@router.post(
    "/predict-deep",
    summary="Predict domains, shared root causes, grassroots drill-down tree, and second-order program risks",
)
def predict_deep_issues(payload: DeepPredictRequest) -> dict:
    """Use the trained scraped-corpus model + retrieval to generate multi-level policy intelligence."""
    return predict_deep_intelligence(payload.text)


@router.post(
    "/train",
    response_model=TrainResponse,
    summary="Train reproducible baseline TF-IDF + One-vs-Rest classifier",
)
def train_model(
    payload: TrainRequest,
    service: IssueClassificationService = Depends(get_classification_service),
):
    """Trigger explicit, reproducible baseline training and validation-set threshold tuning."""
    try:
        return service.train_baseline(payload)
    except ClassificationError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


class DeepPredictRequest(BaseModel):
    text: str = Field(..., min_length=3, max_length=8000)


@router.post(
    "/predict-deep",
    summary="Predict domains, shared root causes, grassroots drill-down tree, and second-order program risks",
)
def predict_deep_issues(payload: DeepPredictRequest) -> dict:
    """Use the trained scraped-corpus model + retrieval to generate multi-level policy intelligence."""
    return predict_deep_intelligence(payload.text)


@router.get(
    "/models",
    response_model=ModelListResponse,
    summary="List registered classification model versions",
)
def list_models(
    service: IssueClassificationService = Depends(get_classification_service),
) -> ModelListResponse:
    """Return metadata for all versioned classification models."""
    return service.list_models()


@router.get(
    "/evaluation",
    response_model=EvaluationReport,
    summary="Get classification model evaluation report",
)
def get_evaluation(
    model_version: str | None = Query(default=None),
    service: IssueClassificationService = Depends(get_classification_service),
):
    """Return evaluation metrics and limitations for the latest or specified model version."""
    try:
        return service.get_evaluation(model_version=model_version)
    except ClassificationError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


class DeepPredictRequest(BaseModel):
    text: str = Field(..., min_length=3, max_length=8000)


@router.post(
    "/predict-deep",
    summary="Predict domains, shared root causes, grassroots drill-down tree, and second-order program risks",
)
def predict_deep_issues(payload: DeepPredictRequest) -> dict:
    """Use the trained scraped-corpus model + retrieval to generate multi-level policy intelligence."""
    return predict_deep_intelligence(payload.text)
