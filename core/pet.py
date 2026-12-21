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
from behaviors.mouse import MouseChaseBehavior


class Pet:
    """
    Un gatito vivo en el escritorio.
    """

    def __init__(
        self,
        style: str = "orange_tabby",
        size: Tuple[int, int] = (96, 96),
        start_pos: Optional[Tuple[int, int]] = None,
        master: Optional[tk.Misc] = None,
    ) -> None:
        self.style = style
        self.size = size
        self.settings = get_settings()

        # master = root único de la app (evita varios Tk y problemas de UI)
        self.window = PetWindow(
            width=size[0],
            height=size[1],
            on_click=self._on_click,
            on_drag=self._on_drag,
            master=master,
        )
        self.anim = AnimationManager(size=size, style=style)
        self.state = StateMachine()
        self.weather_service = get_weather_service()
        self.mouse_chase = MouseChaseBehavior(
            sensitivity=float(self.settings.get("behavior.chase_sensitivity", 0.7))
        )

        # Movimiento
        self.x, self.y = start_pos if start_pos else self._random_start_position()
        self.vx = 0.0  # velocidad x
        self.vy = 0.0
        self.facing_right = True
        self.speed = 1.8  # píxeles por frame aproximadamente
        self.chase_speed = 3.2  # más rápido cuando persigue

        # Estado interno
        self._dragging = False
        self._last_weather_check = 0.0
        self._running = True
        self._was_caught = False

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

        # 2. Evaluar persecución del mouse
        chase_enabled = self.settings.get("features.mouse_chase_enabled", True)
        chase_info = self.mouse_chase.update(
            self.x, self.y, self.size[0], self.size[1], enabled=chase_enabled
        )

        if chase_info["should_chase"] and not self._dragging:
            # Forzar estado CHASE
            if self.state.current != PetState.CHASE:
                self.state.force_state(PetState.CHASE, duration=2.5)
            self._move_towards(chase_info["target_x"], chase_info["target_y"], speed=self.chase_speed)

            if chase_info["caught"] and not self._was_caught:
                # ¡Atrapó el cursor! Pequeña celebración
                self.state.force_state(PetState.PLAY, duration=1.8)
                self.mouse_chase.stop()
            self._was_caught = chase_info["caught"]
        else:
            self._was_caught = False
            # 3. Actualizar máquina de estados (solo si no está persiguiendo)
            self.state.update()

            # 4. Movimiento según estado
            if not self._dragging:
                self._update_movement()

        # 5. Actualizar animación
        self.anim.flipped = not self.facing_right
        self.anim.update()

        # 6. Redibujar
        photo = self.anim.get_current_photo(master=self.window.root)
        self.window.set_image(photo)

        # 7. Actualizar posición de la ventana
        self.window.move_to(int(self.x), int(self.y))

        # 8. Procesar eventos de tkinter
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

    def _move_towards(self, target_x: float, target_y: float, speed: float = 3.0) -> None:
        """Mueve el gatito hacia una posición objetivo (usado en chase)."""
        dx = target_x - self.x
        dy = target_y - self.y
        dist = (dx * dx + dy * dy) ** 0.5

        if dist < 2:
            return

        # Normalizar y aplicar velocidad
        step = min(speed, dist)
        self.x += (dx / dist) * step
        self.y += (dy / dist) * step

        # Orientación
        self.facing_right = dx >= 0
        self.vx = (dx / dist) * speed

        self._clamp_to_screen()

    def _update_movement(self) -> None:
        state = self.state.current

        if state == PetState.WALK:
            if abs(self.vx) < 0.1:
                self.facing_right = random.choice([True, False])
                self.vx = self.speed if self.facing_right else -self.speed

            self.x += self.vx

            if random.random() < 0.02:
                self.y += random.uniform(-2, 2)

        elif state == PetState.CHASE:
            # El movimiento de chase se maneja en update() vía _move_towards
            pass

        elif state in (PetState.IDLE, PetState.SIT, PetState.PLAY, PetState.SLEEP):
            self.vx *= 0.85
            if abs(self.vx) < 0.1:
                self.vx = 0.0

        self._clamp_to_screen()

    def _clamp_to_screen(self) -> None:
        """Mantiene al gatito dentro de los límites de la pantalla."""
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
        elif self.y + self.size[1] > screen_h - 60:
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

        # Programar fin de arrastre (el release no notifica a Pet directamente)
        # Se resetea en el siguiente update si el botón ya no está presionado
        self.window.root.after(50, self._check_drag_end)

    def _check_drag_end(self) -> None:
        """Resetea el flag de arrastre cuando el usuario suelta el mouse."""
        try:
            # Si el botón izquierdo ya no está presionado
            import win32api
            import win32con
            state = win32api.GetKeyState(win32con.VK_LBUTTON)
            if state >= 0:  # no presionado
                self._dragging = False
        except Exception:
            # Fallback: soltar después de un tiempo
            self._dragging = False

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
