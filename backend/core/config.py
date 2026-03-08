from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
CONFIG_DIR = BASE_DIR / "config"
ENV_FILE = CONFIG_DIR / ".env"

if ENV_FILE.exists():
    load_dotenv(ENV_FILE)


def _resolve_path(value: str, base_dir: Path = BASE_DIR) -> Path:
    path = Path(value)
    if not path.is_absolute():
        return (base_dir / path).resolve()
    return path


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "EcoCollect")
    app_host: str = os.getenv("APP_HOST", "0.0.0.0")
    app_port: int = int(os.getenv("APP_PORT", "5000"))
    app_debug: bool = os.getenv("APP_DEBUG", "false").lower() == "true"
    log_level: str = os.getenv("LOG_LEVEL", "INFO")

    data_file: Path = _resolve_path(os.getenv("DATA_FILE", str(CONFIG_DIR / "dataset.json")))
    osrm_base_url: str = os.getenv("OSRM_BASE_URL", "https://router.project-osrm.org")
    osrm_profile: str = os.getenv("OSRM_PROFILE", "driving")
    osrm_timeout_seconds: int = int(os.getenv("OSRM_TIMEOUT_SECONDS", "10"))
    osrm_cache_file: Path = _resolve_path(
        os.getenv("OSRM_CACHE_FILE", str(BASE_DIR / "backend" / "data" / "osrm_cache.json"))
    )
    osrm_snap_to_road: bool = os.getenv("OSRM_SNAP_TO_ROAD", "true").lower() == "true"

    truck_speed_mps: float = float(os.getenv("TRUCK_SPEED_MPS", "8.5"))
    co2_per_km_kg: float = float(os.getenv("CO2_PER_KM_KG", "0.85"))


settings = Settings()
