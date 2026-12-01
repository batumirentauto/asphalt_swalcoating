"""
Main Orchestration Script for US French Drains & Yard Drainage Scraper.
Handles multi-state scheduling, checkpointing, and exports.
"""

import sys
import asyncio
import argparse
from loguru import logger

from config import filters, scraper_settings, DB_PATH, EXCEL_PATH, JSON_PATH
from db import init_db, is_search_done, mark_search_done, get_qualified_companies, get_all_companies, get_db_backend_name
from locations import generate_search_targets, US_STATES_AND_CITIES
from scraper import GoogleMapsScraper
from exporter import export_to_excel, export_to_json


def setup_logger():
    logger.remove()
    logger.add(
        sys.stderr,
        format="<green>{time:HH:mm:ss}</green> | <level>{level: <7}</level> | <cyan>{message}</cyan>",
        level="INFO"
    )
    logger.add(
        "data/scraper.log",
        rotation="10 MB",
        retention="14 days",
        level="DEBUG"
    )


async def run_scraper(
    states=None,
    max_cities_per_state=None,
    headless=True,
    limit_queries=None,
    concurrency=3,
    configure_logger=True
):
    if configure_logger:
        setup_logger()
    init_db()

    logger.info("=" * 60)
    logger.info("  GOOGLE MAPS US CONTRACTOR SCRAPER: ASPHALT SEALCOATING & SMALL PAVING")
    logger.info("=" * 60)
    logger.info(f"Target Criteria:")
    logger.info(f"  • Reviews Count: {filters.min_reviews} - {filters.max_reviews}")
    logger.info(f"  • Rating: {filters.min_rating} - {filters.max_rating}")
    logger.info(f"  • Latest Review: max {filters.max_review_age_months} months ago")
    logger.info(f"  • Average Ticket: > ${filters.min_avg_ticket_usd}")
    logger.info(f"  • Contractor Type: Team/Crew required (Solo rejected)")
    logger.info(f"  • Concurrency Workers: {concurrency}")
    logger.info(f"  • Headless Mode: {headless}")
    logger.info("=" * 60)

    targets = generate_search_targets(states=states, max_cities_per_state=max_cities_per_state)
    logger.info(f"Generated {len(targets)} location search queries across selected US regions.")

    if limit_queries:
        targets = targets[:limit_queries]
        logger.info(f"Limited run to first {limit_queries} search queries.")

    # Filter out already completed queries
    pending_targets = [t for t in targets if not is_search_done(t["query"])]
    logger.info(f"Progress checkpoint: {len(targets) - len(pending_targets)} done, {len(pending_targets)} pending to execute.")

    if not pending_targets:
        logger.success("All search targets are already completed! Running export...")
        export_to_excel()
        export_to_json()
        return

    scraper = GoogleMapsScraper(headless=headless)
    await scraper.start()

    queue = asyncio.Queue()
    for idx, target in enumerate(pending_targets, 1):
        queue.put_nowait((idx, target))

    processed_count = 0
    lock = asyncio.Lock()

    async def worker(worker_id: int):
        nonlocal processed_count
        while not queue.empty():
            try:
                idx, target = queue.get_nowait()
            except asyncio.QueueEmpty:
                break

            query = target["query"]
            state = target["state"]
            city = target["city"]

            logger.info(f"[W{worker_id}][{idx}/{len(pending_targets)}] Search: '{query}' ({city}, {state})")
            results = None
            for attempt in range(2):
                try:
                    results = await scraper.search_locations(query, state=state, city=city)
                    break
                except Exception as e:
                    err_str = str(e)
                    logger.warning(f"[W{worker_id}] Error on '{query}' (attempt {attempt+1}): {e}")
                    if "Connection closed" in err_str or "closed" in err_str or "Target" in err_str:
                        async with lock:
                            logger.info(f"Restarting browser due to connection error...")
                            try:
                                await scraper.close()
                            except Exception:
                                pass
                            await asyncio.sleep(2)
                            await scraper.start()
                    else:
                        break

            if results is None:
                results = []

            async with lock:
                mark_search_done(query, len(results))
                processed_count += 1
                if processed_count % 15 == 0:
                    export_to_excel()
                    export_to_json()

                # Periodically recycle browser every 70 queries to keep memory clean
                if processed_count % 70 == 0:
                    logger.info("Recycling browser to prevent memory bloat...")
                    try:
                        await scraper.close()
                    except Exception:
                        pass
                    await asyncio.sleep(1)
                    await scraper.start()

            queue.task_done()
            await asyncio.sleep(0.3)

    try:
        workers = [asyncio.create_task(worker(w_id + 1)) for w_id in range(concurrency)]
        await asyncio.gather(*workers)

    except (KeyboardInterrupt, asyncio.CancelledError):
        logger.warning("Interrupted by user. Saving current progress...")
    finally:
        try:
            await scraper.close()
        except Exception:
            pass
        logger.info("Generating final Excel and JSON exports...")
        export_to_excel()
        export_to_json()

        qualified = get_qualified_companies()
        total = get_all_companies()
        logger.info("=" * 60)
        logger.info(f"RUN FINISHED: Found {len(total)} total contractors | {len(qualified)} QUALIFIED MATCHES")
        logger.info(f"Reports saved to:")
        logger.info(f"  • Excel: {EXCEL_PATH}")
        logger.info(f"  • JSON:  {JSON_PATH}")
        logger.info(f"  • DB:    {get_db_backend_name()}")
        logger.info("=" * 60)


def main():
    parser = argparse.ArgumentParser(description="Google Maps Asphalt Sealcoating & Small Paving Contractor Scraper")
    parser.add_argument("--state", type=str, help="Specific US State code (e.g. FL, TX, NC, CA). Defaults to all states.")
    parser.add_argument("--cities-per-state", type=int, default=None, help="Limit number of cities per state (e.g. 3 for quick test).")
    parser.add_argument("--limit-queries", type=int, default=None, help="Limit total search queries.")
    parser.add_argument("--concurrency", type=int, default=3, help="Number of concurrent workers (default: 3).")
    parser.add_argument("--headed", action="store_true", help="Run with visible browser window (default is headless).")
    parser.add_argument("--export-only", action="store_true", help="Export existing database records to Excel/JSON without scraping.")
    parser.add_argument("--dry-run", action="store_true", help="Validate setup, database, and NLP pipeline without network scraping.")

    args = parser.parse_args()

    if args.export_only:
        init_db()
        export_to_excel()
        export_to_json()
        print("Export completed.")
        return

    if args.dry_run:
        from test_pipeline import run_self_tests
        run_self_tests()
        return

    states_list = [s.strip().upper() for s in args.state.split(",")] if args.state else None
    headless = not args.headed

    asyncio.run(run_scraper(
        states=states_list,
        max_cities_per_state=args.cities_per_state,
        headless=headless,
        limit_queries=args.limit_queries,
        concurrency=args.concurrency
    ))


if __name__ == "__main__":
    main()
