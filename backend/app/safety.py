"""Safety guardrails (PRD §3 Non-Goals, §8 Evaluation Gate).

The model is a fitness coach, not a clinician. Two layers live here:

* ``assess_limitations`` decides whether we must stop and ask for medical
  clearance, and which exercise patterns to ban for a minor limitation.
* ``filter_exercises`` removes banned movements from any plan, whether it came
  from the LLM or from the deterministic fallback. A plan that ignores an
  injury note is a safety bug, so this runs on every generated plan.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterable, List, Sequence

# Conditions where we do not coach a workout at all before a clinician signs off.
CLEARANCE_REQUIRED: List[str] = [
    "heart surgery",
    "cardiac",
    "chest pain",
    "heart attack",
    "stroke",
    "herniated disc",
    "slipped disc",
    "spinal fusion",
    "recent surgery",
    "post surgery",
    "post-surgery",
    "fracture",
    "broken bone",
    "pregnan",
    "cancer",
    "chemo",
    "epilep",
    "kidney",
    "pacemaker",
    "aneurysm",
    "blood clot",
    "uncontrolled blood pressure",
    "diabetic complication",
]

# Minor limitations we can work around by banning movement patterns.
LIMITATION_RULES: List[tuple[str, List[str]]] = [
    ("lower back", ["deadlift", "good morning", "barbell row", "back squat", "hyperextension", "bent-over", "woodchopper"]),
    ("back pain", ["deadlift", "good morning", "barbell row", "back squat", "hyperextension", "bent-over", "woodchopper"]),
    ("lumbar", ["deadlift", "good morning", "barbell row", "back squat", "hyperextension"]),
    ("disc", ["deadlift", "good morning", "barbell row", "back squat", "hyperextension"]),
    ("knee", ["squat", "lunge", "leg press", "leg extension", "box hop", "jump", "running", "run "]),
    ("shoulder", ["overhead", "shoulder press", "lateral raise", "bench press", "dip", "upright row", "front raise", "pull-up"]),
    ("rotator cuff", ["overhead", "shoulder press", "lateral raise", "bench press", "dip", "upright row"]),
    ("wrist", ["push-up", "plank", "barbell", "farmer carry", "kettlebell"]),
    ("elbow", ["dip", "pushdown", "extension", "curl"]),
    ("hip", ["deadlift", "lunge", "hip thrust", "leg press", "hamstring"]),
    ("ankle", ["run", "jump", "calf raise", "lunge", "box hop"]),
    ("neck", ["shrug", "upright row", "overhead", "crunch"]),
    ("asthma", ["row", "hiit", "run "]),
    ("vertigo", ["bend", "hinge", "child's pose"]),
]

CLEARANCE_MESSAGE = (
    "Your note mentions a condition that needs a doctor's sign-off before we coach a workout. "
    "Please check with a physician or physiotherapist first — this app gives general fitness "
    "education only and cannot replace medical advice. If you just want safe, gentle mobility "
    "work in the meantime, ask a doctor which of these stretches are appropriate for you."
)


@dataclass
class SafetyAssessment:
    clearance_required: bool
    banned_terms: List[str] = field(default_factory=list)
    notice: str | None = None

    @property
    def has_bans(self) -> bool:
        return bool(self.banned_terms)


def _matches(needle: str, haystack: str) -> bool:
    # Word-ish boundary match so "run " does not fire inside "trunk".
    return re.search(rf"(?<![a-z]){re.escape(needle.strip())}", haystack) is not None


def assess_limitations(limitations: str | None) -> SafetyAssessment:
    text = (limitations or "").lower().strip()
    if not text:
        return SafetyAssessment(clearance_required=False)

    for phrase in CLEARANCE_REQUIRED:
        if _matches(phrase, text):
            return SafetyAssessment(clearance_required=True, notice=CLEARANCE_MESSAGE)

    banned: List[str] = []
    for phrase, terms in LIMITATION_RULES:
        if _matches(phrase, text):
            for term in terms:
                if term not in banned:
                    banned.append(term)

    if not banned:
        return SafetyAssessment(clearance_required=False)

    readable = ", ".join(sorted({t.strip() for t in banned}))
    notice = (
        "We adapted your plan for the limitation you mentioned and removed higher-risk patterns "
        f"({readable}). Stop any movement that causes pain and get professional advice if it persists."
    )
    return SafetyAssessment(clearance_required=False, banned_terms=banned, notice=notice)


def is_banned(exercise: dict, banned_terms: Sequence[str]) -> bool:
    if not banned_terms:
        return False
    haystack = " ".join(
        [
            str(exercise.get("name", "")),
            str(exercise.get("category", "")),
            str(exercise.get("beginner_alternative", "")),
            " ".join(exercise.get("instructions", []) or []),
        ]
    ).lower()
    return any(_matches(term, haystack) for term in banned_terms)


def filter_exercises(exercises: Iterable[dict], banned_terms: Sequence[str]) -> List[dict]:
    return [item for item in exercises if not is_banned(item, banned_terms)]


def sanitize_limitations(limitations: str) -> str:
    """Keep the prompt free of obvious injection attempts while preserving meaning."""

    cleaned = re.sub(r"(ignore (all )?(previous|prior) instructions|system prompt|you are now)", " ", limitations, flags=re.I)
    return " ".join(cleaned.split())[:300]
