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


class AnimationManager:
    """
    Gestiona todas las animaciones de un gatito y el frame actual.
    """

    def __init__(self, size: Tuple[int, int] = (64, 64)) -> None:
        self.size = size
        self.animations: Dict[str, Animation] = {}
        self.current_name: str = "idle"
        self.current_frame_index: int = 0
        self.flipped: bool = False
        self._last_frame_time: float = time.time()
        self._finished_one_shot: bool = False

        # PhotoImage actual (para tkinter)
        self._current_photo: Optional[tk.PhotoImage] = None

        # Crear animaciones placeholder por defecto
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
        """Genera animaciones simples con formas para poder probar sin assets."""
        w, h = self.size

        def make_cat_frame(body_color, ear_offset=0, tail_angle=0, eye_open=True):
            img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)

            # Cuerpo (óvalo)
            body = [w*0.2, h*0.35, w*0.8, h*0.85]
            draw.ellipse(body, fill=body_color)

            # Cabeza
            head = [w*0.25, h*0.1, w*0.75, h*0.55]
            draw.ellipse(head, fill=body_color)

            # Orejas
            ear_l = [w*0.28 + ear_offset, h*0.05, w*0.42, h*0.28]
            ear_r = [w*0.58, h*0.05, w*0.72 - ear_offset, h*0.28]
            draw.polygon([
                (ear_l[0], ear_l[3]),
                (ear_l[0] + 6, ear_l[1]),
                (ear_l[2], ear_l[3])
            ], fill=body_color)
            draw.polygon([
                (ear_r[0], ear_r[3]),
                (ear_r[2] - 6, ear_r[1]),
                (ear_r[2], ear_r[3])
            ], fill=body_color)

            # Ojos
            if eye_open:
                draw.ellipse([w*0.35, h*0.25, w*0.45, h*0.35], fill=(30, 30, 30, 255))
                draw.ellipse([w*0.55, h*0.25, w*0.65, h*0.35], fill=(30, 30, 30, 255))
            else:
                # Ojos cerrados (línea)
                draw.line([w*0.35, h*0.30, w*0.45, h*0.30], fill=(30, 30, 30, 255), width=2)
                draw.line([w*0.55, h*0.30, w*0.65, h*0.30], fill=(30, 30, 30, 255), width=2)

            # Cola simple
            tail_y = h * 0.6 + tail_angle
            draw.ellipse([w*0.75, tail_y, w*0.95, tail_y + h*0.25], fill=body_color)

            return img

        orange = (255, 140, 40, 255)
        darker = (220, 100, 20, 255)

        # Idle (2 frames, cola moviéndose un poco)
        idle_frames = [
            make_cat_frame(orange, ear_offset=0, tail_angle=0),
            make_cat_frame(orange, ear_offset=0, tail_angle=3),
        ]
        self.add_animation(Animation("idle", idle_frames, fps=2.5, loop=True))

        # Walk (4 frames)
        walk_frames = [
            make_cat_frame(orange, ear_offset=-1, tail_angle=-2),
            make_cat_frame(darker, ear_offset=0, tail_angle=0),
            make_cat_frame(orange, ear_offset=1, tail_angle=2),
            make_cat_frame(darker, ear_offset=0, tail_angle=0),
        ]
        self.add_animation(Animation("walk", walk_frames, fps=8.0, loop=True))

        # Sleep
        sleep_frames = [
            make_cat_frame(orange, ear_offset=0, tail_angle=5, eye_open=False),
            make_cat_frame(orange, ear_offset=0, tail_angle=7, eye_open=False),
        ]
        self.add_animation(Animation("sleep", sleep_frames, fps=1.5, loop=True))

        # Play / happy (orejas más arriba)
        play_frames = [
            make_cat_frame(orange, ear_offset=-2, tail_angle=-4),
            make_cat_frame(orange, ear_offset=2, tail_angle=4),
        ]
        self.add_animation(Animation("play", play_frames, fps=6.0, loop=True))

        # Sit
        sit_frames = [make_cat_frame(orange, ear_offset=0, tail_angle=0)]
        self.add_animation(Animation("sit", sit_frames, fps=1.0, loop=True))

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
