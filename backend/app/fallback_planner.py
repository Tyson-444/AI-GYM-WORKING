"""Deterministic, safety-vetted plan builder.

This is the rollback path from PRD §8 (`USE_FALLBACK_PLANS=true`) and the
automatic fallback whenever the LLM is unavailable, slow, or returns schema-
invalid JSON. It produces the same `WorkoutPlan` contract, so the frontend never
needs to know which path served the plan.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

from .exercise_library import LIBRARY, exercises_by_category
from .schemas import DayPlan, Exercise, UserProfile, WorkoutPlan
from .safety import SafetyAssessment, is_banned

# Which days of the week are training days, so rest days sit between sessions.
WEEK_LAYOUT: Dict[int, List[int]] = {
    2: [1, 4],
    3: [1, 3, 5],
    4: [1, 2, 4, 6],
    5: [1, 2, 3, 5, 6],
    6: [1, 2, 3, 4, 5, 6],
}

# (focus label, categories to draw from) per training day.
SPLITS: Dict[int, List[Tuple[str, List[str]]]] = {
    2: [
        ("Full Body A", ["Legs Workout", "Chest Workout", "Core Workout"]),
        ("Full Body B", ["Back Workout", "Legs Workout", "Abs Workout"]),
    ],
    3: [
        ("Full Body A", ["Legs Workout", "Chest Workout", "Back Workout"]),
        ("Full Body B", ["Legs Workout", "Shoulders Workout", "Core Workout"]),
        ("Full Body C", ["Full Body", "Cardio", "Abs Workout"]),
    ],
    4: [
        ("Upper Body Push", ["Chest Workout", "Shoulders Workout", "Triceps Workout"]),
        ("Lower Body & Core", ["Legs Workout", "Core Workout", "Abs Workout"]),
        ("Upper Body Pull", ["Back Workout", "Biceps Workout", "Core Workout"]),
        ("Full Body & Cardio", ["Full Body", "Cardio", "Core Workout"]),
    ],
    5: [
        ("Chest & Triceps", ["Chest Workout", "Triceps Workout", "Core Workout"]),
        ("Back & Biceps", ["Back Workout", "Biceps Workout", "Abs Workout"]),
        ("Legs & Core", ["Legs Workout", "Core Workout", "Abs Workout"]),
        ("Shoulders & Abs", ["Shoulders Workout", "Abs Workout", "Core Workout"]),
        ("Full Body & Cardio", ["Full Body", "Cardio", "Stretching"]),
    ],
    6: [
        ("Chest & Triceps", ["Chest Workout", "Triceps Workout"]),
        ("Back & Biceps", ["Back Workout", "Biceps Workout"]),
        ("Legs", ["Legs Workout", "Core Workout"]),
        ("Shoulders & Abs", ["Shoulders Workout", "Abs Workout"]),
        ("Full Body", ["Full Body", "Legs Workout"]),
        ("Cardio & Core", ["Cardio", "Core Workout", "Stretching"]),
    ],
}

GROUPED = exercises_by_category()


def _max_exercises(profile: UserProfile) -> int:
    if profile.experience_level == "Beginner" or profile.age >= 55 or profile.age <= 17:
        return 3
    if profile.experience_level == "Advanced":
        return 5
    return 4


def _available(profile: UserProfile, category: str, banned: Sequence[str]) -> List[dict]:
    pool = []
    for entry in GROUPED.get(category, []):
        if entry["equipment"].lower() not in profile.equipment_set:
            continue
        if is_banned(entry, banned):
            continue
        pool.append(entry)
    return pool


def _pick(
    profile: UserProfile,
    category: str,
    banned: Sequence[str],
    offset: int,
    used: set[str],
) -> Optional[dict]:
    pool = [entry for entry in _available(profile, category, banned) if entry["name"] not in used]
    if not pool:
        return None
    return pool[offset % len(pool)]


def _to_exercise(entry: dict, profile: UserProfile) -> Exercise:
    sets = entry["sets"]
    if profile.age >= 55 or profile.age <= 17 or profile.experience_level == "Beginner":
        sets = max(2, min(sets, 3))
    return Exercise(
        name=entry["name"],
        category=entry["category"],
        sets=sets,
        reps=entry["reps"],
        rest_seconds=entry["rest_seconds"],
        instructions=list(entry["instructions"]),
        common_mistakes=list(entry["common_mistakes"]),
        beginner_alternative=entry["beginner_alternative"],
    )


def _warmup(profile: UserProfile, banned: Sequence[str], offset: int) -> List[str]:
    names: List[str] = []
    pool = _available(profile, "Warm-up", banned) or GROUPED["Warm-up"]
    for index in range(min(2, len(pool))):
        names.append(pool[(offset + index) % len(pool)]["name"])
    return names


def _cooldown(profile: UserProfile, banned: Sequence[str], offset: int) -> List[str]:
    names: List[str] = []
    pool = _available(profile, "Cool-down", banned) or GROUPED["Cool-down"]
    for index in range(min(2, len(pool))):
        names.append(pool[(offset + index) % len(pool)]["name"])
    return names


def _training_day(
    profile: UserProfile,
    day_number: int,
    focus: str,
    categories: List[str],
    banned: Sequence[str],
    offset: int,
) -> DayPlan:
    used: set[str] = set()
    exercises: List[Exercise] = []

    if profile.fitness_goal == "Weight Loss" and "Cardio" not in categories:
        categories = [*categories, "Cardio"]

    target = _max_exercises(profile)
    attempts = 0
    while len(exercises) < target and attempts < target * 3:
        category = categories[attempts % len(categories)]
        entry = _pick(profile, category, banned, offset, used)
        if entry is not None:
            used.add(entry["name"])
            exercises.append(_to_exercise(entry, profile))
        attempts += 1

    if not exercises:  # everything was banned: fall back to the safest options
        for category in ("Core Workout", "Stretching", "Legs Workout"):
            entry = _pick(profile, category, [], offset, used)
            if entry is not None:
                exercises.append(_to_exercise(entry, profile))
            if exercises:
                break

    return DayPlan(
        day=day_number,
        focus=focus,
        is_recovery=False,
        warmup=_warmup(profile, banned, offset),
        exercises=exercises,
        cooldown=_cooldown(profile, banned, offset),
    )


def _recovery_day(profile: UserProfile, day_number: int, banned: Sequence[str], offset: int) -> DayPlan:
    used: set[str] = set()
    exercises: List[Exercise] = []
    pool = _available(profile, "Stretching", banned) or GROUPED["Stretching"]
    for index in range(min(2, len(pool))):
        entry = pool[(offset + index) % len(pool)]
        if entry["name"] in used:
            continue
        used.add(entry["name"])
        exercises.append(_to_exercise(entry, profile))

    walk = "10-minute easy walk" if "treadmill" not in profile.equipment_set else "8-minute easy treadmill walk"
    return DayPlan(
        day=day_number,
        focus="Recovery & Mobility",
        is_recovery=True,
        warmup=[walk],
        exercises=exercises,
        cooldown=["Deep Breathing", "Slow Treadmill Cool-down"]
        if "treadmill" in profile.equipment_set
        else ["Deep Breathing", "Chest Doorway Stretch"],
    )


def _first_day_tips(profile: UserProfile) -> List[str]:
    tips = [
        "Start with a weight you could do 3-4 more reps with — learn the movement before adding load.",
        "Rest 60-90 seconds between sets. Use the timer in the exercise card.",
        "Stop a set when your form changes, not when the rep count is reached.",
    ]
    if profile.experience_level == "Beginner":
        tips.append("Ask a trainer to check your seat height on the machines once — it takes two minutes.")
    if profile.limitations:
        tips.append("Anything that causes sharp pain is a hard stop for that exercise. Swap to the beginner alternative.")
    if profile.age >= 55:
        tips.append("Take an extra rest day if you feel unusually tired. Recovery is part of the plan.")
    return tips[:5]


def build_fallback_plan(profile: UserProfile, assessment: SafetyAssessment) -> WorkoutPlan:
    """Build all 7 days deterministically from the curated library."""
    banned = list(assessment.banned_terms)
    layout = WEEK_LAYOUT.get(profile.days_per_week, WEEK_LAYOUT[3])
    split = SPLITS.get(profile.days_per_week, SPLITS[3])

    schedule: List[DayPlan] = []
    training_index = 0
    for day_number in range(1, 8):
        if day_number in layout:
            focus, categories = split[training_index % len(split)]
            schedule.append(
                _training_day(
                    profile, day_number, focus, categories, banned, offset=training_index + day_number
                )
            )
            training_index += 1
        else:
            schedule.append(_recovery_day(profile, day_number, banned, offset=day_number))

    title = f"{profile.days_per_week}-Day {profile.fitness_goal} Beginner Foundation"

    return WorkoutPlan(
        plan_title=title[:70],
        beginner_first_day_tips=_first_day_tips(profile),
        schedule=schedule,
        safety_notice=assessment.notice,
        medical_clearance_required=assessment.clearance_required,
        source="fallback",
    )


def library_size() -> int:
    return len(LIBRARY)
