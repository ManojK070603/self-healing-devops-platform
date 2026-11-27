import pytest

from app.monitoring.sqlite_history_store import SQLiteHistoryStore


def test_record_and_retrieve_history(tmp_path):
    store = SQLiteHistoryStore(tmp_path / "monitoring.db")

    result = {
        "service": "demo-api",
        "healthy": True,
        "status_code": 200,
        "response_time_ms": 25.5,
    }

    recorded = store.record(result)

    assert recorded["service"] == "demo-api"
    assert recorded["healthy"] is True
    assert recorded["status_code"] == 200
    assert recorded["response_time_ms"] == 25.5
    assert "timestamp" in recorded

    assert len(store.get_history("demo-api")) == 1


def test_history_survives_store_recreation(tmp_path):
    db_path = tmp_path / "monitoring.db"

    first_store = SQLiteHistoryStore(db_path)
    first_store.record({
        "service": "demo-api",
        "healthy": True,
    })

    second_store = SQLiteHistoryStore(db_path)

    history = second_store.get_history("demo-api")

    assert len(history) == 1
    assert history[0]["healthy"] is True


def test_history_is_isolated_by_service(tmp_path):
    store = SQLiteHistoryStore(tmp_path / "monitoring.db")

    store.record({"service": "api-one", "healthy": True})
    store.record({"service": "api-two", "healthy": False})

    assert len(store.get_history("api-one")) == 1
    assert len(store.get_history("api-two")) == 1
    assert store.get_history("unknown") == []


def test_history_respects_max_records(tmp_path):
    store = SQLiteHistoryStore(
        tmp_path / "monitoring.db",
        max_records=2,
    )

    store.record({"service": "demo-api", "healthy": True})
    store.record({"service": "demo-api", "healthy": False})
    store.record({"service": "demo-api", "healthy": True})

    history = store.get_history("demo-api")

    assert len(history) == 2
    assert history[-1]["healthy"] is True


def test_get_latest_returns_latest_record(tmp_path):
    store = SQLiteHistoryStore(tmp_path / "monitoring.db")

    store.record({"service": "demo-api", "healthy": True})
    store.record({"service": "demo-api", "healthy": False})

    latest = store.get_latest("demo-api")

    assert latest["healthy"] is False


def test_get_latest_returns_none_for_unknown_service(tmp_path):
    store = SQLiteHistoryStore(tmp_path / "monitoring.db")

    assert store.get_latest("unknown") is None


def test_get_service_names(tmp_path):
    store = SQLiteHistoryStore(tmp_path / "monitoring.db")

    store.record({"service": "api-one", "healthy": True})
    store.record({"service": "api-two", "healthy": False})
    store.record({"service": "api-one", "healthy": False})

    assert store.get_service_names() == ["api-one", "api-two"]


def test_record_does_not_expose_internal_state(tmp_path):
    store = SQLiteHistoryStore(tmp_path / "monitoring.db")

    recorded = store.record({
        "service": "demo-api",
        "healthy": True,
    })

    recorded["healthy"] = False

    assert store.get_history("demo-api")[0]["healthy"] is True


def test_record_rejects_invalid_input(tmp_path):
    store = SQLiteHistoryStore(tmp_path / "monitoring.db")

    with pytest.raises(TypeError):
        store.record("invalid")

    with pytest.raises(ValueError):
        store.record({"healthy": True})
