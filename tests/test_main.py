from unittest.mock import Mock

import main as app


def make_response(payload):
    response = Mock()
    response.json.return_value = payload
    return response


def test_fetch_flights_maps_fields_and_skips_missing_position(monkeypatch):
    valid_state = [
        "abc123", "FDX123", "United States",
        1700000000, 1700000000, 31.5, 30.2,
        10000.0, False, 230.0, 90.0, 0.0,
        None, 10000.0, None, False, 0
    ]

    invalid_state = [
        "def456", "NOCOORD", "France",
        1700000000, 1700000000, None, 48.0,
        10000.0, False, 230.0, 90.0, 0.0,
        None, 10000.0, None, False, 0
    ]

    monkeypatch.setattr(
        app.requests,
        "get",
        lambda *args, **kwargs: make_response({
            "time": 1700000000,
            "states": [valid_state, invalid_state],
        }),
    )

    flights = app.fetch_flights({"lamin": 20, "lamax": 35})

    assert len(flights) == 1
    assert flights[0]["icao24"] == "abc123"
    assert flights[0]["callsign"] == "FDX123"
    assert flights[0]["latitude"] == 30.2
    assert flights[0]["longitude"] == 31.5
    assert flights[0]["fetched_at"] == 1700000000


def test_fetch_flights_handles_empty_states(monkeypatch):
    monkeypatch.setattr(
        app.requests,
        "get",
        lambda *args, **kwargs: make_response({"states": None}),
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
