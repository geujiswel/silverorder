import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("SILVERORDER_ENV", "development")

from app import app, init_db  # noqa: E402


def test_bootstrap_smoke():
    init_db()
    client = app.test_client()
    res = client.get("/api/bootstrap", headers={"Host": "localhost"})
    assert res.status_code == 200
    data = res.get_json()
    assert data["ok"] is True
    assert data["csrfToken"]
    assert data["profile"]["level"] >= 1


def test_csrf_required():
    init_db()
    client = app.test_client()
    res = client.post("/api/session/start", data=json.dumps({"stageId": 1, "mode": "쉬움"}), content_type="application/json", headers={"Host": "localhost"})
    assert res.status_code == 403
