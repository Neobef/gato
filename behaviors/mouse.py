"""
behaviors/mouse.py

Comportamiento de persecución del cursor del mouse.

- Detecta la posición del cursor
- Si el mouse se mueve cerca o rápido, el gatito entra en modo CHASE
- Se acerca al cursor y puede "jugar" con él
"""

from __future__ import annotations

import time
from typing import Optional, Tuple

# win32api está disponible vía pywin32 en Windows
try:
    import win32api
    HAS_WIN32 = True
except ImportError:
    HAS_WIN32 = False


def get_cursor_pos() -> Optional[Tuple[int, int]]:
    """Devuelve (x, y) de la posición actual del cursor, o None si no se puede."""
    if not HAS_WIN32:
        return None
    try:
        return win32api.GetCursorPos()
    except Exception:
        return None


class MouseChaseBehavior:
    """
    Gestiona la lógica de perseguir el mouse.
    Se usa desde la clase Pet.
    """

    def __init__(
        self,
        chase_distance: float = 180.0,      # distancia a la que empieza a interesarse
        catch_distance: float = 28.0,       # distancia a la que "atrapa" el cursor
        sensitivity: float = 0.7,           # 0.0 - 1.0 (más alto = más reactivo)
        cooldown: float = 1.2,              # segundos mínimos entre persecuciones
    ) -> None:
        self.chase_distance = chase_distance
        self.catch_distance = catch_distance
        self.sensitivity = max(0.1, min(1.0, sensitivity))
        self.cooldown = cooldown

        self._last_cursor: Optional[Tuple[int, int]] = None
        self._last_chase_time: float = 0.0
        self._is_chasing: bool = False
        self._caught: bool = False

    def update(
        self,
        pet_x: float,
        pet_y: float,
        pet_w: int,
        pet_h: int,
        enabled: bool = True,
    ) -> dict:
        """
        Evalúa el estado del mouse respecto al gatito.

        Devuelve un diccionario con:
            should_chase: bool
            target_x, target_y: posición objetivo (cursor)
            caught: bool  (el gatito está encima del cursor)
            cursor_pos: (x, y) o None
        """
        result = {
            "should_chase": False,
            "target_x": pet_x,
            "target_y": pet_y,
            "caught": False,
            "cursor_pos": None,
        }

        if not enabled or not HAS_WIN32:
            self._is_chasing = False
            return result

        cursor = get_cursor_pos()
        if cursor is None:
            return result

        result["cursor_pos"] = cursor
        cx, cy = cursor

        # Centro del gatito
        center_x = pet_x + pet_w / 2
        center_y = pet_y + pet_h / 2

        dx = cx - center_x
        dy = cy - center_y
        dist = (dx * dx + dy * dy) ** 0.5

        now = time.time()

        # ¿El cursor se movió significativamente?
        moved = False
        if self._last_cursor is not None:
            lx, ly = self._last_cursor
            move_dist = ((cx - lx) ** 2 + (cy - ly) ** 2) ** 0.5
            if move_dist > 8:  # umbral de movimiento
                moved = True
        self._last_cursor = cursor

        # Decidir si perseguir
        in_range = dist < self.chase_distance
        can_start = (now - self._last_chase_time) >= self.cooldown

        if self._is_chasing:
            # Seguir persiguiendo mientras esté razonablemente cerca
            if dist < self.chase_distance * 1.6:
                result["should_chase"] = True
            else:
                self._is_chasing = False
        else:
            # Empezar persecución si el mouse se movió cerca y pasó el cooldown
            if in_range and moved and can_start:
                # Probabilidad según sensitivity
                import random
                if random.random() < (0.35 + 0.55 * self.sensitivity):
                    self._is_chasing = True
                    self._last_chase_time = now
                    result["should_chase"] = True

        if result["should_chase"]:
            result["target_x"] = cx - pet_w / 2
            result["target_y"] = cy - pet_h / 2

            if dist < self.catch_distance:
                result["caught"] = True
                self._caught = True
            else:
                self._caught = False
        else:
            self._caught = False

        return result

    @property
    def is_chasing(self) -> bool:
        return self._is_chasing

    def stop(self) -> None:
        self._is_chasing = False
        self._caught = False
