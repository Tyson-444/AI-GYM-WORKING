"""Plan generation orchestration: LLM first, validated fallback always available."""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, Optional

from pydantic import ValidationError

from . import fallback_planner, prompts
from .config import Settings, get_settings
from .llm_client import LLMClient, LLMError, get_llm_client
from .schemas import DayPlan, LLMWorkoutPlan, UserProfile, WorkoutPlan
from .safety import SafetyAssessment, assess_limitations, filter_exercises, sanitize_limitations

logger = logging.getLogger(__name__)

CLEARANCE_TIPS = [
    "Speak to a doctor or physiotherapist before starting a structured programme.",
    "Gentle walking is usually fine, but confirm your specific limits with them.",
]


def extract_json(raw: str) -> Dict[str, Any]:
    """Parse a model response that may be wrapped in prose or code fences."""
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
        text = re.sub(r"\n?```$", "", text).strip()

    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            raise ValueError("no JSON object found in model output")
        parsed = json.loads(text[start : end + 1])

    if not isinstance(parsed, dict):
        raise ValueError("model output was not a JSON object")
    return parsed


def _balanced_schedule(plan: LLMWorkoutPlan, profile: UserProfile, assessment: SafetyAssessment) -> WorkoutPlan:
    """Apply server-side safety and completeness rules to a model-authored plan."""
    fallback = fallback_planner.build_fallback_plan(profile, assessment)
    banned = assessment.banned_terms

    schedule = []
    for index, day in enumerate(plan.schedule):
        day_data = day.model_dump()
        day_data["day"] = index + 1
        surviving = filter_exercises(day_data.get("exercises", []), banned)
        day_data["exercises"] = surviving

        if not day_data["is_recovery"] and not surviving:
            # Model removed every movement for safety reasons but left nothing behind.
            day_data = fallback.schedule[min(index, len(fallback.schedule) - 1)].model_dump()
            day_data["day"] = index + 1

        if not day_data.get("warmup"):
            day_data["warmup"] = ["5 minutes easy walking", "Arm Circles and Hip Hinges"]
        if not day_data.get("cooldown"):
            day_data["cooldown"] = ["Deep Breathing", "Chest Doorway Stretch"]

        schedule.append(DayPlan.model_validate(day_data))

    if len(schedule) != 7:
        logger.warning("model returned %s days, expected 7 — padding with recovery days", len(schedule))
        for day_number in range(len(schedule) + 1, 8):
            schedule.append(fallback.schedule[day_number - 1].model_copy(update={"day": day_number}))

    return WorkoutPlan(
        plan_title=plan.plan_title[:70],
        beginner_first_day_tips=plan.beginner_first_day_tips[:5] or fallback.beginner_first_day_tips,
        schedule=schedule,
        safety_notice=assessment.notice,
        medical_clearance_required=False,
        source="llm",
    )


async def generate_plan(
    profile: UserProfile,
    client: Optional[LLMClient] = None,
    settings: Optional[Settings] = None,
) -> WorkoutPlan:
    settings = settings or get_settings()
    client = client if client is not None else get_llm_client(settings)

    profile = profile.model_copy(update={"limitations": sanitize_limitations(profile.limitations)})
    assessment = assess_limitations(profile.limitations)

    if assessment.clearance_required:
        return WorkoutPlan(
            plan_title="Medical clearance needed before training",
            beginner_first_day_tips=CLEARANCE_TIPS,
            schedule=[],
            safety_notice=assessment.notice,
            medical_clearance_required=True,
            source="fallback",
        )

    if client is None:
        return fallback_planner.build_fallback_plan(profile, assessment)

    last_error: Exception | None = None
    attempts = max(1, settings.generation_retries + 1)

    for attempt in range(1, attempts + 1):
        try:
            raw = await client.generate_json(
                prompts.PLAN_SYSTEM_PROMPT,
                prompts.build_plan_user_prompt(profile, assessment.banned_terms),
            )
            parsed = LLMWorkoutPlan.model_validate(extract_json(raw))
            return _balanced_schedule(parsed, profile, assessment)
        except (LLMError, ValidationError, ValueError, json.JSONDecodeError) as exc:
            last_error = exc
            logger.warning("plan generation attempt %s/%s failed: %s", attempt, attempts, exc)

    logger.error("falling back to curated plan after %s attempts: %s", attempts, last_error)
    plan = fallback_planner.build_fallback_plan(profile, assessment)
    plan.safety_notice = (assessment.notice + " " if assessment.notice else "") + (
        "The AI service was unavailable, so this is a curated beginner plan instead."
    )
    return plan
