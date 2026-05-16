from __future__ import annotations
import os, smtplib, logging
from email.mime.text import MIMEText
from email.header import Header
import httpx
from sqlalchemy.orm import Session
from ..models import Push
from .notes_publisher import publish_to_notes

log = logging.getLogger(__name__)


class ServerChan:
    def __init__(self, sendkey: str | None = None, http: httpx.Client | None = None):
        self.sendkey = sendkey or os.getenv("SERVERCHAN_SENDKEY", "")
        self.http = http or httpx.Client(timeout=10.0)

    def send(self, title: str, body: str) -> tuple[bool, str | None]:
        if not self.sendkey:
            return False, "no SENDKEY"
        try:
            r = self.http.post(
                f"https://sctapi.ftqq.com/{self.sendkey}.send",
                data={"title": title[:64], "desp": body[:32000]},
            )
            ok = r.status_code == 200 and r.json().get("code") == 0
            return ok, None if ok else r.text
        except Exception as e:
            return False, str(e)


class EmailSender:
    def __init__(self):
        self.host = os.getenv("SMTP_HOST", "")
        self.port = int(os.getenv("SMTP_PORT", "465"))
        self.user = os.getenv("SMTP_USER", "")
        self.password = os.getenv("SMTP_PASSWORD", "")
        self.to = os.getenv("SMTP_TO", "")

    def send(self, title: str, body: str) -> tuple[bool, str | None]:
        if not (self.host and self.user and self.to):
            return False, "SMTP not configured"
        try:
            msg = MIMEText(body, "plain", "utf-8")
            msg["Subject"] = Header(title, "utf-8")
            msg["From"] = self.user
            msg["To"] = self.to
            with smtplib.SMTP_SSL(self.host, self.port, timeout=10) as s:
                s.login(self.user, self.password)
                s.sendmail(self.user, [self.to], msg.as_string())
            return True, None
        except Exception as e:
            return False, str(e)


class NotesSender:
    """Apple Notes 推送（macOS 本机）。仅日报推送，不建议用于实时告警。"""
    def __init__(self, folder: str | None = None):
        self.folder = folder or os.getenv("NOTES_FOLDER", "NexTrend")

    def send(self, title: str, body: str) -> tuple[bool, str | None]:
        return publish_to_notes(title=title, body_md=body, folder=self.folder)


def push_all(db: Session, kind: str, title: str, body: str, target_ref: str | None = None,
             channels: list[str] | None = None) -> dict:
    channels = channels or ["serverchan", "email"]
    senders = {"serverchan": ServerChan, "email": EmailSender, "apple_notes": NotesSender}
    results = {}
    for ch in channels:
        sender_cls = senders.get(ch)
        if sender_cls is None:
            log.warning("unknown push channel: %s", ch)
            results[ch] = False
            continue
        ok, err = sender_cls().send(title, body)
        db.add(Push(kind=kind, channel=ch, target_ref=target_ref,
                    title=title, body=body, success=ok, error=err))
        results[ch] = ok
    db.commit()
    return results
