"""HTTP API. Mounted under /api by app.main."""
import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from starlette.concurrency import run_in_threadpool

from app.core.config import APP_NAME, APP_VERSION, Settings, get_settings
from app.core.database import list_recommendations, save_recommendation
from app.core.exceptions import LLMConfigError, LLMError
from app.llm import StyleService, build_provider
from app.schema import (
    BodyType,
    Budget,
    Gender,
    HistoryItem,
    Occasion,
    RecommendationResponse,
    Season,
    SkinUndertone,
    StylePreference,
    UserProfile,
)

logger = logging.getLogger("ownstyle.api")
router = APIRouter()


@router.get("/health")
async def health(settings: Settings = Depends(get_settings)) -> dict[str, str]:
    return {"status": "ok", "app": APP_NAME, "version": APP_VERSION, "provider": settings.llm_provider}


@router.get("/options")
async def options() -> dict[str, list[str]]:
    """Allowed values for the form's dropdowns, so the frontend never hard-codes them."""
    return {
        "gender": [e.value for e in Gender],
        "body_type": [e.value for e in BodyType],
        "skin_undertone": [e.value for e in SkinUndertone],
        "occasion": [e.value for e in Occasion],
        "season": [e.value for e in Season],
        "style_preference": [e.value for e in StylePreference],
        "budget": [e.value for e in Budget],
    }


@router.post("/recommend", response_model=RecommendationResponse)
async def recommend(
    profile: UserProfile, settings: Settings = Depends(get_settings)
) -> RecommendationResponse:
    try:
        provider = build_provider(settings)
        service = StyleService(provider, outfit_count=settings.outfit_count)
        recommendation = await service.recommend(profile)
    except LLMConfigError as exc:
        logger.error("LLM configuration problem: %s", exc)
        raise HTTPException(
            status_code=503, detail="The style engine is not configured correctly. Check the server settings."
        ) from exc
    except LLMError as exc:
        logger.error("LLM failure: %s", exc)
        raise HTTPException(
            status_code=502, detail="The style engine could not produce a valid answer. Please try again."
        ) from exc

    record_id, created_at = await run_in_threadpool(
        save_recommendation,
        settings.database_file,
        provider.name,
        profile.model_dump(mode="json", exclude_none=True),
        recommendation.model_dump(mode="json"),
    )
    return RecommendationResponse(
        id=record_id, created_at=created_at, provider=provider.name, recommendation=recommendation
    )


@router.get("/history", response_model=list[HistoryItem])
async def history(
    limit: int = Query(10, ge=1, le=50), settings: Settings = Depends(get_settings)
) -> list[dict]:
    return await run_in_threadpool(list_recommendations, settings.database_file, limit)
