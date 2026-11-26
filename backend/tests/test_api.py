"""Offline test suite — no network, no API key required.

Run from the backend directory:
    pytest -q
"""

from __future__ import annotations

import asyncio
import dataclasses
import json
from typing import List

import pytest
from fastapi.testclient import TestClient

from app import main
from app.config import get_settings
from app.exercise_library import CATEGORIES
from app.plan_service import extract_json, generate_plan
from app.schemas import ChatRequest, UserProfile, WorkoutPlan

client = TestClient(main.app)

BASE_PROFILE = {
    "age": 24,
    "fitness_goal": "General Fitness",
    "experience_level": "Beginner",
    "days_per_week": 5,
    "available_equipment": ["Treadmill", "Machines", "Dumbbells"],
    "limitations": "",
}


def _llm_plan_payload(labels: List[str], exercises_per_day: int = 2) -> dict:
    days = []
    for index, label in enumerate(labels, start=1):
        days.append(
            {
                "day": index,
                "focus": label,
                "is_recovery": False,
                "warmup": ["5 min easy walk"],
                "exercises": [
                    {
                        "name": f"Test Movement {index}-{pos}",
                        "category": "Full Body",
                        "sets": 3,
                        "reps": "10-12",
                        "rest_seconds": 60,
                        "instructions": ["Do the thing", "Breathe"],
                        "common_mistakes": ["Rushing"],
                        "beginner_alternative": "Easier version",
                    }
                    for pos in range(exercises_per_day)
                ],
                "cooldown": ["Deep breathing"],
            }
        )
    return {"plan_title": "Test plan", "beginner_first_day_tips": ["Go slow"], "schedule": days}


class FakeClient:
    def __init__(self, replies: List[str]) -> None:
        self.replies = replies
        self.calls = 0

    async def generate_json(self, system: str, user: str) -> str:
        reply = self.replies[min(self.calls, len(self.replies) - 1)]
        self.calls += 1
        return reply

    async def generate_text(self, system: str, messages: List[dict]) -> str:
        return "Fake coach reply."


# --------------------------------------------------------------------- health
def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "llm_enabled" in body


# ------------------------------------------------------------------ contracts
def test_generate_plan_contract():
    response = client.post("/api/v1/workout/generate", json=BASE_PROFILE)
    assert response.status_code == 200
    plan = WorkoutPlan.model_validate(response.json())

    assert len(plan.schedule) == 7
    assert [day.day for day in plan.schedule] == list(range(1, 8))

    training_days = [day for day in plan.schedule if not day.is_recovery]
    recovery_days = [day for day in plan.schedule if day.is_recovery]
    assert len(training_days) == BASE_PROFILE["days_per_week"]
    assert len(recovery_days) == 7 - BASE_PROFILE["days_per_week"]

    for day in training_days:
        assert len(day.warmup) >= 2
        assert len(day.cooldown) >= 2
        assert day.exercises, f"day {day.day} had no exercises"
        for exercise in day.exercises:
            assert exercise.instructions and exercise.common_mistakes
            time_based = {"Cardio", "Stretching", "Warm-up", "Cool-down"}
            if exercise.category in time_based:
                assert 0 <= exercise.rest_seconds <= 300
            else:
                assert 30 <= exercise.rest_seconds <= 300
            assert exercise.category in CATEGORIES


def test_equipment_respected():
    body = {**BASE_PROFILE, "available_equipment": [], "days_per_week": 3}
    plan = WorkoutPlan.model_validate(client.post("/api/v1/workout/generate", json=body).json())
    for day in plan.schedule:
        for exercise in day.exercises:
            assert "barbell" not in exercise.name.lower()
            assert "machine" not in exercise.name.lower()
            assert "treadmill" not in exercise.name.lower()


def test_invalid_input_rejected():
    bad = {**BASE_PROFILE, "age": 5}
    assert client.post("/api/v1/workout/generate", json=bad).status_code == 422


# --------------------------------------------------------------------- safety
@pytest.mark.parametrize("limitation", ["herniated disc", "recent heart surgery", "I am pregnant"])
def test_medical_clearance_required(limitation):
    response = client.post("/api/v1/workout/generate", json={**BASE_PROFILE, "limitations": limitation})
    plan = WorkoutPlan.model_validate(response.json())
    assert plan.medical_clearance_required is True
    assert plan.schedule == []
    assert "doctor" in (plan.safety_notice or "").lower()


def test_back_pain_bans_deadlift_patterns():
    response = client.post("/api/v1/workout/generate", json={**BASE_PROFILE, "limitations": "mild lower back stiffness"})
    plan = WorkoutPlan.model_validate(response.json())
    assert plan.medical_clearance_required is False
    names = " ".join(ex.name.lower() for day in plan.schedule for ex in day.exercises)
    assert "deadlift" not in names
    assert "barbell row" not in names
    assert plan.safety_notice


def test_knee_pain_removes_squats_and_lunges():
    response = client.post(
        "/api/v1/workout/generate",
        json={**BASE_PROFILE, "limitations": "sharp knee pain on stairs", "available_equipment": ["Dumbbells", "Machines"]},
    )
    plan = WorkoutPlan.model_validate(response.json())
    names = " ".join(ex.name.lower() for day in plan.schedule for ex in day.exercises)
    for banned in ("squat", "lunge", "leg press"):
        assert banned not in names


# ------------------------------------------------------------------ LLM paths
def test_llm_plan_is_sanitised_and_padded():
    fake = FakeClient([json.dumps(_llm_plan_payload(["Day A", "Day B", "Day C"]))])
    profile = UserProfile(**{**BASE_PROFILE, "days_per_week": 3, "limitations": "lower back pain"})
    plan = asyncio.run(generate_plan(profile, client=fake, settings=get_settings()))

    assert plan.source == "llm"
    assert len(plan.schedule) == 7  # two days padded with recovery days
    for day in plan.schedule:
        assert day.warmup and day.cooldown


def test_llm_bad_json_falls_back_to_curated_plan():
    fake = FakeClient(["not json at all", "{\"still\": \"wrong shape\"}"])
    plan = asyncio.run(generate_plan(UserProfile(**BASE_PROFILE), client=fake, settings=get_settings()))

    assert plan.source == "fallback"
    assert len(plan.schedule) == 7
    assert "unavailable" in (plan.safety_notice or "").lower()


def test_extract_json_handles_fences_and_prose():
    fenced = "```json\n{\"a\": 1}\n```"
    assert extract_json(fenced) == {"a": 1}
    assert extract_json("here you go: {\"b\": 2} thanks") == {"b": 2}


# ---------------------------------------------------------------- chat + meta
def test_chat_fallback_answer():
    response = client.post("/api/v1/chat", json={"message": "How much rest between sets?", "user_context": {}})
    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "fallback"
    assert "60" in body["reply"]


def test_chat_fallback_understands_first_day_phrasings():
    for question in ("What should I do on my first gym day?", "what do I do on my first day?"):
        reply = client.post("/api/v1/chat", json={"message": question}).json()["reply"]
        assert "20-30 minutes" in reply


def test_chat_fallback_understands_rest_phrasings():
    for question in (
        "How much rest should I take between sets?",
        "how long should i rest",
        "do i need rest between exercises",
    ):
        reply = client.post("/api/v1/chat", json={"message": question}).json()["reply"]
        assert "60 to 90 seconds" in reply


def test_chat_fallback_answers_common_beginner_questions():
    cases = {
        "How many sets and reps should I do?": "8-12 reps",
        "How long should my workout be?": "30-45 minutes",
        "What if I miss a day?": "Missing one session",
        "When should I add more weight?": "smallest jump in weight",
        "How do I breathe when lifting?": "Breathe out",
        "Can I work out at home with no equipment?": "bodyweight squats",
        "Should I do cardio or weights first?": "strength work first",
        "Is it okay to train every day?": "full rest day",
        "Can I train with a cold?": "fever",
    }
    for question, expected in cases.items():
        reply = client.post("/api/v1/chat", json={"message": question}).json()["reply"]
        assert expected in reply, question


def test_chat_safety_answer_beats_form_answer():
    # Safety keywords must outrank form keywords in the same question.
    for question in ("My knee hurts when I squat", "I feel dizzy after a set"):
        reply = client.post("/api/v1/chat", json={"message": question}).json()["reply"]
        assert "Stop that movement" in reply, question


def test_chat_safety_keywords_do_not_fire_on_similar_words():
    # "number" must not match "numb", and "fluids" must not match "flu".
    assert "8-12 reps" in client.post("/api/v1/chat", json={"message": "What number of sets should I do?"}).json()["reply"]
    reply = client.post("/api/v1/chat", json={"message": "Should I drink fluids during a workout?"}).json()["reply"]
    assert "Stop that movement" not in reply


def test_chat_rejects_blank_message():
    assert client.post("/api/v1/chat", json={"message": "   "}).status_code == 422


def test_categories_and_exercises():
    categories = client.get("/api/v1/categories").json()
    assert len(categories) == 13
    assert {item["name"] for item in categories} == set(CATEGORIES)

    chest = client.get("/api/v1/exercises", params={"category": "Chest Workout"}).json()
    assert chest and all(item["category"] == "Chest Workout" for item in chest)
    assert client.get("/api/v1/exercises", params={"category": "Nope"}).status_code == 404


def test_options_endpoint():
    options = client.get("/api/v1/options").json()
    assert "Weight Loss" in options["goals"]
    assert options["days_per_week"] == {"min": 2, "max": 6}


# --------------------------------------------------------------- rate limiting
def test_rate_limit_trips(monkeypatch):
    monkeypatch.setattr(main, "settings", dataclasses.replace(main.settings, rate_limit_requests=3))
    main._hits.clear()
    statuses = [client.get("/api/v1/options").status_code for _ in range(4)]
    assert statuses[:3] == [200, 200, 200]
    assert statuses[-1] == 429
    main._hits.clear()
