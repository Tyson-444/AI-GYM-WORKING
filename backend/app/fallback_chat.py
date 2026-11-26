"""Canned chatbot answers used when no LLM is configured.

Every answer is deliberately short, practical and non-medical. The fallback is
honest about being a fallback: replies are prefixed with a short note only when
the question is outside the canned set.
"""

from __future__ import annotations

import re
from typing import List, Tuple

DISCLAIMER_NOTE = " (Offline answer — connect an LLM key for full conversational coaching.)"

# (keywords, answer) — longest keyword wins and rule order breaks ties, so keep
# safety first: "my knee hurts when I squat" must not return squat form tips.
RULES: List[Tuple[List[str], str]] = [
    (
        [
            "sharp pain",
            "chest pain",
            "can't breathe",
            "cannot breathe",
            "shortness of breath",
            "light headed",
            "lightheaded",
            "dizzy",
            "nauseous",
            "nausea",
            "tingling",
            "swelling",
            "numbness",
            "hurting",
            "hurts",
            "pain",
            "hurt",
            "injur",
            "sprain",
            "strain",
        ],
        "Stop that movement for now. Sharp or joint pain, dizziness, chest tightness or numbness is a signal to "
        "stop, not something to push through. If it lasts more than a few days or comes with swelling, weakness or "
        "breathlessness, see a doctor or physiotherapist.",
    ),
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
        [
            "sets and reps",
            "how many sets",
            "how many reps",
            "sets and repetitions",
            "how many repetitions",
            "number of sets",
            "number of reps",
            "number of repetitions",
        ],
        "For a beginner, do 2-3 sets of 8-12 reps of each exercise, using a weight you could lift about two more "
        "times with good form. If you can easily do more than 15 reps, the weight is too light.",
    ),
    (
        [
            "how long should my workout",
            "how long should a workout",
            "how long should i train",
            "how long should i work out",
            "how long do i train",
            "workout length",
            "session length",
            "how many minutes",
        ],
        "A beginner session works well at 30-45 minutes including a 5-minute warm-up and a short cool-down. "
        "Three exercises for 2-3 sets each is plenty at first, and quality beats a long session you dread.",
    ),
    (
        [
            "miss a day",
            "missed a day",
            "miss a workout",
            "missed a workout",
            "miss a session",
            "skip a day",
            "skipped a day",
            "miss training",
        ],
        "Missing one session changes nothing. Do the next planned workout instead of stacking two sessions back to "
        "back, and keep the same weekly order. Consistency over a month matters far more than a perfect week.",
    ),
    (
        [
            "add more weight",
            "add weight",
            "increase weight",
            "more weight",
            "progressive overload",
            "when do i increase",
            "how do i progress",
            "get stronger",
        ],
        "Add one rep first, then the smallest jump in weight once you can finish every set with good form. "
        "Change one thing at a time, and expect to move up every one to two weeks as a beginner.",
    ),
    (
        ["breathe", "breathing", "breath"],
        "Breathe out as you push or lift, and breathe in as you lower the weight. Do not hold your breath through a "
        "whole set — if you cannot speak a short sentence at the end, the set was too heavy.",
    ),
    (
        ["at home", "no equipment", "without equipment", "home workout", "home gym", "without a gym", "bodyweight"],
        "You do not need a gym to start: bodyweight squats, incline push-ups, glute bridges and a brisk walk cover "
        "the basics. The plan generator builds a no-equipment routine if you leave equipment empty.",
    ),
    (
        [
            "cardio or weights",
            "weights or cardio",
            "cardio first",
            "weights first",
            "cardio before",
            "cardio after",
            "before cardio",
            "after cardio",
        ],
        "Do the strength work first while you are fresh, then 10-20 minutes of easy cardio. If endurance is your main "
        "goal it is fine to walk or cycle first — just keep it easy so it does not weaken your sets.",
    ),
    (
        ["every day", "everyday", "7 days a week", "seven days a week", "daily", "no rest days", "without rest"],
        "Beginners do best with 3-4 training days and at least one full rest day, because muscles adapt while you "
        "recover. Training the same muscles daily raises injury risk without speeding progress. Walking or "
        "stretching on off days is fine.",
    ),
    (
        ["a cold", "sick", "fever", "the flu", "with flu", "have flu", "unwell", "illness"],
        "Skip training if you have a fever, body aches or a chesty cough, and rest until you are better. For a mild "
        "head cold, light movement is usually fine — but check with a doctor if you are unsure or unwell for more "
        "than a few days.",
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
        f"I can answer beginner training questions like sets and reps, rest times, warm-ups, first-day routines, "
        f"progression and exercise form ({level} level). Rephrase your question with one of those topics and I will "
        f"do my best."
        + DISCLAIMER_NOTE
    )
