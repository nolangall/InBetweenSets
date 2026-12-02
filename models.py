"""Data models for InBetween Sets.

Uses dataclasses and type hints, two of the Python features this project
is meant to practice.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class Exercise:
    """An exercise the user can log, e.g. Bench Press (chest)."""

    name: str
    muscle_group: str


@dataclass
class WorkoutSet:
    """One logged set: an exercise, the weight lifted and the reps done."""

    exercise: Exercise
    weight: float  # pounds
    reps: int
    logged_at: datetime = field(default_factory=datetime.now)

    def __post_init__(self) -> None:
        if self.weight < 0:
            raise ValueError("weight cannot be negative")
        if self.reps <= 0:
            raise ValueError("reps must be at least 1")

    @property
    def volume(self) -> float:
        """Training volume for the set (weight x reps)."""
        return self.weight * self.reps

    def summary(self) -> str:
        """Short one-line description, e.g. 'Bench Press: 135 lb x 10'."""
        weight = int(self.weight) if self.weight.is_integer() else self.weight
        return f"{self.exercise.name}: {weight} lb x {self.reps}"


# Built-in exercise list shown in the logger's dropdown.
EXERCISES: list[Exercise] = [
    Exercise("Bench Press", "chest"),
    Exercise("Incline Dumbbell Press", "chest"),
    Exercise("Squat", "legs"),
    Exercise("Deadlift", "back"),
    Exercise("Barbell Row", "back"),
    Exercise("Lat Pulldown", "back"),
    Exercise("Overhead Press", "shoulders"),
    Exercise("Bicep Curl", "arms"),
    Exercise("Tricep Pushdown", "arms"),
    Exercise("Leg Press", "legs"),
]


def find_exercise(name: str) -> Exercise:
    """Look up a built-in exercise by name (raises KeyError if unknown)."""
    for exercise in EXERCISES:
        if exercise.name == name:
            return exercise
    raise KeyError(name)


def parse_set(exercise_name: str | None, weight_text: str, reps_text: str) -> WorkoutSet:
    """Turn the logger's raw text fields into a WorkoutSet.

    Raises ValueError with a message the UI can show to the user.
    """
    if not exercise_name:
        raise ValueError("Pick an exercise first")
    try:
        weight = float(weight_text.strip())
    except ValueError:
        raise ValueError("Weight must be a number") from None
    try:
        reps = int(reps_text.strip())
    except ValueError:
        raise ValueError("Reps must be a whole number") from None
    return WorkoutSet(find_exercise(exercise_name), weight, reps)
