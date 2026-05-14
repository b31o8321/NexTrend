"""End-to-end smoke: collect → extract → score → analyze → digest → push (dry).
Run manually after configuring at least one LLM API key + one push key.

Usage: cd backend && uv run python scripts/smoke_e2e.py
"""
import os
from datetime import datetime
from app.db import init_db, SessionLocal
from app.models import Holding
from app.services.news_collector import NewsCollector
from app.services.event_extractor import EventExtractor
from app.services.scorer import Scorer
from app.services.digest_generator import DigestGenerator
from app.services.push import push_all


def main():
    init_db()
    with SessionLocal() as db:
        if db.query(Holding).count() == 0:
            db.add(Holding(code="518880", name="华安黄金ETF", shares=100.0,
                           asset_type="gold", sector_breakdown={"黄金": 1.0}, top_holdings=[]))
            db.commit()

        print("[1/5] collecting news…")
        raw = NewsCollector().collect()
        added = NewsCollector().persist(raw, db)
        print(f"      collected={len(raw)} new={added}")

        print("[2/5] extracting events…")
        n = EventExtractor().process_pending(db, limit=20)
        print(f"      events created={n}")

        print("[3/5] scoring events…")
        n = Scorer().score_pending(db)
        print(f"      events scored={n}")

        print("[4/5] generating digest…")
        d = DigestGenerator().generate_for(db, datetime.utcnow())
        print(f"      digest date={d.date}, {len(d.content_md)} chars")

        if os.getenv("PUSH", "0") == "1":
            print("[5/5] pushing digest…")
            out = push_all(db, kind="digest", title=f"📊 NexTrend 测试 {d.date}",
                           body=d.content_md, target_ref=f"digest:{d.date}")
            print(f"      results={out}")
        else:
            print("[5/5] skip push (set PUSH=1 to enable)")


if __name__ == "__main__":
    main()
