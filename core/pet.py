"""
core/pet.py

Clase principal del gatito.
Une: ventana, animaciones, máquina de estados, movimiento y clima.
"""

from __future__ import annotations

import random
import time
from typing import Optional, Tuple

import tkinter as tk

from core.window import PetWindow
from core.animation import AnimationManager
from core.state_machine import StateMachine, PetState
from weather.weather_service import get_weather_service, WeatherInfo
from config.settings import get_settings


class Pet:
    """
    Un gatito vivo en el escritorio.
    """

    def __init__(
        self,
        style: str = "orange_tabby",
        size: Tuple[int, int] = (96, 96),
        start_pos: Optional[Tuple[int, int]] = None,
    ) -> None:
        self.style = style
        self.size = size
        self.settings = get_settings()

        # Componentes
        self.window = PetWindow(
            width=size[0],
            height=size[1],
            on_click=self._on_click,
            on_drag=self._on_drag,
        )
        self.anim = AnimationManager(size=size)
        self.state = StateMachine()
        self.weather_service = get_weather_service()

        # Movimiento
        self.x, self.y = start_pos if start_pos else self._random_start_position()
        self.vx = 0.0  # velocidad x
        self.vy = 0.0
        self.facing_right = True
        self.speed = 1.8  # píxeles por frame aproximadamente

        # Estado interno
        self._dragging = False
        self._last_weather_check = 0.0
        self._running = True

        # Posicionar ventana
        self.window.move_to(int(self.x), int(self.y))

        # Callback de cambio de estado → actualizar animación
        self.state.on_state_change = self._on_state_changed

        # Primera animación
        self.anim.play(self.state.get_animation_name(), flipped=not self.facing_right)

    # ------------------------------------------------------------------
    # Loop principal del gatito
    # ------------------------------------------------------------------

    def update(self) -> None:
        """Se llama en cada frame del loop principal."""
        if not self._running:
            return

        # 1. Actualizar clima periódicamente → mood
        self._update_weather_mood()

        # 2. Actualizar máquina de estados
        self.state.update()

        # 3. Movimiento según estado
        if not self._dragging:
            self._update_movement()

        # 4. Actualizar animación
        self.anim.flipped = not self.facing_right
        changed = self.anim.update()

        # 5. Redibujar si cambió el frame o acabamos de movernos
        photo = self.anim.get_current_photo(master=self.window.root)
        self.window.set_image(photo)

        # 6. Actualizar posición de la ventana
        self.window.move_to(int(self.x), int(self.y))

        # 7. Procesar eventos de tkinter
        self.window.update()

    def run_forever(self, fps: int = 60) -> None:
        """Loop bloqueante simple (útil para pruebas)."""
        frame_time = 1.0 / fps
        try:
            while self._running:
                start = time.time()
                self.update()
                elapsed = time.time() - start
                sleep = frame_time - elapsed
                if sleep > 0:
                    time.sleep(sleep)
        except KeyboardInterrupt:
            self.destroy()

    def destroy(self) -> None:
        self._running = False
        self.window.destroy()

    # ------------------------------------------------------------------
    # Movimiento
    # ------------------------------------------------------------------

    def _update_movement(self) -> None:
        state = self.state.current

        if state == PetState.WALK or state == PetState.CHASE:
            # Movimiento horizontal principal
            if abs(self.vx) < 0.1:
                # Elegir nueva dirección
                self.facing_right = random.choice([True, False])
                self.vx = self.speed if self.facing_right else -self.speed

            self.x += self.vx

            # Pequeño movimiento vertical ocasional (como si saltara un poco)
            if random.random() < 0.02:
                self.y += random.uniform(-2, 2)

        elif state in (PetState.IDLE, PetState.SIT, PetState.PLAY, PetState.SLEEP):
            # Frenar
            self.vx *= 0.85
            if abs(self.vx) < 0.1:
                self.vx = 0.0

        # Límites de pantalla (con margen)
        screen_w = self.window.root.winfo_screenwidth()
        screen_h = self.window.root.winfo_screenheight()
        margin = 20

        if self.x < margin:
            self.x = margin
            self.vx = abs(self.vx)
            self.facing_right = True
        elif self.x + self.size[0] > screen_w - margin:
            self.x = screen_w - self.size[0] - margin
            self.vx = -abs(self.vx)
            self.facing_right = False

        if self.y < margin:
            self.y = margin
        elif self.y + self.size[1] > screen_h - 60:  # dejar espacio para la barra de tareas
            self.y = screen_h - self.size[1] - 60

    def _random_start_position(self) -> Tuple[int, int]:
        screen_w = self.window.root.winfo_screenwidth()
        screen_h = self.window.root.winfo_screenheight()
        x = random.randint(100, max(150, screen_w - 200))
        y = random.randint(100, max(150, screen_h - 250))
        return x, y

    # ------------------------------------------------------------------
    # Clima → mood
    # ------------------------------------------------------------------

    def _update_weather_mood(self) -> None:
        now = time.time()
        # Revisar cada 60 segundos (el servicio ya tiene su propio cache más largo)
        if now - self._last_weather_check < 60:
            return
        self._last_weather_check = now

        if not self.settings.get("features.weather_reactions_enabled", True):
            self.state.set_mood("normal")
            return

        info: Optional[WeatherInfo] = self.weather_service.get_current()
        if info:
            self.state.set_mood(info.cat_mood)
            # Opcional: imprimir para debug
            # print(f"[Pet] Clima: {info.description}, {info.temperature_c}°C → mood={info.cat_mood}")

    # ------------------------------------------------------------------
    # Eventos de usuario
    # ------------------------------------------------------------------

    def _on_click(self) -> None:
        """Click simple → acariciar / poner contento."""
        if not self.settings.get("features.user_interactions_enabled", True):
            return

        # Si estaba dormido, despertar
        if self.state.current == PetState.SLEEP:
            self.state.force_state(PetState.IDLE, duration=2.0)
        else:
            self.state.force_state(PetState.PLAY, duration=2.5)

    def _on_drag(self, x: int, y: int) -> None:
        """Mientras se arrastra."""
        self._dragging = True
        self.x = x
        self.y = y
        self.vx = 0
        # Poner en estado idle mientras se arrastra
        if self.state.current not in (PetState.IDLE, PetState.SIT):
            self.state.force_state(PetState.IDLE, duration=0.5)

    def _on_state_changed(self, old: PetState, new: PetState) -> None:
        """Cuando la máquina de estados cambia."""
        self.anim.play(self.state.get_animation_name(), flipped=not self.facing_right, force_restart=True)
        # Reset de velocidad al cambiar a walk
        if new == PetState.WALK:
            self.facing_right = random.choice([True, False])
            self.vx = self.speed if self.facing_right else -self.speed


# ------------------------------------------------------------------
# Prueba rápida de un solo gatito
# ------------------------------------------------------------------
if __name__ == "__main__":
    print("Iniciando gatito de prueba...")
    print("Click = acariciar / despertar")
    print("Arrastrar = moverlo")
    print("Ctrl+C o cierra para salir")

    pet = Pet(size=(96, 96))
    pet.run_forever(fps=45)
