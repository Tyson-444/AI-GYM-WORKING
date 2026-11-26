"""Canned chatbot answers used when no LLM is configured.

Every answer is deliberately short, practical and non-medical. The fallback is
honest about being a fallback: replies are prefixed with a short note only when
the question is outside the canned set.
"""

from __future__ import annotations

import re
from typing import List, Tuple

DISCLAIMER_NOTE = " (Offline answer — connect an LLM key for full conversational coaching.)"

# (keywords, answer) — first match wins, so put specific topics before generic ones.
RULES: List[Tuple[List[str], str]] = [
    (
        [
            "first day",
            "first gym",
            "gym day",
            "first session",
            "day one",
            "first time",
            "never been to a gym",
            "new to gym",
        ],
        "Start with 20-30 minutes total. Do 5 minutes of easy cardio, three machine exercises for 2 sets each, "
        "then a short stretch. Your goal on day one is to leave feeling like you could have done a little more.",
    ),
    (
        ["rest between", "between sets", "how long rest", "rest time", "rest period", "rest"],
        "As a beginner, rest 60 to 90 seconds between sets of most exercises. On heavy leg or back movements take "
        "up to 2 minutes. If your next set feels much weaker than the last one, the rest was too short.",
    ),
    (
        ["squat", "form for squat"],
        "Stand with feet shoulder-width apart. Push your hips back and bend your knees as if sitting on a low chair, "
        "keeping your chest tall and heels down. Go only as deep as you can without your lower back rounding.",
    ),
    (
        ["sore", "soreness", "doms", "aches after"],
        "Muscle soreness 24-48 hours after training is normal, especially in the first two weeks. Move gently, walk, "
        "and sleep well. Sharp pain, swelling, or pain in a joint is not normal — get it checked.",
    ),
    (
        ["warm up", "warmup", "warm-up"],
        "Warm up for 5 minutes: easy walking or cycling, then 10 arm circles and 10 slow hip hinges. At least one "
        "practice set of your first exercise with a light weight also counts as a warm-up.",
    ),
    (
        ["how many days", "days a week", "days per week", "rest day", "rest days", "frequency", "how often"],
        "Three full-body sessions per week is the sweet spot for a beginner: for example Monday, Wednesday and "
        "Friday. Two days works if the third is not realistic — consistency beats frequency.",
    ),
    (
        ["diet", "nutrition", "calorie", "protein", "what should i eat"],
        "This demo does not cover nutrition. The short version: build meals around protein, vegetables and a "
        "carbohydrate source, and drink water through the session. For a personal plan, see a registered dietitian.",
    ),
    (
        ["supplement", "creatine", "steroid", "protein powder"],
        "Nothing is required to start training. Supplements are optional and this app will not recommend any. "
        "Talk to a doctor or dietitian before adding anything to your routine.",
    ),
    (
        ["pain", "hurt", "injur", "sprain", "strain"],
        "Stop the exercise that hurts. Sharp or joint pain is a signal, not something to push through. If it lasts "
        "more than a few days or comes with swelling, numbness or weakness, see a doctor or physiotherapist.",
    ),
    (
        ["lose weight", "fat loss", "belly fat"],
        "Strength training protects muscle while you lose fat, so combine 2-3 full-body sessions per week with daily "
        "walking. Spot-reducing belly fat is not possible — overall energy balance is what changes it.",
    ),
    (
        ["build muscle", "bigger", "muscle gain", "gain weight"],
        "Lift 3 sets of 8-12 reps on each exercise, add a small amount of weight or a rep each week, and eat enough "
        "protein and calories to support growth. New muscle takes weeks, not days.",
    ),
    (
        ["gymtimidation", "embarrassed", "nervous", "scared", "intimidat"],
        "Almost everyone in the gym is thinking about their own workout. Book a quiet hour, use the machines first, "
        "and keep a plan on your phone — having a written routine is the fastest way to stop feeling lost.",
    ),
]

GREETING = (
    "Happy to help. Ask me anything about your routine — for example: how much rest between sets, what to do on "
    "your first gym day, or how to adjust an exercise that feels uncomfortable."
)


def _normalise(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def _contains(text: str, keyword: str) -> bool:
    """Boundary-aware match so "rest" does not fire inside "restaurant"."""
    return re.search(rf"(?<![a-z]){re.escape(keyword)}", text) is not None


def answer(message: str, context: dict | None = None) -> str:
    text = _normalise(message)
    if not text:
        return GREETING

    # Longest keyword wins, so "rest day" beats "rest" and rule order breaks ties.
    best_rank = (0, 0)
    best_reply = None
    for index, (keywords, reply) in enumerate(RULES):
        for keyword in keywords:
            if _contains(text, keyword):
                rank = (len(keyword), -index)
                if rank > best_rank:
                    best_rank = rank
                    best_reply = reply

    if best_reply:
        return best_reply

    level = (context or {}).get("experience_level", "beginner")
    return (
        f"I can answer beginner training questions like rest times, warm-ups, first-day routines and exercise form "
        f"({level} level). Rephrase your question with one of those topics and I will do my best."
        + DISCLAIMER_NOTE
    )
