"""
core/window.py

Ventana transparente, sin bordes, always-on-top para el gatito de escritorio.
Diseñada para Windows 10/11 usando tkinter + atributos nativos.

Características:
- Frameless (sin barra de título ni bordes)
- Always on top
- Fondo transparente (usa un color clave)
- No aparece en la barra de tareas
- Se puede hacer click-through o no según se necesite más adelante
"""

from __future__ import annotations

import tkinter as tk
from typing import Optional, Callable, Tuple


class PetWindow:
    """
    Ventana especializada para mostrar el sprite del gatito.
    """

    # Color que se usará como transparente (magenta típico)
    TRANSPARENT_COLOR = "#FF00FF"

    def __init__(
        self,
        width: int = 128,
        height: int = 128,
        title: str = "DesktopCat",
        on_click: Optional[Callable] = None,
        on_drag: Optional[Callable[[int, int], None]] = None,
    ) -> None:
        self.width = width
        self.height = height
        self.on_click = on_click
        self.on_drag = on_drag

        self._root = tk.Tk()
        self._root.title(title)

        # Quitar bordes y barra de título
        self._root.overrideredirect(True)

        # Siempre encima de otras ventanas
        self._root.attributes("-topmost", True)

        # Color de transparencia (Windows)
        self._root.config(bg=self.TRANSPARENT_COLOR)
        self._root.wm_attributes("-transparentcolor", self.TRANSPARENT_COLOR)

        # No mostrar en la barra de tareas (Tool window)
        self._root.attributes("-toolwindow", True)

        # Tamaño y posición inicial (esquina inferior derecha-ish)
        screen_w = self._root.winfo_screenwidth()
        screen_h = self._root.winfo_screenheight()
        start_x = screen_w - width - 80
        start_y = screen_h - height - 100
        self._root.geometry(f"{width}x{height}+{start_x}+{start_y}")

        # Canvas / Label donde se dibujará el sprite
        self._label = tk.Label(
            self._root,
            bg=self.TRANSPARENT_COLOR,
            borderwidth=0,
            highlightthickness=0,
        )
        self._label.pack(fill=tk.BOTH, expand=True)

        # Variables para arrastre
        self._drag_start_x = 0
        self._drag_start_y = 0
        self._is_dragging = False

        # Eventos de mouse
        self._label.bind("<Button-1>", self._on_mouse_down)
        self._label.bind("<B1-Motion>", self._on_mouse_drag)
        self._label.bind("<ButtonRelease-1>", self._on_mouse_up)
        self._label.bind("<Double-Button-1>", self._on_double_click)

        # Evitar que la ventana tome el foco de forma agresiva
        self._root.focus_set()

    # ------------------------------------------------------------------
    # API pública
    # ------------------------------------------------------------------

    def set_image(self, photo_image: tk.PhotoImage) -> None:
        """Actualiza el sprite mostrado."""
        self._label.configure(image=photo_image)
        self._label.image = photo_image  # evitar garbage collection

    def set_size(self, width: int, height: int) -> None:
        """Cambia el tamaño de la ventana."""
        self.width = width
        self.height = height
        x = self._root.winfo_x()
        y = self._root.winfo_y()
        self._root.geometry(f"{width}x{height}+{x}+{y}")

    def move_to(self, x: int, y: int) -> None:
        """Mueve la ventana a coordenadas de pantalla absolutas."""
        self._root.geometry(f"+{x}+{y}")

    def get_position(self) -> Tuple[int, int]:
        """Devuelve (x, y) de la esquina superior izquierda."""
        return self._root.winfo_x(), self._root.winfo_y()

    def get_center(self) -> Tuple[int, int]:
        """Devuelve el centro de la ventana."""
        x, y = self.get_position()
        return x + self.width // 2, y + self.height // 2

    def show(self) -> None:
        self._root.deiconify()

    def hide(self) -> None:
        self._root.withdraw()

    def destroy(self) -> None:
        self._root.destroy()

    def update(self) -> None:
        """Procesa eventos de tkinter (llamar desde el loop principal)."""
        try:
            self._root.update_idletasks()
            self._root.update()
        except tk.TclError:
            # La ventana ya fue destruida
            pass

    def after(self, ms: int, callback: Callable) -> str:
        """Programar un callback (útil para animaciones)."""
        return self._root.after(ms, callback)

    def after_cancel(self, id_: str) -> None:
        self._root.after_cancel(id_)

    @property
    def root(self) -> tk.Tk:
        """Acceso al root de tkinter (por si se necesita)."""
        return self._root

    # ------------------------------------------------------------------
    # Eventos internos de mouse
    # ------------------------------------------------------------------

    def _on_mouse_down(self, event: tk.Event) -> None:
        self._drag_start_x = event.x_root - self._root.winfo_x()
        self._drag_start_y = event.y_root - self._root.winfo_y()
        self._is_dragging = False

    def _on_mouse_drag(self, event: tk.Event) -> None:
        self._is_dragging = True
        new_x = event.x_root - self._drag_start_x
        new_y = event.y_root - self._drag_start_y
        self.move_to(new_x, new_y)
        if self.on_drag:
            self.on_drag(new_x, new_y)

    def _on_mouse_up(self, event: tk.Event) -> None:
        if not self._is_dragging and self.on_click:
            self.on_click()
        self._is_dragging = False

    def _on_double_click(self, event: tk.Event) -> None:
        # Por ahora no hacemos nada especial, se puede conectar después
        pass


# ------------------------------------------------------------------
# Función de prueba rápida (se puede ejecutar este archivo solo)
# ------------------------------------------------------------------
if __name__ == "__main__":
    import time

    print("Probando PetWindow... (cierra la ventana o Ctrl+C para salir)")

    def on_click():
        print("¡Click en el gatito!")

    win = PetWindow(width=100, height=100, on_click=on_click)

    # Crear un cuadrado de color solo para ver la ventana
    from PIL import Image, ImageTk, ImageDraw

    img = Image.new("RGBA", (100, 100), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse((10, 10, 90, 90), fill=(255, 140, 0, 255))  # naranja
    photo = ImageTk.PhotoImage(img)
    win.set_image(photo)

    try:
        while True:
            win.update()
            time.sleep(0.01)
    except KeyboardInterrupt:
        win.destroy()
        print("Cerrado.")
