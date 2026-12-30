import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_db
from app.main import app
from tests.test_api import FakeCollection

SID = "2024-test-race-qualifying"
URL = f"/api/sessions/{SID}"


def telemetry(code, times, speeds):
    return {"_id": f"{SID}:{code}:1", "session_id": SID, "driver": code, "lap_number": 1,
            "lap_time_s": times[-1],
            "channels": {"time_s": times, "speed": speeds, "throttle": [100, 50, 100],
                         "brake": [0, 1, 0], "gear": [8, 4, 7]}}


FAKE_DB = {
    "sessions": FakeCollection([{
        "_id": SID, "distance_m": [0, 50, 100],
        "drivers": [{"code": "LEC", "has_telemetry": True}, {"code": "HAM", "has_telemetry": True}],
    }]),
    "telemetry": FakeCollection([
        telemetry("LEC", [0.0, 1.0, 2.0], [300, 200, 280]),
        telemetry("HAM", [0.0, 1.1, 2.3], [300, 190, 270]),
    ]),
    "laps": FakeCollection([{"_id": f"{SID}:LEC:1", "s1_s": 0.5, "s2_s": 0.5, "s3_s": 1.0}]),
}


@pytest.fixture
def client():
    app.dependency_overrides[get_db] = lambda: FAKE_DB
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_compare_returns_delta_and_sectors(client):
    body = client.get(f"{URL}/compare", params={"d1": "lec", "d2": "ham"}).json()
    assert body["time_delta_s"] == [0.0, 0.1, 0.3]
    assert body["official_gap_s"] == 0.3
    assert body["speed_diff_kmh"] == [0.0, -10.0, -10.0]
    assert body["sector_ends_m"] == [25.0, 50.0]


def test_single_driver_telemetry(client):
    body = client.get(f"{URL}/telemetry", params={"driver": "HAM"}).json()
    assert body["driver"]["code"] == "HAM"
    assert body["driver"]["channels"]["gear"] == [8, 4, 7]


def test_errors(client):
    assert client.get(f"{URL}/compare", params={"d1": "LEC", "d2": "lec"}).status_code == 400
    assert client.get(f"{URL}/compare", params={"d1": "LEC", "d2": "XXX"}).status_code == 404