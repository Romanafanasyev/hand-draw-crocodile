from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Optional, Set


class GamePhase(Enum):
    MEMORIZE_TARGET = auto()
    DRAWING = auto()
    SHOW_GUESS = auto()
    WIN = auto()


@dataclass
class GameState:
    target_label: str
    used_guesses: Set[str] = field(default_factory=set)
    phase: GamePhase = GamePhase.MEMORIZE_TARGET
    phase_started_ms: int = 0
    next_inference_ms: int = 0
    current_guess: Optional[str] = None
    last_guess_correct: bool = False


@dataclass
class GuessOverlayInfo:
    phase: GamePhase
    target_label: Optional[str] = None
    target_ms_left: Optional[int] = None

    guess_label: Optional[str] = None
    guess_ms_left: Optional[int] = None

    win_label: Optional[str] = None

    should_clear_canvas: bool = False
