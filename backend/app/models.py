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