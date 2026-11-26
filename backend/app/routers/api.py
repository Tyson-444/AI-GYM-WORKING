"""API routers. All endpoints are stateless — nothing is persisted server-side."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query

from ..config import get_settings
from ..exercise_library import CATEGORIES, CATEGORY_DESCRIPTIONS, LIBRARY, exercises_by_category
from ..plan_service import generate_plan
from ..chat_service import answer_chat
from ..schemas import (
    ChatRequest,
    ChatResponse,
    CategoryInfo,
    EQUIPMENT_OPTIONS,
    EXPERIENCE_OPTIONS,
    ExerciseLibraryItem,
    GOAL_OPTIONS,
    UserProfile,
    WorkoutPlan,
)

router = APIRouter()


@router.post("/workout/generate", response_model=WorkoutPlan, summary="Generate a personalised 7-day plan")
async def create_workout_plan(profile: UserProfile) -> WorkoutPlan:
    return await generate_plan(profile)


@router.post("/chat", response_model=ChatResponse, summary="Ask the beginner fitness coach a question")
async def chat(request: ChatRequest) -> ChatResponse:
    return await answer_chat(request)


@router.get("/categories", response_model=List[CategoryInfo], summary="All 13 workout and mobility categories")
async def list_categories() -> List[CategoryInfo]:
    grouped = exercises_by_category()
    return [
        CategoryInfo(
            name=name,
            exercise_count=len(grouped.get(name, [])),
            description=CATEGORY_DESCRIPTIONS[name],
            sample_exercises=[entry["name"] for entry in grouped.get(name, [])][:3],
        )
        for name in CATEGORIES
    ]


@router.get("/exercises", response_model=List[ExerciseLibraryItem], summary="Curated exercise directory")
async def list_exercises(category: Optional[str] = Query(default=None)) -> List[ExerciseLibraryItem]:
    if category and category not in CATEGORIES:
        raise HTTPException(status_code=404, detail=f"Unknown category '{category}'")
    items = [entry for entry in LIBRARY if category is None or entry["category"] == category]
    return [ExerciseLibraryItem.model_validate(entry) for entry in items]


@router.get("/options", summary="Intake form options")
async def list_options() -> dict:
    return {
        "goals": GOAL_OPTIONS,
        "experience_levels": EXPERIENCE_OPTIONS,
        "equipment": EQUIPMENT_OPTIONS,
        "categories": CATEGORIES,
        "days_per_week": {"min": 2, "max": 6},
        "age": {"min": 13, "max": 100},
    }


@router.get("/config", summary="Client-visible feature flags")
async def public_config() -> dict:
    settings = get_settings()
    return {"llm_enabled": settings.llm_enabled, "fallback_forced": settings.use_fallback_plans}
