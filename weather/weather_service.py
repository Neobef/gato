"""
weather/weather_service.py

Servicio de clima usando Open-Meteo (gratis, sin API key).
Diseñado para ubicaciones en Chile.

Devuelve información simple y un "mood" que puede influir
en el comportamiento del gatito.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Optional
import requests

from config.settings import get_settings


@dataclass
class WeatherInfo:
    """Información de clima simplificada."""
    location_name: str
    temperature_c: float
    weather_code: int
    description: str
    is_day: bool
    humidity: Optional[int] = None
    wind_speed_kmh: Optional[float] = None
    # Mood derivado para el gatito
    cat_mood: str = "normal"  # normal | sleepy | playful | cozy | rainy


# Códigos WMO simplificados (Open-Meteo)
# https://open-meteo.com/en/docs
WEATHER_DESCRIPTIONS = {
    0: "Despejado",
    1: "Principalmente despejado",
    2: "Parcialmente nublado",
    3: "Nublado",
    45: "Niebla",
    48: "Niebla con escarcha",
    51: "Llovizna ligera",
    53: "Llovizna",
    55: "Llovizna intensa",
    61: "Lluvia ligera",
    63: "Lluvia",
    65: "Lluvia intensa",
    71: "Nieve ligera",
    73: "Nieve",
    75: "Nieve intensa",
    80: "Chubascos ligeros",
    81: "Chubascos",
    82: "Chubascos intensos",
    95: "Tormenta",
    96: "Tormenta con granizo",
    99: "Tormenta fuerte con granizo",
}


def _code_to_description(code: int) -> str:
    return WEATHER_DESCRIPTIONS.get(code, "Desconocido")


def _derive_cat_mood(code: int, temp_c: float, is_day: bool) -> str:
    """
    Decide el mood del gatito según el clima.
    Esto se usará más adelante en weather_behaviors.py
    """
    # Lluvia / tormenta → más dormilón o busca refugio
    if code in {51, 53, 55, 61, 63, 65, 80, 81, 82, 95, 96, 99}:
        return "rainy"

    # Nieve o muy frío
    if code in {71, 73, 75} or temp_c < 5:
        return "cozy"

    # Despejado y temperatura agradable + de día → juguetón
    if code in {0, 1} and 15 <= temp_c <= 28 and is_day:
        return "playful"

    # Noche o nublado frío → más tranquilo / sleepy
    if not is_day or code in {2, 3, 45, 48} or temp_c < 12:
        return "sleepy"

    return "normal"


class WeatherService:
    """
    Obtiene el clima actual de la ubicación configurada.
    Cachea el resultado según el intervalo definido en settings.
    """

    def __init__(self) -> None:
        self._last_fetch: float = 0.0
        self._cached: Optional[WeatherInfo] = None
        self._settings = get_settings()

    def get_current(self, force: bool = False) -> Optional[WeatherInfo]:
        """
        Devuelve el clima actual (usa cache si no ha pasado el intervalo).
        """
        if not self._settings.get("weather.enabled", True):
            return None

        interval_sec = self._settings.get("weather.update_interval_minutes", 30) * 60
        now = time.time()

        if not force and self._cached and (now - self._last_fetch) < interval_sec:
            return self._cached

        try:
            info = self._fetch_from_api()
            self._cached = info
            self._last_fetch = now
            return info
        except Exception as e:
            print(f"[WeatherService] Error obteniendo clima: {e}")
            return self._cached  # devolver el último bueno si existe

    def _fetch_from_api(self) -> WeatherInfo:
        lat = self._settings.get("weather.latitude", -33.4489)
        lon = self._settings.get("weather.longitude", -70.6693)
        name = self._settings.get("weather.location_name", "Santiago")

        url = (
            "https://api.open-meteo.com/v1/forecast"
            f"?latitude={lat}&longitude={lon}"
            "&current=temperature_2m,relative_humidity_2m,weather_code,is_day,wind_speed_10m"
            "&timezone=auto"
        )

        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        data = resp.json()

        current = data["current"]
        code = int(current["weather_code"])
        temp = float(current["temperature_2m"])
        is_day = bool(current["is_day"])

        mood = _derive_cat_mood(code, temp, is_day)

        return WeatherInfo(
            location_name=name,
            temperature_c=temp,
            weather_code=code,
            description=_code_to_description(code),
            is_day=is_day,
            humidity=int(current.get("relative_humidity_2m", 0)),
            wind_speed_kmh=float(current.get("wind_speed_10m", 0)),
            cat_mood=mood,
        )

    def get_mood(self) -> str:
        """Atajo rápido para obtener solo el mood del gato."""
        info = self.get_current()
        return info.cat_mood if info else "normal"


# Instancia global sencilla
_weather_service: Optional[WeatherService] = None


def get_weather_service() -> WeatherService:
    global _weather_service
    if _weather_service is None:
        _weather_service = WeatherService()
    return _weather_service
