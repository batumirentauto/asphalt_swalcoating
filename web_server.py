"""
Lightweight async web server & background runner for Railway deployment.
Exposes a live status dashboard, JSON metrics API, start/stop controls,
and on-demand Excel (.xlsx) / JSON (.json) downloads backed by PostgreSQL (or SQLite).
"""

import asyncio
import html
import os
import sys
from collections import deque
from datetime import datetime, timezone
from typing import Any, Deque, Dict, List, Optional

from aiohttp import web
from loguru import logger

from config import IS_RAILWAY, scraper_settings
from db import get_db_backend_name, get_db_stats, get_qualified_companies, init_db, is_postgres
from exporter import build_excel_bytes, build_json_bytes
from locations import generate_search_targets
from main import run_scraper

# Ring buffer for recent logs displayed on the dashboard
LOG_BUFFER: Deque[str] = deque(maxlen=150)


def _setup_web_logger():
    logger.remove()
    logger.add(
        sys.stderr,
        format="<green>{time:HH:mm:ss}</green> | <level>{level: <7}</level> | <cyan>{message}</cyan>",
        level="INFO",
    )
    logger.add(
        "data/scraper.log",
        rotation="10 MB",
        retention="7 days",
        level="DEBUG",
    )

    def _buffer_sink(message):
        LOG_BUFFER.append(str(message).rstrip("\n"))

    logger.add(
        _buffer_sink,
        format="{time:HH:mm:ss} | {level: <7} | {message}",
        level="INFO",
    )


def _parse_optional_int(env_name: str, default: Optional[int] = None) -> Optional[int]:
    raw = os.getenv(env_name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        logger.warning(f"Invalid integer for {env_name}='{raw}', using default={default}")
        return default


def _parse_states() -> Optional[List[str]]:
    raw = os.getenv("SCRAPER_STATES", "").strip()
    if not raw:
        return None
    states = [s.strip().upper() for s in raw.split(",") if s.strip()]
    return states or None


def _env_bool(env_name: str, default: bool) -> bool:
    raw = os.getenv(env_name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


class ScraperRunner:
    """Manages a single background run_scraper() asyncio task."""

    def __init__(self):
        self.task: Optional[asyncio.Task] = None
        self.status: str = "idle"
        self.started_at: Optional[str] = None
        self.finished_at: Optional[str] = None
        self.last_error: Optional[str] = None

        self.states = _parse_states()
        self.cities_per_state = _parse_optional_int("SCRAPER_CITIES_PER_STATE", None)
        self.limit_queries = _parse_optional_int("SCRAPER_LIMIT_QUERIES", None)
        self.concurrency = _parse_optional_int("SCRAPER_CONCURRENCY", 2) or 2

        targets = generate_search_targets(
            states=self.states,
            max_cities_per_state=self.cities_per_state,
        )
        if self.limit_queries:
            targets = targets[: self.limit_queries]
        self.total_targets = len(targets)

    def is_running(self) -> bool:
        return self.task is not None and not self.task.done()

    def start(self) -> bool:
        if self.is_running():
            return False

        self.status = "running"
        self.started_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        self.finished_at = None
        self.last_error = None
        self.task = asyncio.create_task(self._run())
        return True

    async def stop(self) -> bool:
        if not self.is_running():
            return False
        assert self.task is not None
        self.task.cancel()
        try:
            await self.task
        except asyncio.CancelledError:
            pass
        self.status = "stopped"
        self.finished_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        return True

    async def _run(self):
        try:
            await run_scraper(
                states=self.states,
                max_cities_per_state=self.cities_per_state,
                headless=True,
                limit_queries=self.limit_queries,
                concurrency=self.concurrency,
                configure_logger=False,
            )
            self.status = "completed"
        except asyncio.CancelledError:
            self.status = "stopped"
            logger.warning("Background scraper stopped.")
            raise
        except Exception as exc:
            self.status = "error"
            self.last_error = f"{type(exc).__name__}: {exc}"
            logger.exception("Background scraper crashed with an unhandled error")
        finally:
            self.finished_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    def summary(self) -> Dict[str, Any]:
        return {
            "status": self.status,
            "is_running": self.is_running(),
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "last_error": self.last_error,
            "config": {
                "states": self.states or "ALL (50 states + DC)",
                "cities_per_state": self.cities_per_state,
                "limit_queries": self.limit_queries,
                "concurrency": self.concurrency,
                "download_photos": scraper_settings.download_photos,
                "total_targets": self.total_targets,
            },
        }


def _check_auth(request: web.Request) -> Optional[web.Response]:
    api_token = os.getenv("API_TOKEN", "").strip()
    if not api_token:
        return None

    provided = request.query.get("token", "").strip()
    if not provided:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.lower().startswith("bearer "):
            provided = auth_header[7:].strip()

    if provided != api_token:
        return web.json_response(
            {"error": "Unauthorized. Pass ?token=... or Authorization: Bearer <API_TOKEN>."},
            status=401,
        )
    return None


def _token_qs(request: web.Request) -> str:
    token = request.query.get("token", "").strip()
    return f"?token={html.escape(token)}" if token else ""


async def handle_health(request: web.Request) -> web.Response:
    return web.json_response({"status": "ok", "db": get_db_backend_name()})


async def handle_api_status(request: web.Request) -> web.Response:
    auth_err = _check_auth(request)
    if auth_err:
        return auth_err

    runner: ScraperRunner = request.app["runner"]
    stats = await asyncio.to_thread(get_db_stats)
    return web.json_response({
        "scraper": runner.summary(),
        "database": stats,
        "recent_logs": list(LOG_BUFFER)[-60:],
    })


async def handle_download_excel(request: web.Request) -> web.Response:
    auth_err = _check_auth(request)
    if auth_err:
        return auth_err

    data = await asyncio.to_thread(build_excel_bytes)
    return web.Response(
        body=data,
        headers={
            "Content-Type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "Content-Disposition": 'attachment; filename="asphalt_contractors.xlsx"',
            "Cache-Control": "no-store",
        },
    )


async def handle_download_json(request: web.Request) -> web.Response:
    auth_err = _check_auth(request)
    if auth_err:
        return auth_err

    data = await asyncio.to_thread(build_json_bytes)
    return web.Response(
        body=data,
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "Content-Disposition": 'attachment; filename="asphalt_contractors.json"',
            "Cache-Control": "no-store",
        },
    )


async def handle_start(request: web.Request) -> web.Response:
    auth_err = _check_auth(request)
    if auth_err:
        return auth_err

    runner: ScraperRunner = request.app["runner"]
    started = runner.start()
    if "text/html" in request.headers.get("Accept", ""):
        raise web.HTTPFound(f"/{_token_qs(request)}")
    return web.json_response({"started": started, "status": runner.status})


async def handle_stop(request: web.Request) -> web.Response:
    auth_err = _check_auth(request)
    if auth_err:
        return auth_err

    runner: ScraperRunner = request.app["runner"]
    stopped = await runner.stop()
    if "text/html" in request.headers.get("Accept", ""):
        raise web.HTTPFound(f"/{_token_qs(request)}")
    return web.json_response({"stopped": stopped, "status": runner.status})


async def handle_dashboard(request: web.Request) -> web.Response:
    auth_err = _check_auth(request)
    if auth_err:
        return auth_err

    runner: ScraperRunner = request.app["runner"]
    stats = await asyncio.to_thread(get_db_stats)
    qualified_rows = await asyncio.to_thread(get_qualified_companies, 30)
    qs = _token_qs(request)

    total_targets = max(runner.total_targets, 1)
    done_queries = stats["completed_queries"]
    pct = min(100.0, round((done_queries / total_targets) * 100.0, 1))

    status_colors = {
        "running": "#16a34a",
        "completed": "#2563eb",
        "idle": "#64748b",
        "stopped": "#d97706",
        "error": "#dc2626",
    }
    badge_color = status_colors.get(runner.status, "#64748b")

    warning_html = ""
    if IS_RAILWAY and not is_postgres():
        warning_html = """
        <div class="alert">
          <strong>Warning:</strong> Running on Railway without <code>DATABASE_URL</code> (using ephemeral SQLite).
          Link your Postgres service by adding variable <code>DATABASE_URL = ${{Postgres.DATABASE_URL}}</code> in Railway Settings so scraped leads persist across deploys.
        </div>
        """

    error_html = ""
    if runner.last_error:
        error_html = f'<div class="alert"><strong>Last error:</strong> {html.escape(runner.last_error)}</div>'

    rows_html_parts = []
    for row in qualified_rows:
        name = html.escape(str(row.get("name") or ""))
        city = html.escape(str(row.get("city") or ""))
        state = html.escape(str(row.get("state") or ""))
        rating = row.get("rating") or "-"
        reviews_cnt = row.get("reviews_count") or 0
        ticket = row.get("estimated_avg_ticket")
        ticket_str = f"${ticket:,.0f}" if isinstance(ticket, (int, float)) else "-"
        web_status = html.escape(str(row.get("website_status_type") or "-"))
        phone = html.escape(str(row.get("phone") or "-"))
        maps_url = html.escape(str(row.get("maps_url") or ""))
        name_cell = f'<a href="{maps_url}" target="_blank" rel="noopener">{name}</a>' if maps_url else name
        rows_html_parts.append(
            f"<tr>"
            f"<td>{name_cell}</td>"
            f"<td>{city}, {state}</td>"
            f"<td>{rating} ({reviews_cnt})</td>"
            f"<td>{ticket_str}</td>"
            f"<td><code>{web_status}</code></td>"
            f"<td>{phone}</td>"
            f"</tr>"
        )

    table_body = (
        "\n".join(rows_html_parts)
        if rows_html_parts
        else '<tr><td colspan="6" class="muted">No qualified leads collected yet.</td></tr>'
    )

    logs_text = html.escape("\n".join(list(LOG_BUFFER)[-80:]) or "Waiting for logs...")
    refresh_meta = '<meta http-equiv="refresh" content="15">' if runner.is_running() else ""

    page = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  {refresh_meta}
  <title>Asphalt Sealcoating Scraper — Status</title>
  <style>
    :root {{ color-scheme: dark; }}
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; padding: 24px; }}
    .wrap {{ max-width: 1120px; margin: 0 auto; }}
    h1 {{ font-size: 22px; margin: 0 0 6px; display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }}
    .badge {{ display: inline-block; padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; text-transform: uppercase; background: {badge_color}; color: #fff; }}
    .sub {{ color: #94a3b8; font-size: 13px; margin-bottom: 20px; }}
    .alert {{ background: #451a03; border: 1px solid #f59e0b; color: #fef3c7; padding: 12px 14px; border-radius: 8px; margin-bottom: 16px; font-size: 13px; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; margin-bottom: 18px; }}
    .card {{ background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 14px 16px; }}
    .card .label {{ color: #94a3b8; font-size: 12px; margin-bottom: 6px; }}
    .card .val {{ font-size: 26px; font-weight: 700; }}
    .bar-wrap {{ background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 14px 16px; margin-bottom: 18px; }}
    .bar-bg {{ background: #0f172a; border-radius: 999px; height: 10px; overflow: hidden; margin-top: 8px; }}
    .bar-fill {{ background: #38bdf8; height: 100%; width: {pct}%; transition: width 0.3s; }}
    .actions {{ display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 20px; }}
    .btn {{ display: inline-block; padding: 9px 14px; border-radius: 8px; font-size: 13px; font-weight: 600; text-decoration: none; border: 1px solid #334155; cursor: pointer; background: #1e293b; color: #f8fafc; }}
    .btn:hover {{ background: #334155; }}
    .btn.primary {{ background: #2563eb; border-color: #2563eb; }}
    .btn.primary:hover {{ background: #1d4ed8; }}
    .btn.danger {{ background: #b91c1c; border-color: #b91c1c; }}
    .btn.danger:hover {{ background: #991b1b; }}
    section {{ background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 16px; margin-bottom: 18px; }}
    h2 {{ font-size: 15px; margin: 0 0 12px; color: #f8fafc; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid #334155; }}
    th {{ color: #94a3b8; font-weight: 600; }}
    a {{ color: #38bdf8; text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    pre {{ background: #020617; color: #cbd5e1; padding: 12px; border-radius: 8px; overflow-x: auto; max-height: 320px; font-size: 12px; line-height: 1.45; margin: 0; }}
    .muted {{ color: #94a3b8; text-align: center; padding: 18px; }}
    code {{ background: #0f172a; padding: 2px 6px; border-radius: 4px; font-size: 12px; }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>
      Asphalt Sealcoating &amp; Paving Scraper
      <span class="badge">{html.escape(runner.status)}</span>
    </h1>
    <div class="sub">
      Database: <strong>{html.escape(stats['db_backend'])}</strong> &middot;
      Concurrency: <strong>{runner.concurrency}</strong> &middot;
      States: <strong>{html.escape(str(runner.states or 'ALL'))}</strong> &middot;
      Started: {html.escape(str(runner.started_at or '-'))}
    </div>

    {warning_html}
    {error_html}

    <div class="actions">
      <a class="btn primary" href="/download/excel{qs}">Download Excel (.xlsx)</a>
      <a class="btn primary" href="/download/json{qs}">Download JSON (.json)</a>
      <a class="btn" href="/api/status{qs}">JSON Status</a>
      <a class="btn" href="/{qs}">Refresh</a>
      <form method="post" action="/api/start{qs}" style="display:inline;">
        <button class="btn" type="submit">Start Scraper</button>
      </form>
      <form method="post" action="/api/stop{qs}" style="display:inline;">
        <button class="btn danger" type="submit">Stop Scraper</button>
      </form>
    </div>

    <div class="bar-wrap">
      <div style="display:flex; justify-content:space-between; font-size:13px;">
        <span>Search Queries Progress</span>
        <strong>{done_queries} / {runner.total_targets} ({pct}%)</strong>
      </div>
      <div class="bar-bg"><div class="bar-fill"></div></div>
    </div>

    <div class="grid">
      <div class="card"><div class="label">Qualified Leads</div><div class="val" style="color:#4ade80;">{stats['qualified_companies']}</div></div>
      <div class="card"><div class="label">Total Companies</div><div class="val">{stats['total_companies']}</div></div>
      <div class="card"><div class="label">Reviews Collected</div><div class="val">{stats['total_reviews']}</div></div>
      <div class="card"><div class="label">Photos Saved</div><div class="val">{stats['total_photos']}</div></div>
    </div>

    <section>
      <h2>Latest Qualified Leads (up to 30)</h2>
      <div style="overflow-x:auto;">
        <table>
          <thead>
            <tr>
              <th>Company</th>
              <th>Location</th>
              <th>Rating (Reviews)</th>
              <th>Est. Ticket</th>
              <th>Website Status</th>
              <th>Phone</th>
            </tr>
          </thead>
          <tbody>
            {table_body}
          </tbody>
        </table>
      </div>
    </section>

    <section>
      <h2>Recent Logs</h2>
      <pre>{logs_text}</pre>
    </section>
  </div>
</body>
</html>"""
    return web.Response(text=page, content_type="text/html")


async def on_startup(app: web.Application):
    await asyncio.to_thread(init_db)
    runner: ScraperRunner = app["runner"]
    if _env_bool("AUTO_START", True):
        logger.info("AUTO_START enabled — launching background scraper task...")
        runner.start()
    else:
        logger.info("AUTO_START disabled — waiting for manual POST /api/start.")


async def on_cleanup(app: web.Application):
    runner: ScraperRunner = app["runner"]
    if runner.is_running():
        logger.info("Shutting down — stopping background scraper task...")
        await runner.stop()


def create_app() -> web.Application:
    app = web.Application()
    app["runner"] = ScraperRunner()
    app.on_startup.append(on_startup)
    app.on_cleanup.append(on_cleanup)

    app.router.add_get("/", handle_dashboard)
    app.router.add_get("/health", handle_health)
    app.router.add_get("/api/status", handle_api_status)
    app.router.add_get("/download/excel", handle_download_excel)
    app.router.add_get("/download/json", handle_download_json)
    app.router.add_post("/api/start", handle_start)
    app.router.add_post("/api/stop", handle_stop)
    return app


def main():
    _setup_web_logger()
    port = int(os.getenv("PORT", "8080"))
    logger.info(f"Starting web server on 0.0.0.0:{port} (DB: {get_db_backend_name()})")
    web.run_app(create_app(), host="0.0.0.0", port=port)


if __name__ == "__main__":
    main()
