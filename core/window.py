"""
core/window.py

Ventana transparente, sin bordes, always-on-top para el gatito de escritorio.
Diseñada para Windows 10/11 usando tkinter + atributos nativos.
"""

from __future__ import annotations

import tkinter as tk
from typing import Optional, Callable, Tuple


class PetWindow:
    """
    Ventana especializada para mostrar el sprite del gatito.
    Usa Toplevel si se pasa un master (recomendado: un solo Tk en toda la app).
    """

    TRANSPARENT_COLOR = "#FF00FF"

    def __init__(
        self,
        width: int = 128,
        height: int = 128,
        title: str = "DesktopCat",
        on_click: Optional[Callable] = None,
        on_drag: Optional[Callable[[int, int], None]] = None,
        master: Optional[tk.Misc] = None,
    ) -> None:
        self.width = width
        self.height = height
        self.on_click = on_click
        self.on_drag = on_drag

        if master is not None:
            self._root = tk.Toplevel(master)
            self._owns_root = False
        else:
            self._root = tk.Tk()
            self._owns_root = True

        self._root.title(title)
        self._root.overrideredirect(True)
        self._root.attributes("-topmost", True)
        self._root.config(bg=self.TRANSPARENT_COLOR)
        self._root.wm_attributes("-transparentcolor", self.TRANSPARENT_COLOR)
        try:
            self._root.attributes("-toolwindow", True)
        except tk.TclError:
            pass

        screen_w = self._root.winfo_screenwidth()
        screen_h = self._root.winfo_screenheight()
        start_x = screen_w - width - 80
        start_y = screen_h - height - 100
        self._root.geometry(f"{width}x{height}+{start_x}+{start_y}")

        self._label = tk.Label(
            self._root,
            bg=self.TRANSPARENT_COLOR,
            borderwidth=0,
            highlightthickness=0,
        )
        self._label.pack(fill=tk.BOTH, expand=True)

        self._drag_start_x = 0
        self._drag_start_y = 0
        self._is_dragging = False

        self._label.bind("<Button-1>", self._on_mouse_down)
        self._label.bind("<B1-Motion>", self._on_mouse_drag)
        self._label.bind("<ButtonRelease-1>", self._on_mouse_up)
        self._label.bind("<Double-Button-1>", self._on_double_click)

    def set_image(self, photo_image: tk.PhotoImage) -> None:
        self._label.configure(image=photo_image)
        self._label.image = photo_image

    def set_size(self, width: int, height: int) -> None:
        self.width = width
        self.height = height
        x = self._root.winfo_x()
        y = self._root.winfo_y()
        self._root.geometry(f"{width}x{height}+{x}+{y}")

    def move_to(self, x: int, y: int) -> None:
        self._root.geometry(f"+{int(x)}+{int(y)}")

    def get_position(self) -> Tuple[int, int]:
        return self._root.winfo_x(), self._root.winfo_y()

    def get_center(self) -> Tuple[int, int]:
        x, y = self.get_position()
        return x + self.width // 2, y + self.height // 2

    def show(self) -> None:
        self._root.deiconify()

    def hide(self) -> None:
        self._root.withdraw()

    def destroy(self) -> None:
        try:
            self._root.destroy()
        except tk.TclError:
            pass

    def update(self) -> None:
        """Solo necesario si esta ventana es el único Tk (sin master)."""
        if not self._owns_root:
            return
        try:
            self._root.update_idletasks()
            self._root.update()
        except tk.TclError:
            pass

    def after(self, ms: int, callback: Callable) -> str:
        return self._root.after(ms, callback)

    def after_cancel(self, id_: str) -> None:
        try:
            self._root.after_cancel(id_)
        except tk.TclError:
            pass

    @property
    def root(self) -> tk.Misc:
        return self._root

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
        pass
