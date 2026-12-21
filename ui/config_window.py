"""
ui/config_window.py

- Icono de cama de gato en la bandeja del sistema (system tray)
- Ventana de configuración completa
- Todas las opciones principales del gatito
"""

from __future__ import annotations

import threading
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Callable, Optional, List
from pathlib import Path

from PIL import Image, ImageDraw
import pystray
from pystray import MenuItem as item

from config.settings import get_settings
from weather.weather_service import get_weather_service


MOOD_LABELS = {
    "normal": "Normal",
    "playful": "Juguetón ☀️",
    "sleepy": "Dormilón 🌙",
    "rainy": "Busca refugio 🌧️",
    "cozy": "Acurrucado ❄️",
}


# ------------------------------------------------------------------
# Generar icono de cama de gato (placeholder)
# ------------------------------------------------------------------
def create_cat_bed_icon(size: int = 64) -> Image.Image:
    """Genera un icono simple de cama de gato con Pillow."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Cama (óvalo base)
    margin = size // 8
    draw.ellipse(
        [margin, size // 2, size - margin, size - margin // 2],
        fill=(180, 120, 80, 255),  # marrón
        outline=(120, 70, 40, 255),
    )

    # Cojín
    draw.ellipse(
        [margin + 4, size // 2 + 2, size - margin - 4, size - margin],
        fill=(240, 200, 160, 255),
    )

    # Gatito pequeño dormido encima
    cat_y = size // 2 - 4
    # Cuerpo
    draw.ellipse(
        [size // 2 - 12, cat_y, size // 2 + 12, cat_y + 16],
        fill=(255, 140, 40, 255),
    )
    # Cabeza
    draw.ellipse(
        [size // 2 - 8, cat_y - 10, size // 2 + 8, cat_y + 4],
        fill=(255, 140, 40, 255),
    )
    # Orejas
    draw.polygon(
        [
            (size // 2 - 7, cat_y - 4),
            (size // 2 - 10, cat_y - 14),
            (size // 2 - 2, cat_y - 6),
        ],
        fill=(255, 140, 40, 255),
    )
    draw.polygon(
        [
            (size // 2 + 7, cat_y - 4),
            (size // 2 + 10, cat_y - 14),
            (size // 2 + 2, cat_y - 6),
        ],
        fill=(255, 140, 40, 255),
    )

    return img


# ------------------------------------------------------------------
# Ventana de configuración
# ------------------------------------------------------------------
class ConfigWindow:
    """Ventana de configuración del Desktop Cat."""

    def __init__(self, on_save: Optional[Callable] = None, on_close_app: Optional[Callable] = None):
        self.settings = get_settings()
        self.on_save = on_save
        self.on_close_app = on_close_app
        self.window: Optional[tk.Toplevel] = None
        self._vars = {}

    def open(self, parent: Optional[tk.Tk] = None) -> None:
        if self.window is not None and self.window.winfo_exists():
            self.window.lift()
            self.window.focus_force()
            return

        self.window = tk.Toplevel(parent) if parent else tk.Tk()
        self.window.title("Configuración – Desktop Cat")
        self.window.geometry("420x700")
        self.window.resizable(False, False)
        # Asegurar que se vea por encima de los gatitos
        self.window.attributes("-topmost", True)
        self.window.lift()
        self.window.focus_force()
        self.window.after(300, lambda: self.window.attributes("-topmost", False) if self.window else None)

        # Estilo
        style = ttk.Style()
        style.configure("TCheckbutton", font=("Segoe UI", 10))
        style.configure("TLabel", font=("Segoe UI", 10))
        style.configure("Header.TLabel", font=("Segoe UI", 12, "bold"))

        main_frame = ttk.Frame(self.window, padding=15)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # --- Sección: Gatitos ---
        ttk.Label(main_frame, text="Gatitos", style="Header.TLabel").pack(anchor="w", pady=(0, 5))

        self._vars["max_cats"] = tk.IntVar(value=self.settings.get("max_cats", 3))
        row = ttk.Frame(main_frame)
        row.pack(fill=tk.X, pady=2)
        ttk.Label(row, text="Cantidad de gatos:").pack(side=tk.LEFT)
        ttk.Spinbox(row, from_=1, to=3, width=5, textvariable=self._vars["max_cats"]).pack(side=tk.RIGHT)

        style_labels = {
            "orange_tabby": "Naranja atigrado",
            "black": "Negro",
            "white": "Blanco",
            "calico": "Calico",
            "gray_tabby": "Gris atigrado",
            "siamese": "Siamés",
        }
        available = self.settings.get("available_styles", list(style_labels.keys()))
        style_values = [style_labels.get(s, s) for s in available]
        self._style_key_by_label = {v: k for k, v in style_labels.items()}

        cats_cfg = self.settings.get("cats", [])
        self._cat_style_vars = []
        for i in range(3):
            row = ttk.Frame(main_frame)
            row.pack(fill=tk.X, pady=2)
            ttk.Label(row, text=f"Estilo gato {i+1}:").pack(side=tk.LEFT)
            current_style = cats_cfg[i].get("style", "orange_tabby") if i < len(cats_cfg) else "orange_tabby"
            label = style_labels.get(current_style, current_style)
            var = tk.StringVar(value=label)
            self._cat_style_vars.append(var)
            ttk.Combobox(row, textvariable=var, values=style_values, state="readonly", width=16).pack(side=tk.RIGHT)

        # --- Sección: Funciones ---
        ttk.Label(main_frame, text="Funciones", style="Header.TLabel").pack(anchor="w", pady=(15, 5))

        features = [
            ("sounds_enabled", "Sonidos (maullidos / ronroneos)"),
            ("user_interactions_enabled", "Interacciones del usuario (click / acariciar)"),
            ("mouse_chase_enabled", "Perseguir el mouse"),
            ("window_climbing_enabled", "Subirse a ventanas (futuro)"),
            ("icon_play_animation_enabled", "Animaciones con iconos del escritorio"),
            ("weather_reactions_enabled", "Reaccionar al clima"),
        ]

        for key, label in features:
            var = tk.BooleanVar(value=self.settings.get(f"features.{key}", True))
            self._vars[f"features.{key}"] = var
            ttk.Checkbutton(main_frame, text=label, variable=var).pack(anchor="w", pady=2)

        # --- Sección: Clima ---
        ttk.Label(main_frame, text="Clima (Chile)", style="Header.TLabel").pack(anchor="w", pady=(15, 5))

        self._vars["weather.enabled"] = tk.BooleanVar(value=self.settings.get("weather.enabled", True))
        ttk.Checkbutton(main_frame, text="Activar clima", variable=self._vars["weather.enabled"]).pack(anchor="w")

        # Ubicaciones predefinidas de Chile
        locations = {
            "Santiago": (-33.4489, -70.6693),
            "Valparaíso": (-33.0472, -71.6127),
            "Concepción": (-36.8201, -73.0444),
            "La Serena": (-29.9027, -71.2519),
            "Antofagasta": (-23.6509, -70.3975),
            "Temuco": (-38.7359, -72.5904),
            "Puerto Montt": (-41.4693, -72.9424),
            "Punta Arenas": (-53.1638, -70.9171),
        }

        current_name = self.settings.get("weather.location_name", "Santiago")
        self._vars["location_name"] = tk.StringVar(value=current_name)

        row = ttk.Frame(main_frame)
        row.pack(fill=tk.X, pady=4)
        ttk.Label(row, text="Ciudad:").pack(side=tk.LEFT)
        combo = ttk.Combobox(row, textvariable=self._vars["location_name"], values=list(locations.keys()), state="readonly", width=18)
        combo.pack(side=tk.RIGHT)
        self._locations = locations

        self._vars["weather.update_interval_minutes"] = tk.IntVar(
            value=self.settings.get("weather.update_interval_minutes", 30)
        )
        row = ttk.Frame(main_frame)
        row.pack(fill=tk.X, pady=2)
        ttk.Label(row, text="Actualizar cada (minutos):").pack(side=tk.LEFT)
        ttk.Spinbox(row, from_=5, to=120, width=5, textvariable=self._vars["weather.update_interval_minutes"]).pack(side=tk.RIGHT)

        # Info del clima actual
        weather_frame = ttk.LabelFrame(main_frame, text="Clima actual", padding=8)
        weather_frame.pack(fill=tk.X, pady=(10, 0))

        self._weather_label = ttk.Label(
            weather_frame,
            text="Cargando clima...",
            wraplength=360,
            justify=tk.LEFT,
        )
        self._weather_label.pack(anchor="w")

        ttk.Button(weather_frame, text="Actualizar ahora", command=self._refresh_weather).pack(anchor="e", pady=(6, 0))

        # Cargar clima al abrir
        self.window.after(200, self._refresh_weather)

        # --- Botones ---
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=(20, 0))

        ttk.Button(btn_frame, text="Guardar", command=self._save).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btn_frame, text="Cancelar", command=self._close).pack(side=tk.RIGHT)
        ttk.Button(btn_frame, text="Restablecer defaults", command=self._reset).pack(side=tk.LEFT)

        self.window.protocol("WM_DELETE_WINDOW", self._close)

    def _refresh_weather(self) -> None:
        """Consulta el clima y actualiza el texto en la ventana."""
        try:
            service = get_weather_service()
            info = service.get_current(force=True)
            if info is None:
                self._weather_label.config(text="No se pudo obtener el clima.\nRevisa tu conexión o desactiva la función.")
                return

            mood_text = MOOD_LABELS.get(info.cat_mood, info.cat_mood)
            day_night = "Día" if info.is_day else "Noche"
            text = (
                f"📍 {info.location_name}\n"
                f"🌡️ {info.temperature_c:.1f} °C  ·  {info.description} ({day_night})\n"
                f"💧 Humedad: {info.humidity}%  ·  💨 Viento: {info.wind_speed_kmh:.0f} km/h\n"
                f"😺 Humor del gatito: {mood_text}"
            )
            self._weather_label.config(text=text)
        except Exception as e:
            self._weather_label.config(text=f"Error al obtener clima: {e}")

    def _save(self) -> None:
        # Guardar features
        for key, var in self._vars.items():
            if key.startswith("features."):
                self.settings.set(key, var.get())

        # Máximo de gatos y estilos
        max_cats = self._vars["max_cats"].get()
        self.settings.set("max_cats", max_cats)

        cats = []
        for i in range(3):
            label = self._cat_style_vars[i].get()
            style_key = self._style_key_by_label.get(label, "orange_tabby")
            cats.append({
                "id": i + 1,
                "enabled": i < max_cats,
                "style": style_key,
                "scale": 1.0,
                "start_x": None,
                "start_y": None,
            })
        self.settings.set("cats", cats)

        # Clima
        self.settings.set("weather.enabled", self._vars["weather.enabled"].get())
        self.settings.set("weather.update_interval_minutes", self._vars["weather.update_interval_minutes"].get())

        loc_name = self._vars["location_name"].get()
        if loc_name in self._locations:
            lat, lon = self._locations[loc_name]
            self.settings.set("weather.location_name", loc_name)
            self.settings.set("weather.latitude", lat)
            self.settings.set("weather.longitude", lon)

        if self.on_save:
            self.on_save()

        messagebox.showinfo("Guardado", "Configuración guardada correctamente.\nAlgunos cambios se aplican al reiniciar.")
        self._close()

    def _reset(self) -> None:
        if messagebox.askyesno("Restablecer", "¿Volver a la configuración por defecto?"):
            self.settings.reset_to_defaults()
            messagebox.showinfo("Listo", "Configuración restablecida. Reinicia el programa.")
            self._close()

    def _close(self) -> None:
        if self.window:
            self.window.destroy()
            self.window = None


# ------------------------------------------------------------------
# Icono de bandeja del sistema
# ------------------------------------------------------------------
class TrayIcon:
    """
    Icono de cama de gato en la bandeja del sistema.
    """

    def __init__(
        self,
        on_open_config: Optional[Callable] = None,
        on_quit: Optional[Callable] = None,
    ):
        self.on_open_config = on_open_config
        self.on_quit = on_quit
        self.icon: Optional[pystray.Icon] = None
        self._thread: Optional[threading.Thread] = None
        self._tooltip_updater_running = False

    def start(self) -> None:
        image = create_cat_bed_icon(64)

        menu = (
            item("Abrir configuración", self._open_config, default=True),
            item("Actualizar clima", self._update_tooltip),
            item("Salir", self._quit),
        )

        self.icon = pystray.Icon(
            "DesktopCat",
            image,
            "Desktop Cat – Cama de gato",
            menu,
        )

        # pystray necesita su propio hilo
        self._thread = threading.Thread(target=self.icon.run, daemon=True)
        self._thread.start()

        # Actualizar tooltip con clima al poco de iniciar
        self._tooltip_updater_running = True
        threading.Thread(target=self._tooltip_loop, daemon=True).start()

    def stop(self) -> None:
        self._tooltip_updater_running = False
        if self.icon:
            self.icon.stop()

    def _update_tooltip(self, icon=None, item=None) -> None:
        """Actualiza el texto del icono con el clima actual."""
        if not self.icon:
            return
        try:
            service = get_weather_service()
            info = service.get_current()
            if info:
                mood = MOOD_LABELS.get(info.cat_mood, info.cat_mood)
                title = (
                    f"Desktop Cat\n"
                    f"{info.location_name}: {info.temperature_c:.0f}°C, {info.description}\n"
                    f"Humor: {mood}"
                )
            else:
                title = "Desktop Cat – Cama de gato"
            self.icon.title = title
        except Exception:
            if self.icon:
                self.icon.title = "Desktop Cat – Cama de gato"

    def _tooltip_loop(self) -> None:
        """Actualiza el tooltip cada cierto tiempo."""
        import time as _time
        # Primera actualización rápida
        _time.sleep(3)
        while self._tooltip_updater_running:
            self._update_tooltip()
            _time.sleep(15 * 60)  # cada 15 minutos

    def _open_config(self, icon=None, item=None) -> None:
        if self.on_open_config:
            self.on_open_config()

    def _quit(self, icon=None, item=None) -> None:
        if self.on_quit:
            self.on_quit()
        self.stop()


# ------------------------------------------------------------------
# Prueba rápida
# ------------------------------------------------------------------
if __name__ == "__main__":
    print("Probando icono de bandeja + configuración...")
    print("Busca el icono de cama de gato en la bandeja del sistema.")
    print("Click derecho → Abrir configuración / Salir")

    root = tk.Tk()
    root.withdraw()

    config = ConfigWindow(
        on_save=lambda: print("Configuración guardada"),
        on_close_app=lambda: root.quit(),
    )

    def open_config():
        # pystray corre en otro hilo, hay que programar en el hilo de tk
        root.after(0, lambda: config.open(parent=root))

    tray = TrayIcon(
        on_open_config=open_config,
        on_quit=lambda: root.after(0, root.quit),
    )
    tray.start()

    try:
        root.mainloop()
    finally:
        tray.stop()
        print("Cerrado.")
