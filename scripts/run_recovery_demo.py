import subprocess
from pprint import pprint

from app.monitoring.incident_manager import IncidentManager
from app.monitoring.history_store import MonitoringHistoryStore
from app.monitoring.monitor_service import MonitoredService
from app.recovery.docker_recovery_action import DockerRecoveryAction
from app.recovery.recovery_coordinator import RecoveryCoordinator
from app.recovery.recovery_policy import RecoveryPolicy


CONTAINER_NAME = "self-healing-test-container"
SERVICE_NAME = "nginx-test"
HEALTH_URL = "http://127.0.0.1:8088/"


def main():
    print("\n=== SELF-HEALING RECOVERY DEMONSTRATION ===\n")

    # Verify that Nginx is healthy before testing.
    import urllib.request

    with urllib.request.urlopen(HEALTH_URL, timeout=3) as response:
        if not 200 <= response.status < 400:
            raise RuntimeError("Nginx is not healthy before the test")

    print("[OK] Nginx is healthy before failure injection.")

    # Enable recovery for this one approved container only.
    policy = RecoveryPolicy(
        enabled=True,
        max_attempts=1,
        cooldown_seconds=0,
    )

    recovery_action = DockerRecoveryAction(
        allowed_containers={
            SERVICE_NAME: CONTAINER_NAME,
        }
    )

    coordinator = RecoveryCoordinator(policy, recovery_action)
    incidents = IncidentManager()
    history = MonitoringHistoryStore()

    service = MonitoredService(
        name=SERVICE_NAME,
        url=HEALTH_URL,
        incident_manager=incidents,
        failure_threshold=3,
        timeout=2,
        recovery_coordinator=coordinator,
        history_store=history,
        recovery_verification_attempts=5,
        recovery_verification_interval=1,
    )

    # Intentionally stop the approved test container.
    print("\n[FAILURE INJECTION] Stopping the Nginx test container...")
    subprocess.run(
        ["docker", "stop", CONTAINER_NAME],
        check=True,
        capture_output=True,
        text=True,
    )

    # Run three consecutive health checks.
    for attempt in range(1, 4):
        print(f"\n[MONITOR] Health check {attempt}/3")
        result = service.check_once()

        print(f"Healthy: {result['health']['healthy']}")
        print(
            "Consecutive failures:",
            result["health"]["consecutive_failures"],
        )

        if result["incident_created"]:
            print("\n[INCIDENT CREATED]")
            pprint(incidents.list_incidents()[-1])

        if result["recovery"]:
            print("\n[RECOVERY RESULT]")
            pprint(result["recovery"])

        if result["recovery_verification"]:
            print("\n[RECOVERY VERIFICATION]")
            pprint(result["recovery_verification"])

    print("\n=== FINAL INCIDENT STATUS ===")
    pprint(incidents.list_incidents())

    print("\n=== MONITORING HISTORY ===")
    print(f"Recorded health results: {len(history.get_history(SERVICE_NAME))}")

    print("\n=== FINAL CONTAINER STATUS ===")
    subprocess.run(["docker", "ps", "--filter", f"name={CONTAINER_NAME}"])

    print("\n=== DEMONSTRATION FINISHED ===")


if __name__ == "__main__":
    main()
