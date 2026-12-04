"""Pure ETL transformations: cleaning, normalisation and aggregation.

Rules (documented in docs/ETL.md):
- battery: GBFS `current_fuel_percent` is a 0-1 fraction; values in ]1, 100] are
  treated as already being percentages; anything else becomes null.
- range: `current_range_meters` converted to kilometres, negative values become null.
- coordinates outside the Ile-de-France bounding box drop the row.
- `last_reported` in the future (more than 5 minutes ahead) or <= 0 becomes null.
- duplicates on `bike_id` keep the most recent `last_reported`.
- availability is ESTIMATED as `not is_disabled and not is_reserved`.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Iterable

import pandas as pd

CRITICAL_THRESHOLD = 20.0
LOW_THRESHOLD = 40.0
LAT_RANGE = (48.10, 49.25)
LON_RANGE = (1.40, 3.60)
FUTURE_TOLERANCE = timedelta(minutes=5)

COLUMNS = [
    "bike_id",
    "snapshot_ts",
    "vehicle_type_id",
    "lat",
    "lon",
    "battery_pct",
    "range_km",
    "is_disabled",
    "is_reserved",
    "is_available_est",
    "last_reported",
]


def normalize_battery(value: Any) -> float | None:
    """Return a battery percentage in [0, 100] or None."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if pd.isna(number) or number < 0:
        return None
    if number <= 1:
        return round(number * 100, 1)
    if number <= 100:
        return round(number, 1)
    return None


def meters_to_km(value: Any) -> float | None:
    """Convert a distance in metres to kilometres, rejecting invalid values."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if pd.isna(number) or number < 0:
        return None
    return round(number / 1000, 2)


def parse_epoch(value: Any, reference: datetime) -> datetime | None:
    """Convert a unix timestamp to an aware UTC datetime, rejecting bad dates."""
    try:
        seconds = int(value)
    except (TypeError, ValueError):
        return None
    if seconds <= 0:
        return None
    moment = datetime.fromtimestamp(seconds, tz=timezone.utc)
    if moment > reference + FUTURE_TOLERANCE:
        return None
    return moment


def battery_level(pct: float | None) -> str:
    """Classify a battery percentage: critical (<20), low (<40), ok, unknown."""
    if pct is None or pd.isna(pct):
        return "unknown"
    if pct < CRITICAL_THRESHOLD:
        return "critical"
    if pct < LOW_THRESHOLD:
        return "low"
    return "ok"


def _as_bool(value: Any) -> bool:
    if isinstance(value, str):
        return value.strip().lower() in {"true", "1", "yes"}
    return bool(value) if value is not None else False


def _in_bbox(lat: Any, lon: Any) -> bool:
    try:
        lat_f, lon_f = float(lat), float(lon)
    except (TypeError, ValueError):
        return False
    return LAT_RANGE[0] <= lat_f <= LAT_RANGE[1] and LON_RANGE[0] <= lon_f <= LON_RANGE[1]


def clean_vehicles(raw: Iterable[dict[str, Any]], snapshot_ts: datetime) -> pd.DataFrame:
    """Turn raw GBFS `bikes` records into a clean, typed DataFrame."""
    rows = []
    for item in raw:
        if not isinstance(item, dict) or not item.get("bike_id"):
            continue
        if not _in_bbox(item.get("lat"), item.get("lon")):
            continue
        disabled = _as_bool(item.get("is_disabled"))
        reserved = _as_bool(item.get("is_reserved"))
        rows.append(
            {
                "bike_id": str(item["bike_id"]),
                "snapshot_ts": snapshot_ts,
                "vehicle_type_id": str(item.get("vehicle_type_id") or "unknown"),
                "lat": float(item["lat"]),
                "lon": float(item["lon"]),
                "battery_pct": normalize_battery(item.get("current_fuel_percent")),
                "range_km": meters_to_km(item.get("current_range_meters")),
                "is_disabled": disabled,
                "is_reserved": reserved,
                "is_available_est": not disabled and not reserved,
                "last_reported": parse_epoch(item.get("last_reported"), snapshot_ts),
            }
        )
    frame = pd.DataFrame(rows, columns=COLUMNS)
    if frame.empty:
        return frame
    frame = frame.sort_values("last_reported", na_position="first")
    frame = frame.drop_duplicates(subset="bike_id", keep="last")
    return frame.sort_values("bike_id").reset_index(drop=True)


def parse_weather(payload: dict[str, Any]) -> dict[str, Any]:
    """Extract and type the `current` block of an Open-Meteo response."""
    current = payload.get("current") or {}

    def _num(key: str) -> float | None:
        try:
            value = current.get(key)
            return None if value is None else float(value)
        except (TypeError, ValueError):
            return None

    observed = current.get("time")
    try:
        observed_at = (
            pd.Timestamp(observed).tz_localize("Europe/Paris").tz_convert("UTC").to_pydatetime()
            if observed
            else None
        )
    except (ValueError, TypeError):
        observed_at = None
    return {
        "observed_at": observed_at,
        "temperature_c": _num("temperature_2m"),
        "humidity_pct": _num("relative_humidity_2m"),
        "precipitation_mm": _num("precipitation"),
        "wind_kmh": _num("wind_speed_10m"),
    }


def _mean(series: pd.Series) -> float | None:
    clean = series.dropna()
    return None if clean.empty else round(float(clean.mean()), 2)


def aggregate(frame: pd.DataFrame, snapshot_ts: datetime, weather: dict[str, Any] | None) -> dict[str, Any]:
    """Compute the snapshot KPIs stored in PostgreSQL."""
    weather = weather or {}
    battery = frame["battery_pct"] if not frame.empty else pd.Series(dtype=float)
    return {
        "snapshot_ts": snapshot_ts,
        "total": int(len(frame)),
        "available": int(frame["is_available_est"].sum()) if not frame.empty else 0,
        "disabled": int(frame["is_disabled"].sum()) if not frame.empty else 0,
        "reserved": int(frame["is_reserved"].sum()) if not frame.empty else 0,
        "critical": int((battery < CRITICAL_THRESHOLD).sum()),
        "low": int(((battery >= CRITICAL_THRESHOLD) & (battery < LOW_THRESHOLD)).sum()),
        "avg_battery": _mean(battery),
        "avg_range_km": _mean(frame["range_km"]) if not frame.empty else None,
        "temperature_c": weather.get("temperature_c"),
        "humidity_pct": weather.get("humidity_pct"),
        "precipitation_mm": weather.get("precipitation_mm"),
        "wind_kmh": weather.get("wind_kmh"),
    }
