from unittest.mock import Mock

import main as app


def make_response(payload):
    response = Mock()
    response.json.return_value = payload
    return response


def test_fetch_flights_maps_fields_and_skips_missing_position(monkeypatch):
    aircraft = [
        {
            "hex": "abc123",
            "flight": " FDX123 ",
            "lat": 30.2,
            "lon": 31.5,
            "alt_baro": 10000,
            "gs": 230,
            "track": 90,
        },
        {
            "hex": "def456",
            "flight": "NOCOORD",
            "lat": None,
            "lon": 48.0,
        },
    ]

    monkeypatch.setattr(
        app.requests,
        "get",
        lambda *args, **kwargs: make_response({"ac": aircraft}),
    )
    monkeypatch.setattr(app.time, "time", lambda: 1700000000)

    flights = app.fetch_flights()

    assert len(flights) == 1
    assert flights[0]["icao24"] == "abc123"
    assert flights[0]["callsign"] == "FDX123"
    assert flights[0]["latitude"] == 30.2
    assert flights[0]["longitude"] == 31.5
    assert flights[0]["altitude"] == 3048
    assert abs(flights[0]["velocity"] - 118.32212) < 0.001
    assert flights[0]["heading"] == 90
    assert flights[0]["fetched_at"] == 1700000000


def test_fetch_flights_handles_empty_response(monkeypatch):
    monkeypatch.setattr(
        app.requests,
        "get",
        lambda *args, **kwargs: make_response({"ac": None}),
    )

    assert app.fetch_flights() == []


def test_fetch_weather_maps_response(monkeypatch):
    payload = {
        "current": {
            "temperature_250hPa": -42.5,
            "wind_speed_250hPa": 85.0,
            "wind_direction_250hPa": 270.0,
            "weather_code": 3,
        }
    }

    monkeypatch.setattr(
        app.requests,
        "get",
        lambda *args, **kwargs: make_response(payload),
    )

    weather = app.fetch_weather(30.0, 31.0)

    assert weather == {
        "temperature": -42.5,
        "windspeed": 85.0,
        "winddirection": 270.0,
        "weathercode": 3,
    }


def test_get_weather_cached_reuses_existing_grid(monkeypatch):
    calls = []

    def fake_fetch_weather(lat, lon):
        calls.append((lat, lon))
        return {"temperature": -40.0}

    monkeypatch.setattr(app, "fetch_weather", fake_fetch_weather)
    monkeypatch.setattr(app.time, "sleep", lambda _: None)

    cache = {}

    first = app.get_weather_cached(30.12, 31.88, cache)
    second = app.get_weather_cached(30.21, 31.91, cache)

    assert first == second
    assert calls == [(30.0, 32.0)]
