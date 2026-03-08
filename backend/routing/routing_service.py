from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path
from time import perf_counter
from typing import Any

import requests  # type: ignore

from backend.core.config import settings

logger = logging.getLogger(__name__)


class RoutingError(RuntimeError):
    pass


class RoutingService:
    def __init__(self, base_url: str | None = None, profile: str | None = None, cache_file: Path | None = None) -> None:
        self.base_url = (base_url or settings.osrm_base_url).rstrip("/")
        self.profile = profile or settings.osrm_profile
        self.cache_file = cache_file or settings.osrm_cache_file
        self.cache: dict[str, dict[str, Any]] = {}
        self.calls = 0
        self.cache_hits = 0
        self.api_calls = 0
        self.nearest_calls = 0
        self.nearest_cache_hits = 0
        self.nearest_api_calls = 0
        self._latency_ms_total = 0.0
        self._load_cache()

    def _load_cache(self) -> None:
        if self.cache_file.exists():
            try:
                self.cache = json.loads(self.cache_file.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                logger.warning("Invalid OSRM cache file; rebuilding cache")
                self.cache = {}

    def _save_cache(self) -> None:
        self.cache_file.parent.mkdir(parents=True, exist_ok=True)
        self.cache_file.write_text(json.dumps(self.cache, ensure_ascii=True), encoding="utf-8")

    @staticmethod
    def _key(points: list[dict[str, float]]) -> str:
        payload = "|".join(f"{p['lat']:.6f},{p['lng']:.6f}" for p in points)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    @staticmethod
    def _nearest_key(lat: float, lng: float) -> str:
        payload = f"nearest|{lat:.6f},{lng:.6f}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def route(self, ordered_points: list[dict[str, float]]) -> dict[str, Any]:
        self.calls += 1
        if len(ordered_points) < 2:
            raise RoutingError("Routing requires at least two points")

        cache_key = self._key(ordered_points)
        if cache_key in self.cache:
            self.cache_hits += 1
            return self.cache[cache_key]

        coord_string = ";".join(f"{p['lng']},{p['lat']}" for p in ordered_points)
        url = (
            f"{self.base_url}/route/v1/{self.profile}/{coord_string}"
            "?overview=full&geometries=polyline&steps=true"
        )
        if logger.isEnabledFor(logging.DEBUG):
            logger.debug("OSRM route request: profile=%s points=%s url=%s", self.profile, len(ordered_points), url)

        try:
            t0 = perf_counter()
            response = requests.get(url, timeout=settings.osrm_timeout_seconds)
            response.raise_for_status()
            data = response.json()
            self.api_calls += 1
            self._latency_ms_total += (perf_counter() - t0) * 1000.0
        except requests.RequestException as exc:
            logger.exception("OSRM call failed")
            raise RoutingError("Unable to fetch road route from OSRM") from exc

        if logger.isEnabledFor(logging.DEBUG):
            logger.debug("OSRM route raw response: %s", json.dumps(data)[:5000])

        routes = data.get("routes", [])
        if not routes:
            raise RoutingError("OSRM returned no route")

        best = routes[0]
        encoded = best.get("geometry")
        if not isinstance(encoded, str) or not encoded:
            raise RoutingError("OSRM returned invalid encoded polyline geometry")

        coordinates = self.decode_polyline(encoded, precision=5)
        if len(coordinates) < 2:
            raise RoutingError("Decoded route geometry has insufficient points")

        result = {
            "distance_m": float(best.get("distance", 0.0)),
            "duration_s": float(best.get("duration", 0.0)),
            "geometry": {"type": "LineString", "coordinates": coordinates},
            "geometry_encoded": encoded,
            "legs": best.get("legs", []),
        }
        logger.info(
            "OSRM route resolved: input_points=%s decoded_points=%s distance_m=%.2f duration_s=%.2f",
            len(ordered_points),
            len(coordinates),
            result["distance_m"],
            result["duration_s"],
        )
        self.cache[cache_key] = result
        self._save_cache()
        return result

    @staticmethod
    def decode_polyline(encoded: str, precision: int = 5) -> list[list[float]]:
        scale = 10**precision
        coordinates: list[list[float]] = []
        index = 0
        lat = 0
        lng = 0

        while index < len(encoded):
            result = 0
            shift = 0
            while True:
                if index >= len(encoded):
                    raise RoutingError("Invalid polyline encoding (latitude)")
                byte = ord(encoded[index]) - 63
                index += 1
                result |= (byte & 0x1F) << shift
                shift += 5
                if byte < 0x20:
                    break
            lat_delta = ~(result >> 1) if (result & 1) else (result >> 1)
            lat += lat_delta

            result = 0
            shift = 0
            while True:
                if index >= len(encoded):
                    raise RoutingError("Invalid polyline encoding (longitude)")
                byte = ord(encoded[index]) - 63
                index += 1
                result |= (byte & 0x1F) << shift
                shift += 5
                if byte < 0x20:
                    break
            lng_delta = ~(result >> 1) if (result & 1) else (result >> 1)
            lng += lng_delta

            coordinates.append([lng / scale, lat / scale])

        return coordinates

    def nearest(self, lat: float, lng: float) -> dict[str, float]:
        self.nearest_calls += 1
        cache_key = self._nearest_key(lat, lng)
        if cache_key in self.cache:
            self.nearest_cache_hits += 1
            cached = self.cache[cache_key]
            return {
                "lat": float(cached.get("lat", lat)),
                "lng": float(cached.get("lng", lng)),
                "distance_m": float(cached.get("distance_m", 0.0)),
            }

        url = f"{self.base_url}/nearest/v1/{self.profile}/{lng},{lat}?number=1"
        try:
            t0 = perf_counter()
            response = requests.get(url, timeout=settings.osrm_timeout_seconds)
            response.raise_for_status()
            data = response.json()
            self.nearest_api_calls += 1
            self._latency_ms_total += (perf_counter() - t0) * 1000.0
        except requests.RequestException as exc:
            logger.exception("OSRM nearest call failed")
            raise RoutingError("Unable to snap coordinate to road") from exc

        waypoints = data.get("waypoints", [])
        if not waypoints:
            raise RoutingError("OSRM nearest returned no waypoint")

        snapped = waypoints[0].get("location", [lng, lat])
        result = {
            "lat": float(snapped[1]),
            "lng": float(snapped[0]),
            "distance_m": float(waypoints[0].get("distance", 0.0)),
        }
        self.cache[cache_key] = result
        self._save_cache()
        return result

    def metrics(self) -> dict[str, float]:
        total_api_calls = self.api_calls + self.nearest_api_calls
        avg_latency = self._latency_ms_total / total_api_calls if total_api_calls > 0 else 0.0
        return {
            "calls": float(self.calls),
            "cache_hits": float(self.cache_hits),
            "api_calls": float(self.api_calls),
            "nearest_calls": float(self.nearest_calls),
            "nearest_cache_hits": float(self.nearest_cache_hits),
            "nearest_api_calls": float(self.nearest_api_calls),
            "avg_latency_ms": round(avg_latency, 2),
        }
