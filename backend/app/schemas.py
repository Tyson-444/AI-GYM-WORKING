"""Pydantic contracts shared by the API, the prompt layer and the fallback planner."""

from __future__ import annotations

from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator

FitnessGoal = Literal["Weight Loss", "Muscle Gain", "General Fitness"]
ExperienceLevel = Literal["Beginner", "Intermediate", "Advanced"]

EQUIPMENT_OPTIONS: List[str] = [
    "Bodyweight",
    "Dumbbells",
    "Barbell",
    "Machines",
    "Treadmill",
    "Resistance Bands",
    "Kettlebell",
    "Pull-up Bar",
]

GOAL_OPTIONS: List[str] = ["Weight Loss", "Muscle Gain", "General Fitness"]
EXPERIENCE_OPTIONS: List[str] = ["Beginner", "Intermediate", "Advanced"]


class UserProfile(BaseModel):
    """The intake form (PRD §4.A.1)."""

    age: int = Field(ge=13, le=100)
    fitness_goal: FitnessGoal
    experience_level: ExperienceLevel
    days_per_week: int = Field(ge=2, le=6)
    available_equipment: List[str] = Field(default_factory=list)
    limitations: str = Field(default="", max_length=500)

    @field_validator("available_equipment")
    @classmethod
    def _clean_equipment(cls, value: List[str]) -> List[str]:
        seen: List[str] = []
        for item in value:
            name = item.strip()
            if name and name not in seen:
                seen.append(name)
        return seen

    @field_validator("limitations")
    @classmethod
    def _clean_limitations(cls, value: str) -> str:
        return " ".join(value.split())[:500]

    @property
    def equipment_set(self) -> set[str]:
        return {item.lower() for item in self.available_equipment} | {"bodyweight"}


class Exercise(BaseModel):
    name: str
    category: str
    sets: int = Field(ge=1, le=10)
    reps: str
    rest_seconds: int = Field(ge=0, le=300)
    instructions: List[str] = Field(min_length=1)
    common_mistakes: List[str] = Field(min_length=1)
    beginner_alternative: str


class DayPlan(BaseModel):
    day: int = Field(ge=1, le=7)
    focus: str
    is_recovery: bool = False
    warmup: List[str] = Field(default_factory=list)
    exercises: List[Exercise] = Field(default_factory=list)
    cooldown: List[str] = Field(default_factory=list)


class LLMWorkoutPlan(BaseModel):
    """Exactly what we ask the model for — nothing it can get wrong."""

    plan_title: str
    beginner_first_day_tips: List[str] = Field(min_length=1)
    schedule: List[DayPlan] = Field(min_length=1)


class WorkoutPlan(BaseModel):
    """What the API returns: the model output plus server-side safety metadata.

    Deliberately looser than ``LLMWorkoutPlan`` so a medical-clearance response
    can carry an empty schedule without weakening validation of model output.
    """

    plan_title: str
    beginner_first_day_tips: List[str] = Field(default_factory=list)
    schedule: List[DayPlan] = Field(default_factory=list)
    safety_notice: Optional[str] = None
    medical_clearance_required: bool = False
    source: Literal["llm", "fallback"] = "llm"


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    user_context: Dict[str, str] = Field(default_factory=dict)
    history: List[ChatMessage] = Field(default_factory=list, max_length=20)

    @field_validator("message")
    @classmethod
    def _strip(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("message must not be blank")
        return cleaned


class ChatResponse(BaseModel):
    reply: str
    source: Literal["llm", "fallback"] = "llm"


class CategoryInfo(BaseModel):
    name: str
    exercise_count: int
    description: str
    sample_exercises: List[str] = Field(default_factory=list)


class ExerciseLibraryItem(BaseModel):
    name: str
    category: str
    equipment: str
    difficulty: Literal["beginner", "intermediate"]
    sets: int
    reps: str
    rest_seconds: int
    instructions: List[str]
    common_mistakes: List[str]
    beginner_alternative: str


class HealthResponse(BaseModel):
    status: str = "ok"
    llm_enabled: bool
    provider: str
    fallback_forced: bool


class ErrorResponse(BaseModel):
    detail: str
