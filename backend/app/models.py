from pydantic import BaseModel


class SessionSummary(BaseModel):
    id: str
    year: int
    race: str
    session_type: str
    track_length_m: float


class Driver(BaseModel):
    code: str
    number: int | str | None = None
    full_name: str | None = None
    team: str | None = None
    team_color: str | None = None
    has_telemetry: bool = False


class Lap(BaseModel):
    driver: str
    lap_number: int
    lap_time_s: float | None = None
    s1_s: float | None = None
    s2_s: float | None = None
    s3_s: float | None = None
    compound: str | None = None
    tyre_life: float | None = None
    stint: float | None = None
    is_fastest: bool
    has_telemetry: bool


class Channels(BaseModel):
    time_s: list[float | None]
    speed: list[float | None]
    throttle: list[float | None]
    brake: list[int]
    gear: list[int]
    rpm: list[float | None] | None = None
    drs: list[int] | None = None
    x: list[float | None] | None = None
    y: list[float | None] | None = None


class DriverTelemetry(BaseModel):
    code: str
    team: str | None = None
    team_color: str | None = None
    lap_number: int
    lap_time_s: float | None = None
    s1_s: float | None = None
    s2_s: float | None = None
    s3_s: float | None = None
    channels: Channels


class TelemetryResponse(BaseModel):
    session_id: str
    distance_m: list[float]
    driver: DriverTelemetry


class CompareResponse(BaseModel):
    session_id: str
    distance_m: list[float]
    drivers: list[DriverTelemetry]
    time_delta_s: list[float | None]
    speed_diff_kmh: list[float | None]
    sector_ends_m: list[float]
    official_gap_s: float | None = None
    telemetry_gap_s: float
    d1_max_lead_s: float
    d1_max_lead_at_m: float
    d2_max_lead_s: float
    d2_max_lead_at_m: float