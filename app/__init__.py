import os
from flask import Flask

from app.monitoring.incident_manager import IncidentManager
from app.monitoring.history_store import MonitoringHistoryStore
from app.monitoring.metrics_service import MonitoringMetricsService
from app.monitoring.monitoring_factory import create_monitor_runner
from app.monitoring.sqlite_history_store import SQLiteHistoryStore
from app.monitoring.sqlite_incident_manager import SQLiteIncidentManager

from app.recovery.docker_recovery_action import DockerRecoveryAction
from app.recovery.recovery_coordinator import RecoveryCoordinator
from app.recovery.recovery_policy import RecoveryPolicy


def create_app(config=None):
    app = Flask(__name__)

    app.config.update(
        RECOVERY_ENABLED=False,
        RECOVERY_ALLOWED_CONTAINERS={},
        MONITORING_DB_PATH=os.environ.get("MONITORING_DB_PATH"),
        MONITORING_TARGET_URL=os.environ.get(
            "MONITORING_TARGET_URL",
            "http://127.0.0.1:5000/health",
        ),
    )

    if config:
        app.config.update(config)

    recovery_coordinator = None

    if app.config["RECOVERY_ENABLED"]:
        allowed_containers = app.config["RECOVERY_ALLOWED_CONTAINERS"]

        if not allowed_containers:
            raise ValueError(
                "Recovery requires an explicit container allowlist"
            )

        recovery_policy = RecoveryPolicy(
            enabled=True,
            max_attempts=3,
            cooldown_seconds=60,
        )

        recovery_action = DockerRecoveryAction(
            allowed_containers=allowed_containers
        )

        recovery_coordinator = RecoveryCoordinator(
            recovery_policy,
            recovery_action,
        )

        app.extensions["recovery_policy"] = recovery_policy
        app.extensions["recovery_coordinator"] = recovery_coordinator

    # Use SQLite when a database path is configured.
    # Otherwise, use in-memory storage (useful for isolated tests).
    db_path = app.config["MONITORING_DB_PATH"]

    if db_path:
        history_store = SQLiteHistoryStore(db_path)
        incident_manager = SQLiteIncidentManager(db_path)
    else:
        history_store = MonitoringHistoryStore()
        incident_manager = IncidentManager()

    metrics_service = MonitoringMetricsService(history_store)

    monitor_runner = create_monitor_runner(
        history_store=history_store,
        service_configs=[
            {
                "name": "platform-api",
                "url": app.config["MONITORING_TARGET_URL"],
            }
        ],
        interval_seconds=30,
        recovery_coordinator=recovery_coordinator,
        incident_manager=incident_manager,
    )

    app.extensions["monitoring_history_store"] = history_store
    app.extensions["monitoring_metrics_service"] = metrics_service
    app.extensions["monitor_runner"] = monitor_runner
    app.extensions["incident_manager"] = incident_manager

    from app.routes import main
    app.register_blueprint(main)

    return app
