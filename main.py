"""
main.py

Punto de entrada del Desktop Cat.
Lanza uno o más gatitos según la configuración.
"""

from __future__ import annotations

import sys
import time
import signal
from typing import List

from core.pet import Pet
from config.settings import get_settings


def main() -> None:
    print("=" * 50)
    print("  Desktop Cat – Gatito de Escritorio")
    print("=" * 50)

    settings = get_settings()

    # Leer cuántos gatos están habilitados (máximo 3)
    max_cats = settings.get("max_cats", 3)
    cats_config = settings.get("cats", [])

    enabled_cats = [c for c in cats_config if c.get("enabled", True)]
    enabled_cats = enabled_cats[:max_cats]

    if not enabled_cats:
        # Si no hay ninguno configurado, crear uno por defecto
        enabled_cats = [{"id": 1, "enabled": True, "style": "orange_tabby", "scale": 1.0}]

    pets: List[Pet] = []

    print(f"Iniciando {len(enabled_cats)} gatito(s)...")

    for i, cat_cfg in enumerate(enabled_cats):
        style = cat_cfg.get("style", "orange_tabby")
        scale = cat_cfg.get("scale", 1.0)
        size = (int(96 * scale), int(96 * scale))

        # Posiciones iniciales un poco separadas
        start_x = 150 + i * 120
        start_y = 200 + i * 40

        pet = Pet(
            style=style,
            size=size,
            start_pos=(start_x, start_y),
        )
        pets.append(pet)
        print(f"  → Gatito {i+1} ({style}) listo")

    print("\nControles:")
    print("  - Click en el gatito → acariciar / despertar")
    print("  - Arrastrar → moverlo")
    print("  - Ctrl+C → salir")
    print("-" * 50)

    # Manejo limpio de Ctrl+C
    def signal_handler(sig, frame):
        print("\nCerrando gatitos...")
        for p in pets:
            p.destroy()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)

    # Loop principal
    fps = 45
    frame_time = 1.0 / fps

    try:
        while True:
            start = time.time()

            for pet in pets:
                pet.update()

            elapsed = time.time() - start
            sleep_time = frame_time - elapsed
            if sleep_time > 0:
                time.sleep(sleep_time)

    except KeyboardInterrupt:
        signal_handler(None, None)
    except Exception as e:
        print(f"Error en el loop principal: {e}")
        for p in pets:
            p.destroy()
        raise


if __name__ == "__main__":
    main()
