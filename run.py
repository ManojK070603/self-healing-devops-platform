
from pathlib import Path

from app import create_app

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "instance" / "monitoring.db"

app = create_app({
    "MONITORING_DB_PATH": str(DATABASE_PATH),
})

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=True)
