from app.monitoring.sqlite_incident_manager import SQLiteIncidentManager


def test_create_incident(tmp_path):
    manager = SQLiteIncidentManager(tmp_path / "monitoring.db")

    incident = manager.create_incident(
        "demo-service",
        "Health checks failed",
    )

    assert incident["id"] == 1
    assert incident["service"] == "demo-service"
    assert incident["reason"] == "Health checks failed"
    assert incident["status"] == "open"
    assert incident["created_at"]


def test_incident_ids_continue_after_reopening(tmp_path):
    db_path = tmp_path / "monitoring.db"

    first_manager = SQLiteIncidentManager(db_path)
    first = first_manager.create_incident("service-a", "Failure A")

    second_manager = SQLiteIncidentManager(db_path)
    second = second_manager.create_incident("service-b", "Failure B")

    assert first["id"] == 1
    assert second["id"] == 2


def test_list_incidents_returns_created_incidents(tmp_path):
    manager = SQLiteIncidentManager(tmp_path / "monitoring.db")

    manager.create_incident("service-a", "Failure A")
    manager.create_incident("service-b", "Failure B")

    incidents = manager.list_incidents()

    assert len(incidents) == 2
    assert incidents[0]["service"] == "service-a"
    assert incidents[1]["service"] == "service-b"


def test_resolve_incident(tmp_path):
    manager = SQLiteIncidentManager(tmp_path / "monitoring.db")

    incident = manager.create_incident(
        "demo-service",
        "Health checks failed",
    )

    resolved = manager.resolve_incident(incident["id"])

    assert resolved["status"] == "resolved"
    assert resolved["resolved_at"] is not None


def test_resolution_survives_manager_recreation(tmp_path):
    db_path = tmp_path / "monitoring.db"

    first_manager = SQLiteIncidentManager(db_path)
    incident = first_manager.create_incident(
        "demo-service",
        "Health checks failed",
    )
    first_manager.resolve_incident(incident["id"])

    second_manager = SQLiteIncidentManager(db_path)
    incidents = second_manager.list_incidents()

    assert incidents[0]["status"] == "resolved"
    assert incidents[0]["resolved_at"] is not None


def test_resolving_unknown_incident_returns_none(tmp_path):
    manager = SQLiteIncidentManager(tmp_path / "monitoring.db")

    assert manager.resolve_incident(999) is None


def test_list_incidents_does_not_expose_internal_state(tmp_path):
    manager = SQLiteIncidentManager(tmp_path / "monitoring.db")

    manager.create_incident("service-a", "Failure A")

    incidents = manager.list_incidents()
    incidents.clear()

    assert len(manager.list_incidents()) == 1
