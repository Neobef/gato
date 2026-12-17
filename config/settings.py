"""
config/settings.py

Carga, guarda y gestiona la configuración del usuario.
Usa default_config.json como base y data/user_config.json para los cambios del usuario.
"""

from __future__ import annotations

import json
import copy
from pathlib import Path
from typing import Any

# Rutas relativas al proyecto
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "default_config.json"
USER_CONFIG_PATH = PROJECT_ROOT / "data" / "user_config.json"


class Settings:
    """Singleton simple para la configuración de la aplicación."""

    _instance: Settings | None = None

    def __new__(cls) -> Settings:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return
        self._data: dict[str, Any] = {}
        self.load()
        self._initialized = True

    def load(self) -> None:
        """Carga la configuración: primero defaults, luego sobrescribe con user_config si existe."""
        # Cargar defaults
        if DEFAULT_CONFIG_PATH.exists():
            with open(DEFAULT_CONFIG_PATH, "r", encoding="utf-8") as f:
                self._data = json.load(f)
        else:
            self._data = {}

        # Sobrescribir con configuración del usuario
        if USER_CONFIG_PATH.exists():
            try:
                with open(USER_CONFIG_PATH, "r", encoding="utf-8") as f:
                    user_data = json.load(f)
                self._deep_update(self._data, user_data)
            except (json.JSONDecodeError, OSError) as e:
                print(f"[Settings] Error leyendo user_config.json: {e}")

    def save(self) -> None:
        """Guarda solo los datos actuales en data/user_config.json."""
        USER_CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(USER_CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(self._data, f, indent=2, ensure_ascii=False)

    def get(self, key_path: str, default: Any = None) -> Any:
        """
        Obtiene un valor usando notación de punto.
        Ejemplo: settings.get("weather.latitude")
        """
        keys = key_path.split(".")
        value = self._data
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        return value

    def set(self, key_path: str, value: Any) -> None:
        """
        Establece un valor usando notación de punto y guarda automáticamente.
        Ejemplo: settings.set("features.sounds_enabled", True)
        """
        keys = key_path.split(".")
        data = self._data
        for key in keys[:-1]:
            if key not in data or not isinstance(data[key], dict):
                data[key] = {}
            data = data[key]
        data[keys[-1]] = value
        self.save()

    def get_all(self) -> dict[str, Any]:
        """Devuelve una copia profunda de toda la configuración."""
        return copy.deepcopy(self._data)

    def reset_to_defaults(self) -> None:
        """Vuelve a los valores por defecto y elimina la config de usuario."""
        if USER_CONFIG_PATH.exists():
            USER_CONFIG_PATH.unlink()
        self.load()

    @staticmethod
    def _deep_update(base: dict, override: dict) -> None:
        """Actualiza recursivamente un diccionario con otro."""
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                Settings._deep_update(base[key], value)
            else:
                base[key] = value


# Atajo conveniente
def get_settings() -> Settings:
    return Settings()
