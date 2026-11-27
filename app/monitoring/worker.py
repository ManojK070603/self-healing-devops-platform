
import logging
import os
import signal
import threading

from app import create_app

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

logger = logging.getLogger(__name__)

shutdown_event = threading.Event()


def handle_shutdown(signum, frame):
    logger.info("Shutdown signal received")
    shutdown_event.set()


def main():
    signal.signal(signal.SIGINT, handle_shutdown)
    signal.signal(signal.SIGTERM, handle_shutdown)

    db_path = os.environ.get(
        "MONITORING_DB_PATH",
        "instance/monitoring.db",
    )

    target_url = os.environ.get(
        "MONITORING_TARGET_URL",
        "http://127.0.0.1:5000/health",
    )

    app = create_app({
        "MONITORING_DB_PATH": db_path,
        "MONITORING_TARGET_URL": target_url,
    })

    runner = app.extensions["monitor_runner"]

    logger.info("Starting automatic monitoring worker")
    logger.info("Monitoring interval: %s seconds", runner.interval_seconds)
    logger.info("Monitoring database: %s", db_path)
    logger.info("Monitoring target: %s", target_url)

    runner.start()

    try:
        shutdown_event.wait()
    finally:
        logger.info("Stopping monitoring worker")
        runner.stop()
        logger.info("Monitoring worker stopped")


if __name__ == "__main__":
    main()
