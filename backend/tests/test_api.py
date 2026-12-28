import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_db
from app.main import app

SID = "2024-test-race-qualifying"


def matches(doc, query):
    for key, value in query.items():
        if isinstance(value, dict):
            if doc.get(key) not in value["$in"]:
                return False
        elif doc.get(key) != value:
            return False
    return True


class FakeCursor:
    def __init__(self, docs):
        self.docs = docs

    def sort(self, keys):
        for key, direction in reversed(keys):
            self.docs.sort(key=lambda d: d[key], reverse=direction < 0)
        return self

    async def to_list(self, length=None):
        return self.docs


class FakeCollection:
    def __init__(self, docs):
        self.docs = docs

    def find(self, query=None, projection=None):
        return FakeCursor([d for d in self.docs if matches(d, query or {})])

    async def find_one(self, query, projection=None):
        return next((d for d in self.docs if matches(d, query)), None)


def lap(driver, number, time):
    return {"session_id": SID, "driver": driver, "lap_number": number,
            "lap_time_s": time, "is_fastest": False, "has_telemetry": False}


FAKE_DB = {
    "sessions": FakeCollection([{
        "_id": SID, "year": 2024, "race": "Test Race", "session_type": "Qualifying",
        "track_length_m": 5000.0, "drivers": [{"code": "LEC"}, {"code": "HAM"}],
    }]),
    "laps": FakeCollection([lap("LEC", 2, 81.2), lap("HAM", 1, None), lap("LEC", 1, 82.0)]),
}


@pytest.fixture
def client():
    app.dependency_overrides[get_db] = lambda: FAKE_DB
    yield TestClient(app)  # no "with": startup (real database) does not run
    app.dependency_overrides.clear()


def test_list_sessions_and_year_filter(client):
    assert client.get("/api/sessions").json()[0]["id"] == SID
    assert client.get("/api/sessions", params={"year": 1999}).json() == []


def test_drivers_are_sorted(client):
    codes = [d["code"] for d in client.get(f"/api/sessions/{SID}/drivers").json()]
    assert codes == ["HAM", "LEC"]


def test_laps_filter_by_driver_and_sort(client):
    laps = client.get(f"/api/sessions/{SID}/laps", params={"driver": "lec"}).json()
    assert [(x["driver"], x["lap_number"]) for x in laps] == [("LEC", 1), ("LEC", 2)]


def test_unknown_session_returns_404(client):
    assert client.get("/api/sessions/nope/drivers").status_code == 404
    assert client.get("/api/sessions/nope/laps").status_code == 404