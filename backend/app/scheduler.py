from __future__ import annotations
import logging
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from .db import SessionLocal
from .services.news_collector import NewsCollector
from .services.event_extractor import EventExtractor
from .services.scorer import Scorer
from .services.impact_analyzer import ImpactAnalyzer
from .services.digest_generator import DigestGenerator
from .services.push import push_all
from .models import Event

log = logging.getLogger(__name__)

ALERT_THRESHOLD = 7.0  # personal_score to fire real-time alert


def collect_and_process():
    with SessionLocal() as db:
        try:
            n = NewsCollector().collect()
            added = NewsCollector().persist(n, db)
            log.info("collected=%d added=%d", len(n), added)
            created = EventExtractor().process_pending(db)
            log.info("events_created=%d", created)
            scored = Scorer().score_pending(db)
            log.info("events_scored=%d", scored)
            _maybe_alert(db)
        except Exception as e:
            log.exception("collect_and_process failed: %s", e)


def _maybe_alert(db):
    pending_alerts = (db.query(Event)
                      .filter(Event.personal_score >= ALERT_THRESHOLD,
                              Event.impact_analysis.is_(None))
                      .all())
    impact = ImpactAnalyzer()
    for e in pending_alerts:
        text = impact.analyze_and_persist(db, e)
        if not text:
            continue
        title = f"⚠️ {e.title}"
        body = f"{e.summary}\n\n---\n{text}"
        push_all(db, kind="alert", title=title, body=body, target_ref=f"event:{e.id}")


def daily_digest():
    with SessionLocal() as db:
        try:
            d = DigestGenerator().generate_for(db, datetime.utcnow())
            push_all(db, kind="digest", title=f"📊 投研日报 {d.date}",
                     body=d.content_md, target_ref=f"digest:{d.date}",
                     channels=["serverchan", "email", "apple_notes"])
        except Exception as e:
            log.exception("daily_digest failed: %s", e)


def start() -> BackgroundScheduler:
    sched = BackgroundScheduler(timezone="Asia/Shanghai")
    sched.add_job(collect_and_process, "interval", minutes=30, id="collect")
    sched.add_job(daily_digest, "cron", hour=8, minute=0, id="digest")
    sched.start()
    return sched
