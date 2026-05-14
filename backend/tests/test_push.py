from unittest.mock import MagicMock, patch
import httpx
from app.services.push import ServerChan, push_all
from app.models import Push


def test_serverchan_send_success(monkeypatch):
    monkeypatch.setenv("SERVERCHAN_SENDKEY", "")  # ignored, we pass explicitly
    http = MagicMock()
    fake = MagicMock(spec=httpx.Response)
    fake.status_code = 200
    fake.json.return_value = {"code": 0, "message": "ok"}
    http.post.return_value = fake
    s = ServerChan(sendkey="SCT123", http=http)
    ok, err = s.send("t", "b")
    assert ok and err is None


def test_serverchan_missing_key():
    s = ServerChan(sendkey="")
    ok, err = s.send("t", "b")
    assert not ok and "SENDKEY" in (err or "")


def test_push_all_records_each_channel(db_session, monkeypatch):
    monkeypatch.setenv("SERVERCHAN_SENDKEY", "")
    monkeypatch.setenv("SMTP_HOST", "")
    push_all(db_session, kind="digest", title="t", body="b", target_ref="digest:2026-05-14")
    rows = db_session.query(Push).all()
    assert len(rows) == 2
    assert {r.channel for r in rows} == {"serverchan", "email"}
    assert all(not r.success for r in rows)  # both unconfigured -> fail recorded
