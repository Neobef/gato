"""
main.py

Punto de entrada del Desktop Cat.
Lanza uno o más gatitos según la configuración e integra
el icono de cama de gato en la bandeja del sistema.
"""

from __future__ import annotations

import sys
import time
import signal
import threading
from typing import List, Optional

import tkinter as tk

from core.pet import Pet
from config.settings import get_settings
from ui.config_window import ConfigWindow, TrayIcon


class DesktopCatApp:
    """Aplicación principal que gestiona gatitos + bandeja + configuración."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.pets: List[Pet] = []
        self._running = True
        self._open_config_requested = False

        # Un solo root de tkinter para toda la app
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.title("DesktopCat-Root")

        self.config_window = ConfigWindow(
            on_save=self._on_config_saved,
            on_close_app=self.quit,
        )
        self.tray = TrayIcon(
            on_open_config=self._request_open_config,
            on_quit=self.quit,
        )

    def start(self) -> None:
        print("=" * 50)
        print("  Desktop Cat – Gatito de Escritorio")
        print("=" * 50)

        self._spawn_pets()

        print("\nControles:")
        print("  - Click en el gatito  → acariciar / despertar")
        print("  - Arrastrar           → moverlo")
        print("  - Icono cama (bandeja)→ configuración / salir")
        print("  - Ctrl+C              → salir")
        print("-" * 50)

        # Iniciar icono de bandeja
        self.tray.start()

        # Manejo de Ctrl+C
        signal.signal(signal.SIGINT, lambda s, f: self.quit())

        # Loop principal
        self._main_loop()

    def _spawn_pets(self) -> None:
        """Crea los gatitos según la configuración actual."""
        # Limpiar gatos anteriores si existen
        for p in self.pets:
            p.destroy()
        self.pets.clear()

        max_cats = self.settings.get("max_cats", 3)
        cats_config = self.settings.get("cats", [])

        enabled_cats = [c for c in cats_config if c.get("enabled", True)]
        enabled_cats = enabled_cats[:max_cats]

        if not enabled_cats:
            enabled_cats = [{"id": 1, "enabled": True, "style": "orange_tabby", "scale": 1.0}]

        print(f"Iniciando {len(enabled_cats)} gatito(s)...")

        for i, cat_cfg in enumerate(enabled_cats):
            style = cat_cfg.get("style", "orange_tabby")
            scale = float(cat_cfg.get("scale", 1.0))
            size = (int(96 * scale), int(96 * scale))

            start_x = 150 + i * 130
            start_y = 200 + i * 50

            pet = Pet(
                style=style,
                size=size,
                start_pos=(start_x, start_y),
                master=self.root,
            )
            self.pets.append(pet)
            print(f"  → Gatito {i+1} ({style}) listo")

    def _main_loop(self) -> None:
        fps = 45
        frame_time = 1.0 / fps

        try:
            while self._running:
                start = time.time()

                # Abrir config si el icono de bandeja lo pidió
                if self._open_config_requested:
                    self._open_config_requested = False
                    try:
                        self.config_window.open(parent=self.root)
                    except Exception as e:
                        print(f"[App] Error abriendo configuración: {e}")

                for pet in self.pets:
                    pet.update()

                try:
                    self.root.update_idletasks()
                    self.root.update()
                except tk.TclError:
                    break

                elapsed = time.time() - start
                sleep_time = frame_time - elapsed
                if sleep_time > 0:
                    time.sleep(sleep_time)

        except KeyboardInterrupt:
            pass
        finally:
            self.quit()

    def _request_open_config(self) -> None:
        """Llamado desde el hilo del tray (solo marca la bandera)."""
        self._open_config_requested = True

    def _open_config(self) -> None:
        """Abre la ventana de configuración en el hilo de tkinter."""
        self._open_config_requested = True

    def _on_config_saved(self) -> None:
        """Se llama cuando el usuario guarda la configuración."""
        print("[App] Configuración guardada. Reiniciando gatitos...")
        # Recargar settings y recrear gatos
        self.settings.load()
        self._spawn_pets()

    def quit(self) -> None:
        if not self._running:
            return
        self._running = False
        print("\nCerrando Desktop Cat...")

        for p in self.pets:
            try:
                p.destroy()
            except Exception:
                pass
        self.pets.clear()

        try:
            self.tray.stop()
        except Exception:
            pass

        try:
            self.root.destroy()
        except Exception:
            pass

        # Forzar salida limpia
        sys.exit(0)


def main() -> None:
    app = DesktopCatApp()
    app.start()


if __name__ == "__main__":
    main()
