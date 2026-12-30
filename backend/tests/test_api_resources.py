"""日種別の既定値・1日の境界時刻・祝日の扱いAPIのテスト（データ構造編6.2、仕様書6.3・10章）。

リソーススロット・配分状況のAPIは2026-12の読書目標スロット撤廃（EXAMは2026-12-17に撤廃済み）で
廃止された。
"""


def test_day_type_defaults_get_and_put(client):
    defaults = client.get("/api/v1/resources/day-type-defaults")
    assert defaults.status_code == 200
    assert defaults.json()["5"] == "BUFFER"

    updated = client.put("/api/v1/resources/day-type-defaults", json={"5": "PLAN"})
    assert updated.status_code == 200
    assert updated.json()["5"] == "PLAN"


def test_day_type_defaults_rejects_off(client):
    response = client.put("/api/v1/resources/day-type-defaults", json={"0": "OFF"})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_day_type_defaults_rejects_out_of_range_weekday(client):
    response = client.put("/api/v1/resources/day-type-defaults", json={"9": "PLAN"})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_day_type_defaults_inserts_missing_weekday_row(client, seeded_session):
    from app.models.setting import DayTypeDefault

    seeded_session.query(DayTypeDefault).filter(DayTypeDefault.weekday == 3).delete()
    seeded_session.flush()

    response = client.put("/api/v1/resources/day-type-defaults", json={"3": "BUFFER"})
    assert response.status_code == 200
    assert response.json()["3"] == "BUFFER"


def test_day_boundary_hour_get_and_put(client):
    initial = client.get("/api/v1/resources/day-boundary-hour")
    assert initial.status_code == 200
    assert initial.json() == {"day_boundary_hour": 0}

    updated = client.put("/api/v1/resources/day-boundary-hour", json={"day_boundary_hour": 4})
    assert updated.status_code == 200
    assert updated.json() == {"day_boundary_hour": 4}

    confirmed = client.get("/api/v1/resources/day-boundary-hour")
    assert confirmed.json() == {"day_boundary_hour": 4}


def test_day_boundary_hour_rejects_out_of_range(client):
    response = client.put("/api/v1/resources/day-boundary-hour", json={"day_boundary_hour": 12})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_holiday_treat_as_buffer_get_and_put(client):
    initial = client.get("/api/v1/resources/holiday-treat-as-buffer")
    assert initial.status_code == 200
    assert initial.json() == {"treat_as_buffer": True}

    updated = client.put(
        "/api/v1/resources/holiday-treat-as-buffer", json={"treat_as_buffer": False}
    )
    assert updated.status_code == 200
    assert updated.json() == {"treat_as_buffer": False}

    confirmed = client.get("/api/v1/resources/holiday-treat-as-buffer")
    assert confirmed.json() == {"treat_as_buffer": False}
