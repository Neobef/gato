"""
core/state_machine.py

Máquina de estados del gatito.

Estados principales:
- idle       → quieto / mirando alrededor
- walk       → caminando por el escritorio
- sleep      → dormido
- play       → jugando / animación alegre
- chase      → persiguiendo el mouse (se activa desde afuera)
- sit        → sentado

La máquina decide transiciones de forma autónoma (con algo de aleatoriedad)
y también acepta órdenes externas (por ejemplo desde el clima o el mouse).
"""

from __future__ import annotations

import random
import time
from enum import Enum, auto
from typing import Callable, Dict, Optional, Set


class PetState(Enum):
    IDLE = auto()
    WALK = auto()
    SLEEP = auto()
    PLAY = auto()
    CHASE = auto()
    SIT = auto()


# Mapeo de estado → nombre de animación en AnimationManager
STATE_TO_ANIMATION = {
    PetState.IDLE: "idle",
    PetState.WALK: "walk",
    PetState.SLEEP: "sleep",
    PetState.PLAY: "play",
    PetState.CHASE: "walk",   # reutilizamos walk por ahora (más rápido después)
    PetState.SIT: "sit",
}


class StateMachine:
    """
    Controla el estado actual del gatito y las transiciones.
    """

    def __init__(self) -> None:
        self.current: PetState = PetState.IDLE
        self._state_enter_time: float = time.time()
        self._forced_until: float = 0.0          # tiempo hasta el que un estado forzado se mantiene
        self._mood: str = "normal"               # viene del clima: normal | playful | sleepy | rainy | cozy

        # Duraciones mínimas/máximas por estado (segundos)
        self._duration_ranges: Dict[PetState, tuple[float, float]] = {
            PetState.IDLE: (3.0, 8.0),
            PetState.WALK: (2.0, 6.0),
            PetState.SLEEP: (8.0, 20.0),
            PetState.PLAY: (2.0, 5.0),
            PetState.CHASE: (1.5, 4.0),
            PetState.SIT: (3.0, 7.0),
        }

        # Transiciones posibles desde cada estado (con pesos relativos)
        # Se ajustan según el mood
        self._base_transitions: Dict[PetState, Dict[PetState, float]] = {
            PetState.IDLE: {
                PetState.WALK: 0.40,
                PetState.SIT: 0.25,
                PetState.PLAY: 0.15,
                PetState.SLEEP: 0.10,
                PetState.IDLE: 0.10,
            },
            PetState.WALK: {
                PetState.IDLE: 0.45,
                PetState.SIT: 0.25,
                PetState.PLAY: 0.15,
                PetState.WALK: 0.15,
            },
            PetState.SLEEP: {
                PetState.IDLE: 0.70,
                PetState.SIT: 0.20,
                PetState.SLEEP: 0.10,
            },
            PetState.PLAY: {
                PetState.IDLE: 0.40,
                PetState.WALK: 0.35,
                PetState.PLAY: 0.25,
            },
            PetState.CHASE: {
                PetState.IDLE: 0.50,
                PetState.PLAY: 0.30,
                PetState.WALK: 0.20,
            },
            PetState.SIT: {
                PetState.IDLE: 0.40,
                PetState.WALK: 0.30,
                PetState.SLEEP: 0.15,
                PetState.SIT: 0.15,
            },
        }

        # Callback opcional cuando cambia de estado
        self.on_state_change: Optional[Callable[[PetState, PetState], None]] = None

    # ------------------------------------------------------------------
    # API pública
    # ------------------------------------------------------------------

    def set_mood(self, mood: str) -> None:
        """
        Cambia el mood (normal, playful, sleepy, rainy, cozy).
        Afecta las probabilidades de transición.
        """
        self._mood = mood

    def force_state(self, state: PetState, duration: float = 3.0) -> None:
        """
        Fuerza un estado durante un tiempo (útil para chase, reacciones, etc.).
        """
        old = self.current
        self.current = state
        self._state_enter_time = time.time()
        self._forced_until = time.time() + duration
        if self.on_state_change and old != state:
            self.on_state_change(old, state)

    def update(self) -> bool:
        """
        Evalúa si debe cambiar de estado.
        Devuelve True si el estado cambió.
        """
        now = time.time()

        # Si hay un estado forzado activo, no hacemos transiciones autónomas
        if now < self._forced_until:
            return False

        # ¿Ya pasó el tiempo mínimo en este estado?
        min_dur, max_dur = self._duration_ranges.get(self.current, (3.0, 8.0))
        elapsed = now - self._state_enter_time

        if elapsed < min_dur:
            return False

        # Probabilidad de cambiar aumenta con el tiempo
        # (más cerca del máximo → más probable)
        t = min(1.0, (elapsed - min_dur) / max(0.1, max_dur - min_dur))
        chance = 0.15 + t * 0.55  # entre 15% y 70% aproximadamente

        if random.random() > chance:
            return False

        # Elegir siguiente estado
        next_state = self._choose_next_state()
        if next_state != self.current:
            old = self.current
            self.current = next_state
            self._state_enter_time = now
            if self.on_state_change:
                self.on_state_change(old, next_state)
            return True

        return False

    def get_animation_name(self) -> str:
        """Nombre de animación que corresponde al estado actual."""
        return STATE_TO_ANIMATION.get(self.current, "idle")

    def is_moving(self) -> bool:
        return self.current in {PetState.WALK, PetState.CHASE}

    def is_sleeping(self) -> bool:
        return self.current == PetState.SLEEP

    # ------------------------------------------------------------------
    # Lógica interna
    # ------------------------------------------------------------------

    def _choose_next_state(self) -> PetState:
        transitions = self._get_adjusted_transitions()
        states = list(transitions.keys())
        weights = list(transitions.values())

        # random.choices está disponible en Python 3.6+
        chosen = random.choices(states, weights=weights, k=1)[0]
        return chosen

    def _get_adjusted_transitions(self) -> Dict[PetState, float]:
        """Ajusta los pesos según el mood actual del clima."""
        base = self._base_transitions.get(self.current, {PetState.IDLE: 1.0})
        adjusted = dict(base)

        mood = self._mood

        if mood == "playful":
            # Más play y walk
            self._boost(adjusted, PetState.PLAY, 1.8)
            self._boost(adjusted, PetState.WALK, 1.4)
            self._boost(adjusted, PetState.SLEEP, 0.4)

        elif mood == "sleepy":
            self._boost(adjusted, PetState.SLEEP, 2.2)
            self._boost(adjusted, PetState.SIT, 1.5)
            self._boost(adjusted, PetState.PLAY, 0.4)
            self._boost(adjusted, PetState.WALK, 0.6)

        elif mood == "rainy":
            # Busca refugio → más sleep y sit
            self._boost(adjusted, PetState.SLEEP, 2.0)
            self._boost(adjusted, PetState.SIT, 1.6)
            self._boost(adjusted, PetState.WALK, 0.5)
            self._boost(adjusted, PetState.PLAY, 0.3)

        elif mood == "cozy":
            # Frío → quiere estar quieto y dormir
            self._boost(adjusted, PetState.SLEEP, 1.8)
            self._boost(adjusted, PetState.SIT, 1.7)
            self._boost(adjusted, PetState.WALK, 0.5)

        # normal → no se modifica

        return adjusted

    @staticmethod
    def _boost(d: Dict[PetState, float], key: PetState, factor: float) -> None:
        if key in d:
            d[key] *= factor
        else:
            d[key] = 0.3 * factor
