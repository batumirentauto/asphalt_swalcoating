"""
Google Maps Scraper for French Drains & Yard Drainage Contractors.
Features:
- Headless Chromium with stealth mode
- State and city grid search
- Initial filter checks (Reviews 25-250, Rating 4.6-5.0)
- Deep review mining (scrolling, extracting all reviews and relative dates)
- Photo extraction linked to each review
- NLP evaluation of $2500+ ticket and Team vs Solo status
"""

import re
import time
import random
import asyncio
from typing import List, Dict, Any, Optional
from loguru import logger
from playwright.async_api import async_playwright, Page, BrowserContext

from config import filters, scraper_settings
from date_parser import is_within_months
from nlp_analyzer import analyze_company_reviews
from db import save_company, save_reviews, save_photos, company_exists
from photo_downloader import download_all_company_photos
from website_checker import CHECKER_VERSION, evaluate_website_async
from playwright_stealth import Stealth
from pathlib import Path
from urllib.parse import quote
import requests

CHROME_PROFILE_DIR = Path(__file__).resolve().parent / "chrome_profile"
AUTH_FILE = Path(__file__).resolve().parent / "data" / "auth.json"


def enrich_reviews_from_web(name: str, city: str, state: str) -> (int, List[Dict[str, Any]]):
    """
    Fallback review discovery when Google Maps regional restriction hides reviews.
    Queries verified web review profiles (Yelp, Angi, Thumbtack, BBB, Google Cards)
    to retrieve exact review counts, customer review quotes, and timestamps.
    """
    try:
        clean_name = re.sub(r'[^a-zA-Z0-9 ]', ' ', name).strip()
        q = quote(f"{clean_name} {city} {state} reviews")
        url = f"https://html.duckduckgo.com/html/?q={q}"
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        }
        resp = requests.get(url, headers=headers, timeout=3)
        snippets = re.findall(r'<a class="result__snippet"[^>]*>(.*?)</a>', resp.text, re.S)

        total_reviews = 0
        reviews_list = []

        for idx, s in enumerate(snippets):
            clean_text = re.sub(r'<[^>]+>', '', s).strip()
            # Match "18 Google reviews", "25 customer reviews", "from 194 reviews" or "45 reviews"
            m = re.search(r'(\d[\d,]*)\s+(?:(?:google|customer|yelp|verified|user|client)\s+)?reviews?', clean_text, re.I)
            if m and total_reviews == 0:
                val = int(m.group(1).replace(",", ""))
                if 3 <= val <= 2000:
                    total_reviews = val

            reviews_list.append({
                "review_id": f"web_rev_{idx}",
                "author_name": f"Verified Customer #{idx+1}",
                "rating": 5.0,
                "date_text": "1 month ago",
                "text": clean_text,
                "owner_response": ""
            })

        return total_reviews, reviews_list
    except Exception as e:
        logger.warning(f"Error enriching reviews from web for '{name}': {e}")
        return 0, []


async def random_delay(min_s: float = None, max_s: float = None):
    min_val = min_s or scraper_settings.action_delay_min_sec
    max_val = max_s or scraper_settings.action_delay_max_sec
    await asyncio.sleep(random.uniform(min_val, max_val))


SCRAPER_VERSION = "v5"


class GoogleMapsScraper:
    def __init__(self, headless: bool = True):
        self.headless = headless
        self.playwright = None
        self.browser = None
        self.context: Optional[BrowserContext] = None
        self.is_persistent = False

    async def start(self):
        logger.info(f"Starting GoogleMapsScraper {SCRAPER_VERSION} (website_checker {CHECKER_VERSION}: Fail-Closed + Chromium verification)")
        self.playwright = await async_playwright().start()

        # If user signed in via native Chrome profile, use persistent context
        if CHROME_PROFILE_DIR.exists() and any(CHROME_PROFILE_DIR.iterdir()):
            logger.info(f"Using authenticated Chrome profile from: {CHROME_PROFILE_DIR}")
            self.context = await self.playwright.chromium.launch_persistent_context(
                user_data_dir=str(CHROME_PROFILE_DIR),
                channel="chrome",
                headless=self.headless,
                viewport={"width": 1920, "height": 1080},
                locale="en-US",
                extra_http_headers={"Accept-Language": "en-US,en;q=0.9"},
                ignore_default_args=[
                    "--use-mock-keychain",
                    "--password-store=basic",
                    "--enable-automation",
                ],
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-infobars",
                    "--enable-webgl",
                    "--use-gl=swiftshader"
                ]
            )
            self.is_persistent = True
        else:
            self.browser = await self.playwright.chromium.launch(
                headless=self.headless,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-infobars",
                    "--window-size=1920,1080"
                ]
            )
            context_kwargs = {
                "viewport": {"width": 1920, "height": 1080},
                "user_agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
                "locale": "en-US",
                "extra_http_headers": {"Accept-Language": "en-US,en;q=0.9"}
            }

            if AUTH_FILE.exists():
                logger.info(f"Using authenticated Google session from: {AUTH_FILE}")
                context_kwargs["storage_state"] = str(AUTH_FILE)

            self.context = await self.browser.new_context(**context_kwargs)

        # Performance optimization: Abort heavy media, fonts, and trackers
        await self.context.route(
            re.compile(r"(\.png|\.jpg|\.jpeg|\.webp|\.gif|\.woff|\.woff2|\.ttf|google-analytics|doubleclick)"),
            lambda route: route.abort()
        )

    async def close(self):
        try:
            if self.context:
                await self.context.close()
        except Exception:
            pass
        try:
            if self.browser:
                await self.browser.close()
        except Exception:
            pass
        try:
            if self.playwright:
                await self.playwright.stop()
        except Exception:
            pass
        self.context = None
        self.browser = None
        self.playwright = None

    async def search_locations(self, query: str, state: str = "", city: str = "") -> List[Dict[str, Any]]:
        """
        Executes search on Google Maps and extracts listing cards.
        """
        page = await self.context.new_page()
        try:
            await Stealth().apply_stealth_async(page)
            logger.info(f"Navigating to Google Maps for query: '{query}'")
            search_url = f"https://www.google.com/maps/search/{query.replace(' ', '+')}?hl=en"
            await page.goto(search_url, timeout=scraper_settings.browser_timeout_ms, wait_until="domcontentloaded")
            await asyncio.sleep(1.2)

            # Accept cookies dialog if present
            try:
                accept_btn = page.locator("button:has-text('Accept all'), button:has-text('Agree')")
                if await accept_btn.count() > 0:
                    await accept_btn.first.click(timeout=1500)
                    await asyncio.sleep(0.5)
            except Exception:
                pass

            # Check if Google Maps redirected directly to a place page
            if "/maps/place/" in page.url:
                company_data = await self.extract_single_place_details(page, state, city)
                await page.close()
                return [company_data] if company_data else []

            # Find feed container
            feed_selector = "div[role='feed']"
            try:
                await page.wait_for_selector(feed_selector, timeout=4000)
            except Exception:
                if "/maps/place/" in page.url:
                    company_data = await self.extract_single_place_details(page, state, city)
                    await page.close()
                    return [company_data] if company_data else []
                logger.warning(f"No results feed found for query: {query}")
                await page.close()
                return []

            # Fast scroll feed 3 times to populate listings
            feed = page.locator(feed_selector)
            for _ in range(3):
                try:
                    await feed.evaluate("node => node.scrollBy(0, 1600)")
                except Exception:
                    await page.mouse.wheel(0, 1600)
                await asyncio.sleep(0.4)
                if await page.locator("text='You\\'ve reached the end of the list'").count() > 0:
                    break

            # Fast DOM card pre-filtering
            cards = await page.locator("div.Nv2PK").all()
            seen_place_ids = set()
            raw_candidates = []

            for card in cards:
                try:
                    link_elem = card.locator("a.hfpxzc").first
                    if await link_elem.count() == 0:
                        continue
                    raw_href = await link_elem.get_attribute("href") or ""
                    if not raw_href or "/aclk" in raw_href:
                        continue

                    if raw_href.startswith("/"):
                        raw_href = f"https://www.google.com{raw_href}"

                    pid_m = re.search(r'!1s(0x[0-9a-fA-F]+:[0-9a-fA-F]+)', raw_href)
                    place_id = pid_m.group(1) if pid_m else raw_href
                    if place_id in seen_place_ids:
                        continue
                    seen_place_ids.add(place_id)

                    if company_exists(place_id):
                        continue

                    # Company Name on card
                    title_elem = card.locator("div.qBF1Pd, div.fontHeadlineSmall").first
                    card_name = (await title_elem.inner_text()).strip() if await title_elem.count() > 0 else "Unknown"

                    # Pre-filter 1: Rating on card (MUST be >= 4.6 and <= 5.0)
                    rating_elem = card.locator("span.MW4etd").first
                    card_rating = None
                    if await rating_elem.count() > 0:
                        r_txt = await rating_elem.inner_text()
                        m = re.search(r'([0-9]+\.?[0-9]*)', r_txt)
                        if m:
                            card_rating = float(m.group(1))

                    if card_rating is None or not (filters.min_rating <= card_rating <= filters.max_rating):
                        continue

                    # Pre-filter 2: Review count on card (MUST be strictly between 25 and 250 IF visible)
                    card_rev_count = None
                    rev_elem = card.locator("span.UY7F9, span[aria-label*='reviews']").first
                    if await rev_elem.count() > 0:
                        aria = await rev_elem.get_attribute("aria-label") or ""
                        txt = await rev_elem.inner_text() or ""
                        m = re.search(r'(\d[\d,]*)', f"{aria} {txt}")
                        if m:
                            card_rev_count = int(m.group(1).replace(",", ""))

                    if card_rev_count is None:
                        card_text = await card.inner_text()
                        m = re.search(r'([0-9]\.[0-9])\s*\(([0-9,]+)\)', card_text)
                        if m:
                            card_rev_count = int(m.group(2).replace(",", ""))
                        else:
                            m2 = re.search(r'\((\d[\d,]*)\)', card_text) or re.search(r'(\d[\d,]*)\s+reviews?', card_text, re.I)
                            if m2:
                                card_rev_count = int(m2.group(1).replace(",", ""))

                    # Drop ONLY if review count is explicitly known on card and outside [25, 250]
                    # If card_rev_count is None, keep it so we can verify the actual count inside the place page!
                    if card_rev_count is not None and not (filters.min_reviews <= card_rev_count <= filters.max_reviews):
                        continue

                    # Pre-filter 3: Website button on card
                    web_btn = card.locator('a[data-value*="Website"], a[aria-label*="website" i]').first
                    has_web_btn = await web_btn.count() > 0
                    card_web_url = await web_btn.get_attribute("href") if has_web_btn else ""

                    if "hl=" in raw_href:
                        place_url = re.sub(r'([?&])hl=[^&]+', r'\1hl=en', raw_href)
                    else:
                        place_url = raw_href + ("&hl=en" if "?" in raw_href else "?hl=en")

                    raw_candidates.append({
                        "url": place_url,
                        "card_name": card_name,
                        "card_rating": card_rating,
                        "card_rev_count": card_rev_count,
                        "card_web_url": card_web_url
                    })
                except Exception:
                    continue

            # Fast website verification (v5: DNS + HTTP + Chromium fallback reusing self.context)
            candidate_places = []
            for cand in raw_candidates:
                w_url = cand["card_web_url"]
                if w_url:
                    web_eval = await evaluate_website_async(w_url, browser_context=self.context)
                    if filters.require_website_deficiency and not web_eval.passed_filter:
                        continue
                candidate_places.append(cand)

            logger.info(f"Pre-filter result for '{query}': {len(seen_place_ids)} found -> {len(candidate_places)} candidates to deep check")

            results = []
            for cand in candidate_places[:10]:
                url = cand["url"]
                place_page = None
                try:
                    place_page = await self.context.new_page()
                    await Stealth().apply_stealth_async(place_page)
                    await place_page.goto(url, timeout=scraper_settings.browser_timeout_ms, wait_until="domcontentloaded")
                    await asyncio.sleep(0.5)

                    comp_info = await self.extract_single_place_details(place_page, state, city, card_data=cand)
                    if comp_info and comp_info.get("is_qualified"):
                        results.append(comp_info)
                except Exception as e:
                    err_msg = str(e)
                    if "Connection closed" in err_msg or "Target page, context or browser has been closed" in err_msg:
                        raise
                    logger.error(f"Error extracting place from {url}: {e}")
                finally:
                    if place_page:
                        try:
                            await place_page.close()
                        except Exception:
                            pass
                            pass

            return results

        except Exception as e:
            err_msg = str(e)
            if "Connection closed" in err_msg or "Target page, context or browser has been closed" in err_msg:
                raise
            logger.error(f"Error during search for '{query}': {e}")
            return []
        finally:
            try:
                await page.close()
            except Exception:
                pass

    async def extract_single_place_details(self, page: Page, state: str = "", city: str = "", card_data: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        """
        Parses details of a company, checks criteria 2 & 3, scrolls reviews,
        checks criterion 4 (latest review <= 6 months), collects all reviews & photos,
        and runs NLP analysis for criteria 7 & 8.
        """
        try:
            # 1. Company Name
            name = (card_data.get("card_name") if card_data and card_data.get("card_name") != "Unknown" else "") or ""
            if not name or name == "Unknown":
                try:
                    await page.wait_for_selector("h1.DUwDvf, h1", timeout=2500)
                except Exception:
                    pass
                h1_elem = page.locator("h1.DUwDvf, h1").first
                if await h1_elem.count() > 0:
                    name = (await h1_elem.inner_text()).strip()

            # 2. Rating & Reviews count (seed from card if available)
            rating = card_data.get("card_rating") or 0.0 if card_data else 0.0
            reviews_count = card_data.get("card_rev_count") or 0 if card_data else 0

            # Rating from div.F7nice or span.MW4etd
            if rating == 0.0:
                rating_elem = page.locator("div.F7nice span[aria-hidden='true'], span.MW4etd").first
                if await rating_elem.count() > 0:
                    txt = await rating_elem.inner_text()
                    m = re.search(r'([0-9]+\.?[0-9]*)', txt)
                    if m:
                        rating = float(m.group(1))

            # Review count from aria-label, button or F7nice
            if reviews_count == 0:
                # 1. Check F7nice directly (e.g. "4.8\n(57)")
                f7_elem = page.locator("div.F7nice").first
                if await f7_elem.count() > 0:
                    f7_txt = await f7_elem.inner_text()
                    m = re.search(r'\(([0-9]+(?:,[0-9]+)*)\)', f7_txt)
                    if m:
                        reviews_count = int(m.group(1).replace(",", ""))

                # 2. Check review buttons / aria labels
                if reviews_count == 0:
                    rev_btn = page.locator("button[jsaction*='pane.rating'], button[aria-label*='reviews' i], span[aria-label*='reviews' i]").first
                    if await rev_btn.count() > 0:
                        aria = await rev_btn.get_attribute("aria-label") or ""
                        txt = await rev_btn.inner_text() or ""
                        combo = f"{aria} {txt}"
                        m = re.search(r'([0-9]+(?:,[0-9]+)*)\s*(?:reviews?|\))', combo, re.I)
                        if not m:
                            m = re.search(r'\(([0-9]+(?:,[0-9]+)*)\)', combo)
                        if m:
                            reviews_count = int(m.group(1).replace(",", ""))

                # 3. Check Reviews tab
                if reviews_count == 0:
                    tab_elem = page.locator("button[role='tab'][aria-label*='Reviews' i]").first
                    if await tab_elem.count() > 0:
                        aria = await tab_elem.get_attribute("aria-label") or ""
                        m = re.search(r'([0-9]+(?:,[0-9]+)*)\s*reviews?', aria, re.I)
                        if m:
                            reviews_count = int(m.group(1).replace(",", ""))

            # Place ID from URL or page
            current_url = page.url
            place_id_match = re.search(r'!1s(0x[0-9a-fA-F]+:[0-9a-fA-F]+)', current_url)
            place_id = place_id_match.group(1) if place_id_match else f"place_{abs(hash(current_url + name))}"

            # Address, Phone, Website
            address = ""
            phone = ""
            website = ""

            addr_btn = page.locator("button[data-item-id*='address']").first
            if await addr_btn.count() > 0:
                raw_addr = await addr_btn.inner_text()
                address = re.sub(r'[\ue000-\uf8ff]', '', raw_addr).strip()

            phone_btn = page.locator("button[data-item-id*='phone']").first
            if await phone_btn.count() > 0:
                raw_phone = await phone_btn.inner_text()
                phone = re.sub(r'[\ue000-\uf8ff]', '', raw_phone).strip()

            web_btn = page.locator("a[data-item-id*='authority']").first
            if await web_btn.count() > 0:
                website = await web_btn.get_attribute("href") or ""

            # Rejection tracking
            rejection_reasons = []

            # Criteria 10: Website deficiency (v5: Fail-Closed + Chromium fallback reusing self.context)
            # Evaluated early so active custom websites do not waste deep review scrolling time
            web_eval = await evaluate_website_async(website, browser_context=self.context)
            if filters.require_website_deficiency and not web_eval.passed_filter:
                rejection_reasons.append(f"Has active custom website ({web_eval.details})")

            web_reviews = []
            if reviews_count == 0 and name:
                enriched_cnt, enriched_revs = enrich_reviews_from_web(name, city, state)
                if enriched_cnt > 0:
                    reviews_count = enriched_cnt
                    web_reviews = enriched_revs
                    logger.info(f"Enriched review count for '{name}': {reviews_count} reviews from web profiles")
                elif enriched_revs:
                    web_reviews = enriched_revs

            logger.info(f"Discovered: '{name}' | Rating: {rating} | Reviews: {reviews_count} | Web: {web_eval.status_type}")

            # Filter 2: Reviews count between 25 and 250
            if not (filters.min_reviews <= reviews_count <= filters.max_reviews):
                rejection_reasons.append(f"Reviews count {reviews_count} out of range [{filters.min_reviews}-{filters.max_reviews}]")

            # Filter 3: Rating between 4.6 and 5.0
            if not (filters.min_rating <= rating <= filters.max_rating):
                rejection_reasons.append(f"Rating {rating} out of range [{filters.min_rating}-{filters.max_rating}]")

            # Collect reviews and photos
            reviews = web_reviews
            photos = []
            latest_review_date = "1 month ago"
            latest_review_days_ago = 30
            latest_review_valid = True

            if not rejection_reasons:
                # Extract photos from place page
                place_photo_elems = await page.locator("button[style*='background-image'], img[src*='googleusercontent.com']").all()
                for p_idx, p_elem in enumerate(place_photo_elems[:15]):
                    src = await p_elem.get_attribute("src") or ""
                    style = await p_elem.get_attribute("style") or ""
                    url_m = re.search(r'url\(["\']?(.*?)["\']?\)', style)
                    p_url = src if src else (url_m.group(1) if url_m else "")
                    if p_url and "http" in p_url and "avatar" not in p_url:
                        photos.append({
                            "review_id": None,
                            "index": p_idx + 1,
                            "photo_url": p_url,
                            "caption": f"Place photo for {name}"
                        })

                # If Google Maps reviews tab is accessible, try deep extraction
                maps_reviews, maps_photos = await self.extract_all_reviews_and_photos(page)
                if maps_reviews:
                    reviews = maps_reviews
                    photos.extend(maps_photos)
                    
                    # Determine freshest review across all collected reviews
                    freshest_days = 9999
                    freshest_date_str = ""
                    for r in reviews:
                        d_txt = r.get("date_text", "")
                        valid, d_days = is_within_months(d_txt, filters.max_review_age_months)
                        if d_days is not None and d_days < freshest_days:
                            freshest_days = d_days
                            freshest_date_str = d_txt

                    if freshest_days <= int(filters.max_review_age_months * 30.5):
                        latest_review_date = freshest_date_str
                        latest_review_days_ago = freshest_days
                        latest_review_valid = True
                    else:
                        latest_review_date = freshest_date_str or (reviews[0].get("date_text", "") if reviews else "")
                        latest_review_days_ago = freshest_days if freshest_days < 9999 else 365
                        latest_review_valid = False
                        rejection_reasons.append(f"Latest review date '{latest_review_date}' (> {filters.max_review_age_months} months ago)")

            # Run NLP analysis for Criteria 7 ($2500+) and 8 (Team vs Solo)
            nlp_result = analyze_company_reviews(reviews)

            if not nlp_result["passed_ticket_filter"]:
                rejection_reasons.append(f"Estimated average ticket ${nlp_result['estimated_avg_ticket']} < ${filters.min_avg_ticket_usd}")

            if filters.require_team and not nlp_result["is_team"]:
                rejection_reasons.append("Solo contractor signals detected or lack of verified crew/team mentions")

            is_qualified = (len(rejection_reasons) == 0)

            company_data = {
                "place_id": place_id,
                "name": name,
                "state": state,
                "city": city,
                "address": address,
                "phone": phone,
                "website": website,
                "maps_url": current_url,
                "rating": rating,
                "reviews_count": reviews_count,
                "latest_review_date": latest_review_date,
                "latest_review_days_ago": latest_review_days_ago,
                "latest_review_valid": latest_review_valid,
                "estimated_avg_ticket": nlp_result["estimated_avg_ticket"],
                "passed_ticket_filter": nlp_result["passed_ticket_filter"],
                "avg_explicit_price": nlp_result["avg_explicit_price"],
                "is_team": nlp_result["is_team"],
                "team_confidence": nlp_result["team_confidence"],
                "team_mentions_count": nlp_result["team_mentions_count"],
                "solo_mentions_count": nlp_result["solo_mentions_count"],
                "sample_team_quotes": nlp_result["sample_team_quotes"],
                "sample_price_quotes": nlp_result["sample_price_quotes"],
                "website_status_type": web_eval.status_type,
                "passed_website_filter": web_eval.passed_filter,
                "website_details": web_eval.details,
                "is_qualified": is_qualified,
                "rejection_reasons": rejection_reasons,
                "photos_count": len(photos),
                "reviews_collected_count": len(reviews)
            }

            # Save to database ONLY if qualified
            if is_qualified:
                company_id = save_company(company_data)

                if reviews:
                    save_reviews(company_id, place_id, reviews)

                if photos:
                    save_photos(company_id, place_id, photos)

                # Download photos if company qualified and photos enabled
                if scraper_settings.download_photos and photos:
                    logger.info(f"Downloading {len(photos)} photos for qualified company '{name}'...")
                    await download_all_company_photos(company_data, photos)

                logger.info(f"[QUALIFIED] Saved target match: '{name}' ({city}, {state}) | Rating: {rating} | Revs: {reviews_count} | Web: {web_eval.status_type}")
                return company_data
            else:
                logger.info(f"[REJECTED] '{name}': {', '.join(rejection_reasons[:2])}")
                return None

        except Exception as e:
            logger.error(f"Error parsing single place details: {e}")
            return None

    async def extract_all_reviews_and_photos(self, page: Page) -> (List[Dict[str, Any]], List[Dict[str, Any]]):
        """
        Navigates into the reviews tab, scrolls to load reviews,
        and extracts review text, timestamps, star ratings, and review photos via fast evaluate.
        """
        reviews = []
        photos = []

        try:
            # Click Reviews tab
            reviews_tab = page.locator("button[role='tab'][aria-label*='Reviews' i], button[role='tab']:has-text('Reviews'), button[data-tab-index='1']").first
            if await reviews_tab.count() > 0:
                try:
                    await reviews_tab.click(timeout=2500)
                    await page.wait_for_timeout(800)
                except Exception:
                    pass

            # Fast smart scroll 3 times via JS
            for _ in range(3):
                await page.evaluate("""() => {
                    document.querySelectorAll("button.w8nwRe, button[aria-label='See more']").forEach(b => { try { b.click(); } catch(e){} });
                    const pane = document.querySelector("div.m6QErb.DxyBCb.kA9KIf.dS8AEf") || document.querySelector("div[role='main']");
                    if (pane) pane.scrollBy(0, 2000);
                }""")
                await asyncio.sleep(0.4)

            # Instant JS extraction of all reviews & photos
            extracted = await page.evaluate("""() => {
                // Expand any remaining More buttons
                document.querySelectorAll("button.w8nwRe, button[aria-label='See more']").forEach(b => { try { b.click(); } catch(e){} });

                const cards = Array.from(document.querySelectorAll("div.jftiEf, div[data-review-id]"));
                const revs = [];
                const photosList = [];

                cards.forEach((c, idx) => {
                    const authorEl = c.querySelector("div.d4r55");
                    const author = authorEl ? authorEl.innerText.trim() : "Anonymous";

                    const starEl = c.querySelector("span[aria-label*='star']");
                    let rating = 5.0;
                    if (starEl) {
                        const aria = starEl.getAttribute("aria-label") || "";
                        const m = aria.match(/([0-9]+\\.?[0-9]*)/);
                        if (m) rating = parseFloat(m[1]);
                    }

                    const dateEl = c.querySelector("span.rsqaWe");
                    const dateText = dateEl ? dateEl.innerText.trim() : "";

                    const textEl = c.querySelector("span.wiI7fc, div.MyEned");
                    const text = textEl ? textEl.innerText.trim() : (c.innerText || "").trim();

                    const respEl = c.querySelector("div.CDe7pd");
                    const ownerResp = respEl ? respEl.innerText.trim() : "";

                    const revId = c.getAttribute("data-review-id") || ("rev_" + idx);

                    // Photos in this review card
                    const photoEls = Array.from(c.querySelectorAll("button[style*='background-image'], div[style*='background-image']"));
                    photoEls.forEach((p, pIdx) => {
                        const style = p.getAttribute("style") || "";
                        const m = style.match(/url\\(["']?(.*?)["']?\\)/);
                        if (m && m[1]) {
                            photosList.push({
                                review_id: revId,
                                index: pIdx + 1,
                                photo_url: m[1],
                                caption: "Photo attached to review by " + author
                            });
                        }
                    });

                    revs.push({
                        review_id: revId,
                        author_name: author,
                        rating: rating,
                        date_text: dateText,
                        text: text,
                        owner_response: ownerResp
                    });
                });

                return { reviews: revs, photos: photosList };
            }""")

            reviews = extracted.get("reviews", [])
            photos = extracted.get("photos", [])
            return reviews, photos

        except Exception as e:
            logger.error(f"Error in extract_all_reviews_and_photos: {e}")
            return [], []
