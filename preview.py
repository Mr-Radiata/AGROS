"""Local-only preview with persistent SQLite and the same field analysis pipeline."""

import os
import time
import threading
import logging
from pathlib import Path

if __name__ == "__main__":
    data = Path(__file__).resolve().parent / "instance" / "preview"
    data.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("AGROSALT_DATA", str(data))
    os.environ.setdefault("DATABASE_URL", "sqlite:///" + (data / "agros.db").as_posix())
    from app import app
    from database import engine
    from field_worker import jobs, discover, process
    from sqlalchemy import select
    from waitress import serve
    from demo_account import enabled, seed, EMAIL, password

    if enabled():
        seed()
        print(f"AGROS PROFILE v3 | Demo email: {EMAIL}", flush=True)
        if not os.getenv("AGROS_DEMO_PASSWORD"):
            print(f"Demo password: {password()}", flush=True)

    def worker():
        while True:
            try:
                discover.run()
                with engine.connect() as c:
                    keys = c.scalars(
                        select(jobs.c.id)
                        .where(
                            jobs.c.status.in_(["pending", "processing", "retry"]),
                            jobs.c.due <= int(time.time()),
                        )
                        .limit(5)
                    ).all()
                for key in keys:
                    process.run(key)
            except Exception:
                logging.exception("Mahalliy worker")
            time.sleep(30)

    threading.Thread(target=worker, daemon=True).start()
    serve(app, host="127.0.0.1", port=int(os.getenv("PORT", "8877")))
