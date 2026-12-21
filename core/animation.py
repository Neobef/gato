"""
core/animation.py

Sistema de animaciones para el gatito.

- Soporta secuencias de frames (lista de imágenes)
- Control de velocidad (fps)
- Loop / one-shot
- Volteo horizontal (para caminar izquierda/derecha)
- Generación de placeholders con Pillow mientras no haya sprites reales
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageTk
import tkinter as tk


class Animation:
    """Una animación individual (ej: walk_right, idle, sleep...)."""

    def __init__(
        self,
        name: str,
        frames: List[Image.Image],
        fps: float = 8.0,
        loop: bool = True,
    ) -> None:
        self.name = name
        self.frames = frames  # Lista de PIL.Image (RGBA)
        self.fps = fps
        self.loop = loop
        self.frame_duration = 1.0 / fps if fps > 0 else 0.1

        # Pre-generamos las versiones volteadas para no hacerlo en cada frame
        self.frames_flipped = [frame.transpose(Image.Transpose.FLIP_LEFT_RIGHT) for frame in frames]

    @property
    def frame_count(self) -> int:
        return len(self.frames)

    def get_frame(self, index: int, flipped: bool = False) -> Image.Image:
        if not self.frames:
            # Frame de seguridad
            return Image.new("RGBA", (64, 64), (255, 0, 255, 0))
        idx = index % self.frame_count
        return self.frames_flipped[idx] if flipped else self.frames[idx]


# Paletas de color por estilo de gato (principal, secundario/sombra)
CAT_STYLES: Dict[str, Tuple[Tuple[int, int, int, int], Tuple[int, int, int, int]]] = {
    "orange_tabby": ((255, 140, 40, 255), (220, 100, 20, 255)),
    "black":        ((40, 40, 45, 255), (20, 20, 25, 255)),
    "white":        ((245, 245, 250, 255), (210, 210, 220, 255)),
    "calico":       ((240, 160, 90, 255), (180, 70, 50, 255)),   # naranja + toques
    "gray_tabby":   ((140, 140, 150, 255), (100, 100, 110, 255)),
    "siamese":      ((210, 190, 160, 255), (90, 70, 50, 255)),    # crema + puntos oscuros
}


class AnimationManager:
    """
    Gestiona todas las animaciones de un gatito y el frame actual.
    """

    def __init__(self, size: Tuple[int, int] = (64, 64), style: str = "orange_tabby") -> None:
        self.size = size
        self.style = style if style in CAT_STYLES else "orange_tabby"
        self.animations: Dict[str, Animation] = {}
        self.current_name: str = "idle"
        self.current_frame_index: int = 0
        self.flipped: bool = False
        self._last_frame_time: float = time.time()
        self._finished_one_shot: bool = False

        # PhotoImage actual (para tkinter)
        self._current_photo: Optional[tk.PhotoImage] = None

        # Crear animaciones placeholder según el estilo
        self._create_placeholder_animations()

    # ------------------------------------------------------------------
    # API pública
    # ------------------------------------------------------------------

    def add_animation(self, animation: Animation) -> None:
        self.animations[animation.name] = animation

    def play(self, name: str, flipped: bool = False, force_restart: bool = False) -> None:
        """Cambia a una animación. Si es la misma y no force_restart, no reinicia."""
        if name not in self.animations:
            print(f"[AnimationManager] Animación '{name}' no encontrada. Usando idle.")
            name = "idle"

        if name != self.current_name or force_restart:
            self.current_name = name
            self.current_frame_index = 0
            self._finished_one_shot = False
            self._last_frame_time = time.time()

        self.flipped = flipped

    def update(self) -> bool:
        """
        Avanza el frame si corresponde según el tiempo.
        Devuelve True si el frame cambió (útil para saber si hay que redibujar).
        """
        anim = self.animations.get(self.current_name)
        if not anim or anim.frame_count == 0:
            return False

        now = time.time()
        elapsed = now - self._last_frame_time

        if elapsed >= anim.frame_duration:
            self._last_frame_time = now
            self.current_frame_index += 1

            if self.current_frame_index >= anim.frame_count:
                if anim.loop:
                    self.current_frame_index = 0
                else:
                    self.current_frame_index = anim.frame_count - 1
                    self._finished_one_shot = True

            return True  # cambió de frame

        return False

    def get_current_photo(self, master: Optional[tk.Misc] = None) -> tk.PhotoImage:
        """
        Devuelve el PhotoImage del frame actual listo para tkinter.
        """
        anim = self.animations.get(self.current_name)
        if not anim:
            # Fallback
            img = Image.new("RGBA", self.size, (255, 100, 0, 255))
        else:
            img = anim.get_frame(self.current_frame_index, flipped=self.flipped)

        # Redimensionar si es necesario
        if img.size != self.size:
            img = img.resize(self.size, Image.Resampling.NEAREST)

        self._current_photo = ImageTk.PhotoImage(img, master=master)
        return self._current_photo

    def is_finished(self) -> bool:
        """True si la animación actual es one-shot y ya terminó."""
        return self._finished_one_shot

    def get_current_animation_name(self) -> str:
        return self.current_name

    # ------------------------------------------------------------------
    # Placeholders (mientras no haya sprites reales)
    # ------------------------------------------------------------------

    def _create_placeholder_animations(self) -> None:
        """Genera un gatito chibi de perfil (mirando a la derecha)."""
        w, h = self.size
        primary, secondary = CAT_STYLES.get(self.style, CAT_STYLES["orange_tabby"])

        def make_cat_frame(
            body_color,
            leg_phase: float = 0.0,
            tail_angle: float = 0.0,
            eye_open: bool = True,
            sit: bool = False,
        ):
            """
            Dibuja un gato de lado (cabeza a la derecha).
            leg_phase: -1..1 para animar patas al caminar
            """
            img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)

            # Colores auxiliares
            outline = (
                max(0, body_color[0] - 50),
                max(0, body_color[1] - 50),
                max(0, body_color[2] - 50),
                255,
            )
            pink = (255, 170, 180, 255)
            nose_color = (255, 120, 140, 255)
            eye_color = (50, 130, 210, 255) if self.style == "siamese" else (40, 40, 40, 255)
            eye_shine = (255, 255, 255, 220)

            # --- Cola (detrás) ---
            tail_base_x = w * 0.22
            tail_base_y = h * (0.55 if not sit else 0.62)
            # Cola curva con varios óvalos
            for i in range(5):
                t = i / 4.0
                tx = tail_base_x - w * 0.12 * t - w * 0.02
                ty = tail_base_y - h * 0.18 * t + tail_angle * (1 - t) * 0.4
                r = w * (0.07 - 0.01 * i)
                draw.ellipse([tx - r, ty - r, tx + r, ty + r], fill=body_color, outline=outline)

            # --- Cuerpo ---
            if sit:
                body = [w * 0.25, h * 0.45, w * 0.72, h * 0.88]
            else:
                body = [w * 0.22, h * 0.42, w * 0.70, h * 0.78]
            draw.ellipse(body, fill=body_color, outline=outline)

            # Manchas calico / siamese en el cuerpo
            if self.style == "calico":
                draw.ellipse([w * 0.35, h * 0.48, w * 0.50, h * 0.62], fill=secondary)
                draw.ellipse([w * 0.52, h * 0.58, w * 0.65, h * 0.72], fill=(250, 250, 250, 255))
            elif self.style == "siamese":
                draw.ellipse([w * 0.22, h * 0.55, w * 0.38, h * 0.75], fill=secondary)

            # --- Patas ---
            if not sit:
                # Delanteras (cerca de la cabeza)
                fl = leg_phase * h * 0.04
                draw.ellipse([w * 0.55, h * 0.70 + fl, w * 0.64, h * 0.92 + fl], fill=body_color, outline=outline)
                draw.ellipse([w * 0.48, h * 0.72 - fl, w * 0.57, h * 0.93 - fl], fill=body_color, outline=outline)
                # Traseras
                bl = -leg_phase * h * 0.04
                draw.ellipse([w * 0.28, h * 0.70 + bl, w * 0.38, h * 0.92 + bl], fill=body_color, outline=outline)
                draw.ellipse([w * 0.22, h * 0.72 - bl, w * 0.32, h * 0.93 - bl], fill=body_color, outline=outline)
            else:
                # Patas recogidas al sentarse
                draw.ellipse([w * 0.40, h * 0.72, w * 0.55, h * 0.90], fill=body_color, outline=outline)
                draw.ellipse([w * 0.30, h * 0.74, w * 0.44, h * 0.91], fill=body_color, outline=outline)

            # --- Cabeza (a la derecha) ---
            hx0, hy0 = w * 0.52, h * 0.12
            hx1, hy1 = w * 0.92, h * 0.58
            draw.ellipse([hx0, hy0, hx1, hy1], fill=body_color, outline=outline)

            if self.style == "calico":
                draw.ellipse([w * 0.58, h * 0.18, w * 0.72, h * 0.35], fill=secondary)
            if self.style == "siamese":
                draw.ellipse([w * 0.70, h * 0.30, w * 0.90, h * 0.55], fill=secondary)

            # Orejas puntiagudas
            # Oreja trasera
            draw.polygon([
                (w * 0.58, h * 0.28),
                (w * 0.55, h * 0.05),
                (w * 0.68, h * 0.22),
            ], fill=body_color, outline=outline)
            draw.polygon([
                (w * 0.58, h * 0.26),
                (w * 0.57, h * 0.10),
                (w * 0.64, h * 0.22),
            ], fill=pink)
            # Oreja delantera
            draw.polygon([
                (w * 0.72, h * 0.22),
                (w * 0.78, h * 0.02),
                (w * 0.88, h * 0.26),
            ], fill=body_color, outline=outline)
            draw.polygon([
                (w * 0.74, h * 0.22),
                (w * 0.78, h * 0.08),
                (w * 0.84, h * 0.24),
            ], fill=pink)

            # Ojo
            if eye_open:
                draw.ellipse([w * 0.72, h * 0.28, w * 0.84, h * 0.42], fill=eye_color)
                draw.ellipse([w * 0.76, h * 0.30, w * 0.80, h * 0.35], fill=eye_shine)
            else:
                draw.arc([w * 0.72, h * 0.30, w * 0.84, h * 0.42], 200, 340, fill=eye_color, width=2)

            # Nariz
            draw.polygon([
                (w * 0.88, h * 0.40),
                (w * 0.92, h * 0.44),
                (w * 0.88, h * 0.46),
            ], fill=nose_color)

            # Boca simple
            draw.arc([w * 0.84, h * 0.44, w * 0.92, h * 0.52], 0, 180, fill=outline, width=1)

            # Bigotes
            wy = h * 0.44
            for dy in (-4, 0, 4):
                draw.line([w * 0.86, wy + dy, w * 0.98, wy + dy - 1], fill=outline, width=1)
                draw.line([w * 0.70, wy + dy, w * 0.58, wy + dy + 1], fill=outline, width=1)

            return img

        # Idle – cola moviéndose
        idle_frames = [
            make_cat_frame(primary, leg_phase=0, tail_angle=0),
            make_cat_frame(primary, leg_phase=0, tail_angle=6),
            make_cat_frame(primary, leg_phase=0, tail_angle=0),
            make_cat_frame(primary, leg_phase=0, tail_angle=-5),
        ]
        self.add_animation(Animation("idle", idle_frames, fps=3.0, loop=True))

        # Walk – patas en fase
        walk_frames = [
            make_cat_frame(primary, leg_phase=1.0, tail_angle=4),
            make_cat_frame(secondary, leg_phase=0.3, tail_angle=0),
            make_cat_frame(primary, leg_phase=-1.0, tail_angle=-4),
            make_cat_frame(secondary, leg_phase=-0.3, tail_angle=0),
        ]
        self.add_animation(Animation("walk", walk_frames, fps=8.0, loop=True))

        # Sleep
        sleep_frames = [
            make_cat_frame(primary, leg_phase=0, tail_angle=8, eye_open=False, sit=True),
            make_cat_frame(primary, leg_phase=0, tail_angle=12, eye_open=False, sit=True),
        ]
        self.add_animation(Animation("sleep", sleep_frames, fps=1.5, loop=True))

        # Play – más movimiento de cola y patas
        play_frames = [
            make_cat_frame(primary, leg_phase=0.8, tail_angle=-10),
            make_cat_frame(primary, leg_phase=-0.8, tail_angle=10),
        ]
        self.add_animation(Animation("play", play_frames, fps=6.0, loop=True))

        # Sit
        sit_frames = [
            make_cat_frame(primary, leg_phase=0, tail_angle=3, sit=True),
            make_cat_frame(primary, leg_phase=0, tail_angle=6, sit=True),
        ]
        self.add_animation(Animation("sit", sit_frames, fps=2.0, loop=True))

    # ------------------------------------------------------------------
    # Carga de sprites reales (para cuando tengamos assets)
    # ------------------------------------------------------------------

    def load_from_folder(self, folder: Path, name: str, fps: float = 8.0, loop: bool = True) -> None:
        """
        Carga una animación desde una carpeta de PNGs ordenados
        (frame_001.png, frame_002.png, ... o 0.png, 1.png, etc.)
        """
        if not folder.exists():
            print(f"[AnimationManager] Carpeta no encontrada: {folder}")
            return

        files = sorted([
            f for f in folder.iterdir()
            if f.suffix.lower() in {".png", ".gif"} and f.is_file()
        ])

        if not files:
            print(f"[AnimationManager] No se encontraron imágenes en {folder}")
            return

        frames = []
        for f in files:
            try:
                img = Image.open(f).convert("RGBA")
                frames.append(img)
            except Exception as e:
                print(f"[AnimationManager] Error cargando {f}: {e}")

        if frames:
            self.add_animation(Animation(name, frames, fps=fps, loop=loop))
            print(f"[AnimationManager] Cargada animación '{name}' con {len(frames)} frames")


# ------------------------------------------------------------------
# Prueba rápida
# ------------------------------------------------------------------
if __name__ == "__main__":
    import tkinter as tk
    from core.window import PetWindow

    print("Probando AnimationManager + PetWindow...")
    print("Se ciclará entre idle → walk → sleep → play")
    print("Cierra la ventana o Ctrl+C para salir")

    root_test = tk.Tk()
    root_test.withdraw()  # no necesitamos esta ventana

    anim = AnimationManager(size=(96, 96))
    win = PetWindow(width=96, height=96)

    states = ["idle", "walk", "sleep", "play"]
    state_idx = 0
    last_change = time.time()

    def loop():
        global state_idx, last_change

        now = time.time()
        if now - last_change > 3.0:  # cambia cada 3 segundos
            state_idx = (state_idx + 1) % len(states)
            anim.play(states[state_idx], flipped=(state_idx % 2 == 1))
            last_change = now
            print(f"→ {states[state_idx]}")

        changed = anim.update()
        if changed or True:
            photo = anim.get_current_photo(master=win.root)
            win.set_image(photo)

        win.update()
        win.after(16, loop)  # ~60 fps de update

    anim.play("idle")
    loop()
    try:
        win.root.mainloop()
    except KeyboardInterrupt:
        win.destroy()
