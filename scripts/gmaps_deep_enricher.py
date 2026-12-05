#!/usr/bin/env python3
"""
gmaps_deep_enricher — Zonus Pass-2 Deep Google Maps Enricher (Niche-Agnostic)

Runs AFTER Pass-1 company discovery/filtering to mine the remaining ~60% of
structured business intelligence from each selected contractor's Google Maps
profile (`maps_url`):
  1. Overview tab: primary category, service area, full 7-day hours (24/7 & weekend flags),
     Profiles (Facebook / Instagram / YouTube / LinkedIn / Yelp / BBB), Q&A, Owner Updates.
  2. About tab: official owner description ("From <Business>"), GBP identity badges
     (Family-owned, Veteran-owned, Women-owned), Service options (Online estimates,
     Onsite services), accepted Payments (Credit cards, Checks, Cash, NFC).
  3. Reviews tab (deep): Review Topic chips (with counts) + up to N expanded reviews
     with accurate 1-5 star parsing and cleaned owner_response text.
  4. Evidence-backed Signal Detector: produces structured booleans + exact verbatim
     evidence snippets ready to turn dynamic website sections ON/OFF with Zero Fabrication.

Reusable across ANY local-trade niche (Asphalt, Septic, Roofing, Tree Service, HVAC,
Plumbing, Drainage, Painting, Landscaping).

Usage:
  .venv/bin/python scripts/gmaps_deep_enricher.py --input site_data/leads_150.json --output site_data/enriched_deep.json --limit 5
  .venv/bin/python scripts/gmaps_deep_enricher.py --input site_data/leads_150.json --output site_data/enriched_deep.json --resume
  .venv/bin/python scripts/gmaps_deep_enricher.py --input data/asphalt_contractors.db --output site_data/enriched_deep.json --limit 10
"""

import argparse
import asyncio
import json
import random
import re
import sqlite3
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from playwright.async_api import async_playwright, BrowserContext, Page

try:
    from playwright_stealth import Stealth
    HAS_STEALTH = True
except Exception:
    HAS_STEALTH = False


ROOT = Path(__file__).resolve().parent.parent
CHROME_PROFILE_DIR = ROOT / "chrome_profile"
AUTH_FILE = ROOT / "data" / "auth.json"


# ---------------------------------------------------------------------------
# Niche-agnostic signal detection (strictly evidence-backed, zero fabrication)
# ---------------------------------------------------------------------------

SIGNAL_PATTERNS = {
    "property_protection": re.compile(
        r"\b(tape|taped|mask(?:ed|ing)?|hand[- ]?edg(?:e|ed|ing)|edg(?:ed|ing)\s+the|trim(?:med|ming)?\s+(?:the\s+)?(?:lawn|grass|edge)|splatter|overspray|no\s+spills?|clean\s+straight\s+edge|clean\s?up|cleaned\s+up|spotless|neat\s+and\s+clean|tidy|swept|blew\s+off|protect(?:ed|ing)?|no\s+mess|left\s+no\s+trace|avoid(?:ed|ing)?\s+.*?(?:concrete|brick|lawn|grass))\b",
        re.I,
    ),
    "family_owned": re.compile(
        r"\b(family[- ]?owned|family[- ]?run|family[- ]?operated|family\s+business|father\s+and\s+son|dad\s+and\s+son|two\s+brothers|husband\s+and\s+wife|second[- ]generation|third[- ]generation)\b",
        re.I,
    ),
    "veteran_owned": re.compile(
        r"\b(veteran[- ]?owned|military\s+veteran|army\s+veteran|marine\s+veteran|navy\s+veteran|veteran[- ]?operated)\b",
        re.I,
    ),
    "payment_transparency": re.compile(
        r"\b(written\s+(?:quote|estimate|contract)|upfront|no\s+hidden|honest\s+pric|fair\s+pric|reasonable\s+pric|military\s+discount|veteran\s+discount|senior\s+discount|invoice|financing|payment\s+plan|credit\s+card|exact\s+quote|to\s+the\s+penny)\b",
        re.I,
    ),
    "warranty_licensing": re.compile(
        r"\b(licens(?:ed|e)|insured|bonded|certified|warranty|guarantee[ds]?|stood\s+behind|stand(?:s)?\s+behind|came\s+back\s+(?:out\s+)?(?:at\s+no\s+cost|for\s+free|to\s+fix)|no\s+extra\s+charge|re-?treated\s+.*no\s+cost|insurance\s+claim)\b",
        re.I,
    ),
    "emergency_fast": re.compile(
        r"\b(24/7|24\s*hours?|emergency|same[- ]?day|next[- ]?day|urgent|within\s+(?:an|the)\s+hour|right\s+away|immediately|weekend\s+service)\b",
        re.I,
    ),
    "photo_online_estimates": re.compile(
        r"\b(online\s+estimate|quick\s+estimate|text(?:ed)?\s+(?:him|them|a\s+photo|photos|pictures)|sent\s+(?:a\s+)?(?:photo|photos|pictures)|quote\s+by\s+text|virtual\s+estimate|satellite\s+measurement)\b",
        re.I,
    ),
    "commercial_hoa": re.compile(
        r"\b(parking\s+lot|hoa|homeowners?\s+association|commercial|property\s+manag|church|warehouse|plaza|strip\s+mall|school|municipality|after[- ]?hours|off[- ]?hours|minimal\s+disruption|ada\s+(?:stalls?|compliance|stencils?))\b",
        re.I,
    ),
    "insurance_help": re.compile(
        r"\b(insurance\s+claim|worked\s+with\s+(?:our|my)\s+insurance|handled\s+insurance|storm\s+damage|adjuster)\b",
        re.I,
    ),
}

YEARS_PATTERNS = [
    re.compile(r"\b(?:since|established\s+in|est\.?|founded\s+in|serving\s+.*?\s+since)\s+(19[5-9]\d|20[0-2]\d)\b", re.I),
    re.compile(r"\b(?:over\s+)?(\d{1,2})\+?\s+years?\s+(?:of\s+experience|in\s+business|serving)\b", re.I),
]


def extract_evidence_sentences(texts: List[Dict[str, str]], pattern: re.Pattern, limit: int = 3) -> List[Dict[str, str]]:
    """Return up to `limit` clean verbatim evidence snippets with their source author."""
    hits = []
    seen_authors = set()
    for item in texts:
        author = item.get("author", "")
        if author and author in seen_authors:
            continue
        txt = item.get("text", "")
        if not txt or not pattern.search(txt):
            continue
        sentences = re.split(r"(?<=[.!?])\s+", txt)
        matched_s = ""
        for s in sentences:
            s_clean = s.strip()
            if pattern.search(s_clean) and 20 <= len(s_clean) <= 220:
                matched_s = s_clean
                break
        if not matched_s:
            m = pattern.search(txt)
            start = max(0, m.start() - 70)
            end = min(len(txt), m.end() + 90)
            matched_s = txt[start:end].strip()
        hits.append({"source": item.get("source", "review"), "author": author, "quote": matched_s})
        if author:
            seen_authors.add(author)
        if len(hits) >= limit:
            break
    return hits


def compute_signals(record: Dict[str, Any]) -> Dict[str, Any]:
    """Build niche-agnostic, evidence-backed signal map for dynamic website sections."""
    attrs = record.get("about", {}).get("attributes", {}) or {}
    flat_attrs = [a.lower() for vals in attrs.values() for a in vals]
    owner_desc = (record.get("about", {}).get("owner_description") or "").strip()
    hours_info = record.get("hours", {}) or {}

    # Only mine positive (4-5 star) reviews + owner_description + owner_responses + Q&A
    corpus: List[Dict[str, str]] = []
    if owner_desc:
        corpus.append({"source": "gbp_about", "author": "Business Description", "text": owner_desc})

    for q in record.get("qa", []) or []:
        if q.get("answer"):
            corpus.append({"source": "gbp_qa", "author": q.get("answer_author") or "Owner", "text": q["answer"]})

    for u in record.get("updates", []) or []:
        if u.get("text"):
            corpus.append({"source": "gbp_update", "author": "Owner Update", "text": u["text"]})

    # Mine review topic chips too (they summarize ALL 50-250 reviews even without login!)
    for t in record.get("review_topics", []) or []:
        t_name = (t.get("topic") or "").strip()
        t_cnt = t.get("count") or 0
        if t_name:
            corpus.append({
                "source": "gbp_review_topic",
                "author": f"Topic ({t_cnt} reviews)" if t_cnt else "Topic",
                "text": f"{t_name} (mentioned in {t_cnt} reviews)",
            })

    positive_revs = [
        r for r in (record.get("reviews_deep") or [])
        if (r.get("rating") is None or r.get("rating") >= 4) and (r.get("text") or "").strip()
    ]
    for r in positive_revs:
        corpus.append({"source": "review", "author": r.get("author_name") or "Customer", "text": r["text"]})

    owner_responses = [
        r.get("owner_response", "").strip()
        for r in (record.get("reviews_deep") or [])
        if (r.get("owner_response") or "").strip()
    ]

    # Payments from official GBP About tab
    payments = []
    for cat, vals in attrs.items():
        if "payment" in cat.lower():
            payments.extend(vals)

    # Years / Established year detection
    established_year = None
    years_in_business = None
    full_owner_and_rev = owner_desc + "\n" + "\n".join(c["text"] for c in corpus[:15])
    m_yr = YEARS_PATTERNS[0].search(full_owner_and_rev)
    if m_yr:
        yr = int(m_yr.group(1))
        if 1950 <= yr <= datetime.now().year:
            established_year = yr
    m_cnt = YEARS_PATTERNS[1].search(full_owner_and_rev)
    if m_cnt:
        yc = int(m_cnt.group(1))
        if 2 <= yc <= 80:
            years_in_business = yc

    signals: Dict[str, Any] = {}
    for sig_key, pat in SIGNAL_PATTERNS.items():
        ev = extract_evidence_sentences(corpus, pat, limit=3)
        sources = sorted({e["source"] for e in ev})
        enabled = len(ev) > 0

        # Boost with official structured GBP attributes / hours
        if sig_key == "family_owned" and any("family" in a for a in flat_attrs):
            enabled = True
            if "gbp_about_badge" not in sources:
                sources.insert(0, "gbp_about_badge")
        elif sig_key == "veteran_owned" and any("veteran" in a for a in flat_attrs):
            enabled = True
            if "gbp_about_badge" not in sources:
                sources.insert(0, "gbp_about_badge")
        elif sig_key == "photo_online_estimates" and any("online estimate" in a for a in flat_attrs):
            enabled = True
            if "gbp_about_badge" not in sources:
                sources.insert(0, "gbp_about_badge")
        elif sig_key == "payment_transparency" and payments:
            enabled = True
            if "gbp_payments" not in sources:
                sources.insert(0, "gbp_payments")
        elif sig_key == "emergency_fast" and hours_info.get("is_24_7"):
            enabled = True
            if "gbp_hours_24_7" not in sources:
                sources.insert(0, "gbp_hours_24_7")

        signals[sig_key] = {
            "enabled": enabled,
            "confidence_count": len(ev) + (2 if any(s.startswith("gbp_") for s in sources) else 0),
            "sources": sources,
            "evidence": ev,
        }

    # Owner voice signal (official description OR authentic owner responses)
    signals["owner_voice"] = {
        "enabled": bool(owner_desc or len(owner_responses) >= 1),
        "has_owner_description": bool(owner_desc),
        "owner_responses_count": len(owner_responses),
        "sample_responses": owner_responses[:3],
    }

    signals["meta"] = {
        "established_year": established_year,
        "years_in_business": years_in_business,
        "payments_accepted": payments,
        "is_24_7": bool(hours_info.get("is_24_7")),
        "weekend_hours": bool(hours_info.get("weekend_hours")),
        "has_social_profiles": bool(record.get("profiles")),
    }
    return signals


# ---------------------------------------------------------------------------
# Google Maps Deep Scraper (Pass-2)
# ---------------------------------------------------------------------------

class GMapsDeepEnricher:
    def __init__(self, headless: bool = True, max_reviews: int = 30, verbose: bool = False):
        self.headless = headless
        self.max_reviews = max_reviews
        self.verbose = verbose
        self.playwright = None
        self.browser = None
        self.context: Optional[BrowserContext] = None

    async def start(self):
        self.playwright = await async_playwright().start()
        if CHROME_PROFILE_DIR.exists() and any(CHROME_PROFILE_DIR.iterdir()):
            self.context = await self.playwright.chromium.launch_persistent_context(
                user_data_dir=str(CHROME_PROFILE_DIR),
                channel="chrome",
                headless=self.headless,
                viewport={"width": 1440, "height": 960},
                locale="en-US",
                extra_http_headers={"Accept-Language": "en-US,en;q=0.9"},
                ignore_default_args=["--enable-automation"],
                args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
            )
        else:
            self.browser = await self.playwright.chromium.launch(
                headless=self.headless,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--window-size=1440,960",
                ],
            )
            ctx_kwargs: Dict[str, Any] = {
                "viewport": {"width": 1440, "height": 960},
                "user_agent": (
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
                ),
                "locale": "en-US",
                "extra_http_headers": {"Accept-Language": "en-US,en;q=0.9"},
            }
            if AUTH_FILE.exists():
                ctx_kwargs["storage_state"] = str(AUTH_FILE)
            self.context = await self.browser.new_context(**ctx_kwargs)

        # Block heavy media & analytics for speed (we already have Pass-1 photos)
        await self.context.route(
            re.compile(r"(\.png|\.jpg|\.jpeg|\.webp|\.gif|\.woff|\.woff2|\.ttf|google-analytics|doubleclick|maps/vt)"),
            lambda route: route.abort(),
        )

    async def close(self):
        for obj in (self.context, self.browser, self.playwright):
            if obj:
                try:
                    await obj.close() if obj is not self.playwright else await obj.stop()
                except Exception:
                    pass

    def _normalize_url(self, url: str) -> str:
        if "hl=" in url:
            return re.sub(r"([?&])hl=[^&]+", r"\1hl=en", url)
        return url + ("&hl=en" if "?" in url else "?hl=en")

    async def _dismiss_consent(self, page: Page):
        try:
            btn = page.locator("button:has-text('Accept all'), button:has-text('Reject all'), button:has-text('Agree')").first
            if await btn.count() > 0:
                await btn.click(timeout=1500)
                await asyncio.sleep(0.5)
        except Exception:
            pass

    async def _extract_overview(self, page: Page) -> Dict[str, Any]:
        # Expand hours dropdown if collapsed
        try:
            oh_btn = page.locator("button[data-item-id*='oh'], div[aria-label*='Hours'], span[aria-label*='Hours']").first
            if await oh_btn.count() > 0:
                await oh_btn.click(timeout=1500)
                await asyncio.sleep(0.35)
        except Exception:
            pass

        # Scroll overview pane down slightly to load Profiles / Updates / Q&A blocks
        try:
            for _ in range(3):
                await page.evaluate("""() => {
                    const pane = document.querySelector("div.m6QErb.DxyBCb.kA9KIf.dS8AEf") || document.querySelector("div[role='main']");
                    if (pane) pane.scrollBy(0, 900);
                }""")
                await asyncio.sleep(0.3)
            # Scroll back up
            await page.evaluate("""() => {
                const pane = document.querySelector("div.m6QErb.DxyBCb.kA9KIf.dS8AEf") || document.querySelector("div[role='main']");
                if (pane) pane.scrollTo(0, 0);
            }""")
            await asyncio.sleep(0.2)
        except Exception:
            pass

        data = await page.evaluate("""() => {
            const clean = (s) => (s || "").replace(/[\\ue000-\\uf8ff]/g, "").replace(/\\s+/g, " ").trim();

            // 1. Primary Category
            const catBtn = document.querySelector("button.DkEaL, button[jsaction*='category']");
            const primaryCategory = catBtn ? clean(catBtn.innerText) : "";

            // 2. Address & Service Area
            const addrEl = document.querySelector("button[data-item-id='address']");
            const address = addrEl ? clean(addrEl.innerText) : "";

            let serviceArea = "";
            const saEl = document.querySelector("button[data-item-id='service_area'], div[data-item-id='service_area']");
            if (saEl) {
                serviceArea = clean(saEl.innerText);
            } else {
                const infoBtns = Array.from(document.querySelectorAll("button[data-item-id], div.Io6YTe"));
                for (const el of infoBtns) {
                    const t = clean(el.innerText);
                    if (/^Serves\\s+/i.test(t) && t.length < 140) {
                        serviceArea = t;
                        break;
                    }
                }
            }

            // 3. Hours (table rows + aria-label fallback)
            const schedule = {};
            const days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
            const rows = Array.from(document.querySelectorAll("table.eK4R0e tr, table.WgFkxc tr"));
            for (const tr of rows) {
                const cells = Array.from(tr.querySelectorAll("td"));
                if (cells.length >= 2) {
                    const d = clean(cells[0].innerText);
                    const h = clean(cells[1].innerText);
                    if (d && h) schedule[d] = h;
                }
            }
            // Fallback from aria-label on hours container
            let hoursAria = "";
            const ohEl = document.querySelector("[aria-label*='Monday'], [aria-label*='Open 24 hours'], button[data-item-id*='oh']");
            if (ohEl) {
                hoursAria = clean(ohEl.getAttribute("aria-label") || ohEl.innerText);
            }
            if (Object.keys(schedule).length === 0 && hoursAria) {
                for (const d of days) {
                    const re = new RegExp(d + "[,:\\\\s]+([^;]+)", "i");
                    const m = hoursAria.match(re);
                    if (m) schedule[d] = clean(m[1]);
                }
            }

            // 4. Website + Social Profiles (from authority + Profiles section + all external links)
            const webEl = document.querySelector("a[data-item-id='authority']");
            const website = webEl ? (webEl.getAttribute("href") || "") : "";

            const profiles = {};
            const socialDomains = {
                facebook: "facebook.com",
                instagram: "instagram.com",
                linkedin: "linkedin.com",
                youtube: "youtube.com",
                x: "x.com",
                twitter: "twitter.com",
                yelp: "yelp.com",
                bbb: "bbb.org",
                nextdoor: "nextdoor.com",
                tiktok: "tiktok.com",
            };
            const allLinks = Array.from(document.querySelectorAll("a[href]"));
            for (const a of allLinks) {
                let href = a.getAttribute("href") || "";
                // Unwrap google redirect links if any
                const qm = href.match(/[?&](?:q|url)=([^&]+)/);
                if (href.includes("google.com/url") && qm) {
                    try { href = decodeURIComponent(qm[1]); } catch(e) {}
                }
                const low = href.toLowerCase();
                if (!low.startsWith("http") || low.includes("google.com/maps") || low.includes("accounts.google")) continue;
                for (const [k, dom] of Object.entries(socialDomains)) {
                    if (low.includes(dom) && !profiles[k]) {
                        profiles[k] = href;
                    }
                }
            }

            // 5. Inline Owner Description snippet if present on Overview
            let overviewSummary = "";
            const sumEl = document.querySelector("div.PYvSYb, div.WeS02d");
            if (sumEl) overviewSummary = clean(sumEl.innerText);

            // 6. Questions & Answers visible on Overview
            const qa = [];
            const qaBlocks = Array.from(document.querySelectorAll("div.tXNTee, div.E7nO4c, div[jslog*='question']"));
            for (const qb of qaBlocks) {
                const txt = clean(qb.innerText);
                if (txt.length > 15 && txt.includes("?")) {
                    qa.push({ raw: txt });
                }
            }

            // 7. Owner Updates / Posts visible on Overview
            const updates = [];
            const postEls = Array.from(document.querySelectorAll("div.s4ghve, div.C8TUKc, div.F7nN4b"));
            for (const pe of postEls) {
                const txt = clean(pe.innerText);
                if (txt.length >= 25 && txt.length <= 1200) {
                    updates.push({ text: txt });
                }
            }

            return {
                primary_category: primaryCategory,
                address,
                service_area: serviceArea,
                hours_schedule: schedule,
                hours_aria: hoursAria,
                website,
                profiles,
                overview_summary: overviewSummary,
                qa_raw: qa,
                updates,
            };
        }""")

        # Compute structured hours flags
        sched = data.get("hours_schedule") or {}
        sched_blob = " ".join(f"{k}: {v}" for k, v in sched.items()) + " " + (data.get("hours_aria") or "")
        is_24_7 = bool(re.search(r"open\s+24\s+hours", sched_blob, re.I))
        sat = (sched.get("Saturday") or "").lower()
        sun = (sched.get("Sunday") or "").lower()
        weekend_hours = (bool(sat) and "closed" not in sat) or (bool(sun) and "closed" not in sun)

        return {
            "primary_category": data.get("primary_category", ""),
            "address": data.get("address", ""),
            "service_area": data.get("service_area", ""),
            "website": data.get("website", ""),
            "profiles": data.get("profiles", {}),
            "overview_summary": data.get("overview_summary", ""),
            "hours": {
                "schedule": sched,
                "raw": data.get("hours_aria", ""),
                "is_24_7": is_24_7,
                "weekend_hours": weekend_hours,
            },
            "qa": data.get("qa_raw", []),
            "updates": data.get("updates", []),
        }

    async def _extract_about(self, page: Page) -> Dict[str, Any]:
        about_tab = page.locator("button[role='tab'][aria-label*='About' i], button[role='tab']:has-text('About')").first
        if await about_tab.count() == 0:
            return {"owner_description": "", "attributes": {}}

        try:
            await about_tab.click(timeout=2500)
            await asyncio.sleep(0.7)
        except Exception:
            return {"owner_description": "", "attributes": {}}

        about_data = await page.evaluate("""() => {
            const clean = (s) => (s || "").replace(/[\\ue000-\\uf8ff]/g, "").replace(/\\s+/g, " ").trim();

            // Official owner description ("From <Company Name>")
            let ownerDesc = "";
            const descEls = Array.from(document.querySelectorAll("div.PbZDve span.HlvSq, div.PYvSYb, span.HlvSq"));
            for (const el of descEls) {
                const t = clean(el.innerText);
                if (t.length > ownerDesc.length && t.length >= 20) {
                    ownerDesc = t;
                }
            }

            // Grouped GBP attributes (e.g., From the business, Service options, Payments, Accessibility)
            const attributes = {};
            const sections = Array.from(document.querySelectorAll("div.iP2t7d"));
            for (const sec of sections) {
                const h = sec.querySelector("h2");
                const cat = h ? clean(h.innerText) : "Other";
                const items = [];
                const lis = Array.from(sec.querySelectorAll("li.hpLkke, li"));
                for (const li of lis) {
                    const rawTxt = li.innerText || "";
                    // Skip negative attributes: Google uses \ue033 (prohibited icon) for "No/Not available" vs \ue5ca (checkmark)
                    if (rawTxt.includes("\\ue033")) continue;
                    const aria = (li.getAttribute("aria-label") || "").toLowerCase();
                    const span = li.querySelector("span[aria-label]") || li;
                    const sAria = (span.getAttribute("aria-label") || "").toLowerCase();
                    const text = clean(rawTxt);
                    if (!text) continue;
                    if (aria.startsWith("no ") || sAria.startsWith("no ") || aria.includes("does not") || sAria.includes("does not")) {
                        continue;
                    }
                    items.push(text);
                }
                if (items.length > 0) {
                    attributes[cat] = items;
                }
            }

            return { owner_description: ownerDesc, attributes };
        }""")
        return about_data

    async def _extract_deep_reviews(self, page: Page) -> Dict[str, Any]:
        rev_tab = page.locator("button[role='tab'][aria-label*='Reviews' i], button[role='tab']:has-text('Reviews')").first
        if await rev_tab.count() == 0:
            return {"review_topics": [], "reviews_deep": []}

        try:
            await rev_tab.click(timeout=2500)
            await asyncio.sleep(0.9)
        except Exception:
            return {"review_topics": [], "reviews_deep": []}

        # 1. Extract Review Topic Chips strictly inside main review panel (ignore top map filter bar!)
        topics = await page.evaluate("""() => {
            const clean = (s) => (s || "").replace(/[\\ue000-\\uf8ff]/g, "").replace(/\\s+/g, " ").trim();
            const main = document.querySelector("div[role='main']") || document;
            const chips = [];
            const seen = new Set();
            const btns = Array.from(main.querySelectorAll("button.y8MoVd[aria-label*='mentioned in' i], button.e2moi[aria-label*='mentioned in' i], button[role='radio'][aria-label*='mentioned in' i]"));
            for (const b of btns) {
                const aria = clean(b.getAttribute("aria-label") || "");
                const m = aria.match(/^(.+?),\\s*mentioned\\s+in\\s+(\\d+)\\s+reviews?/i);
                if (m) {
                    const topicName = m[1].trim();
                    const key = topicName.toLowerCase();
                    if (!seen.has(key)) {
                        seen.add(key);
                        chips.push({ topic: topicName, count: parseInt(m[2], 10) });
                    }
                }
            }
            return chips;
        }""")

        # 2. Scroll the VISIBLE active Reviews pane until we reach max_reviews or end of list
        prev_count = 0
        stagnant_rounds = 0
        max_scrolls = max(6, self.max_reviews // 3 + 4)
        for _ in range(max_scrolls):
            cur_count = await page.evaluate("""() => {
                document.querySelectorAll("button.w8nwRe, button[aria-label='See more']").forEach(b => {
                    try { b.click(); } catch(e) {}
                });
                const panes = Array.from(document.querySelectorAll("div.m6QErb.DxyBCb.kA9KIf.dS8AEf"))
                    .filter(el => el.offsetParent !== null && el.scrollHeight > el.clientHeight);
                const pane = panes.sort((a, b) => b.scrollHeight - a.scrollHeight)[0] || document.querySelector("div[role='main']");
                if (pane) pane.scrollTop = pane.scrollHeight;
                return document.querySelectorAll("div.jftiEf").length;
            }""")
            if cur_count >= self.max_reviews:
                break
            if cur_count == prev_count:
                stagnant_rounds += 1
                if stagnant_rounds >= 2:
                    break
            else:
                stagnant_rounds = 0
            prev_count = cur_count
            await asyncio.sleep(0.45)

        # Final expand + extraction with strict star parsing and modern div.MyEned text selector
        reviews = await page.evaluate("""(maxRevs) => {
            document.querySelectorAll("button.w8nwRe, button[aria-label='See more']").forEach(b => {
                try { b.click(); } catch(e) {}
            });
            const clean = (s) => (s || "").replace(/[\\ue000-\\uf8ff]/g, "").replace(/\\s+/g, " ").trim();
            const cards = Array.from(document.querySelectorAll("div.jftiEf")).slice(0, maxRevs);
            const out = [];
            for (const c of cards) {
                const authorEl = c.querySelector("div.d4r55");
                const author = authorEl ? clean(authorEl.innerText) : "";
                if (!author) continue;

                // Strict star rating extraction (never fake 5.0 if missing!)
                let rating = null;
                const starEl = c.querySelector("span.kvMYJc[aria-label], span[role='img'][aria-label*='star' i]");
                if (starEl) {
                    const m = (starEl.getAttribute("aria-label") || "").match(/([1-5](?:\\.\\d)?)/);
                    if (m) rating = parseFloat(m[1]);
                }

                const dateEl = c.querySelector("span.rsqaWe");
                const dateText = dateEl ? clean(dateEl.innerText) : "";

                // Modern Google Maps uses div.MyEned (contains span.wiI7fc or direct text + optional Price assessment)
                let text = "";
                const textEl = c.querySelector("div.MyEned span.wiI7fc, span.wiI7fc, div.MyEned");
                if (textEl) {
                    text = clean(textEl.innerText).replace(/\\s*More$/, "").trim();
                }

                // Clean owner response (strip "Response from the owner X ago")
                let ownerResp = "";
                const respBody = c.querySelector("div.CDe7pd div.wiI7fc, div.CDe7pd span.wiI7fc");
                if (respBody) {
                    ownerResp = clean(respBody.innerText);
                } else {
                    const respBox = c.querySelector("div.CDe7pd");
                    if (respBox) {
                        ownerResp = clean(respBox.innerText)
                            .replace(/^Response from the owner\\s+[^\\n]*?(?:ago|days?|weeks?|months?|years?)\\s*/i, "")
                            .trim();
                    }
                }

                const photoCount = c.querySelectorAll("button.Tya61d, button[style*='background-image']").length;
                const reviewId = c.getAttribute("data-review-id") || "";

                out.push({
                    review_id: reviewId,
                    author_name: author,
                    rating,
                    date_text: dateText,
                    text,
                    owner_response: ownerResp,
                    photo_count: photoCount,
                });
            }
            return out;
        }""", self.max_reviews)

        return {"review_topics": topics, "reviews_deep": reviews}

    async def enrich_one(self, item: Dict[str, Any]) -> Dict[str, Any]:
        slug = item.get("slug") or re.sub(r"[^a-z0-9]+", "-", (item.get("name") or "company").lower()).strip("-")
        url = self._normalize_url(item["maps_url"])
        page = await self.context.new_page()
        t0 = time.time()
        try:
            if HAS_STEALTH:
                await Stealth().apply_stealth_async(page)

            await page.goto(url, timeout=30000, wait_until="domcontentloaded")
            await self._dismiss_consent(page)

            try:
                await page.wait_for_selector("h1.DUwDvf, button[role='tab']", timeout=10000)
            except Exception:
                pass
            await asyncio.sleep(0.8)

            overview = await self._extract_overview(page)
            about = await self._extract_about(page)
            rev_pack = await self._extract_deep_reviews(page)

            # Prefer About description; fallback to Overview summary if About was empty
            if not about.get("owner_description") and overview.get("overview_summary"):
                about["owner_description"] = overview["overview_summary"]

            record = {
                "slug": slug,
                "name": item.get("name", ""),
                "city": item.get("city", ""),
                "state": item.get("state", ""),
                "maps_url": url,
                "enriched_at": datetime.now(timezone.utc).isoformat(),
                "elapsed_sec": round(time.time() - t0, 1),
                "primary_category": overview["primary_category"],
                "address": overview["address"],
                "service_area": overview["service_area"],
                "website": overview["website"],
                "profiles": overview["profiles"],
                "hours": overview["hours"],
                "about": about,
                "qa": overview["qa"],
                "updates": overview["updates"],
                "review_topics": rev_pack["review_topics"],
                "reviews_deep_count": len(rev_pack["reviews_deep"]),
                "reviews_deep": rev_pack["reviews_deep"],
                "error": None,
            }
            record["signals"] = compute_signals(record)
            return record

        except Exception as e:
            return {
                "slug": slug,
                "name": item.get("name", ""),
                "maps_url": url,
                "enriched_at": datetime.now(timezone.utc).isoformat(),
                "elapsed_sec": round(time.time() - t0, 1),
                "error": str(e),
            }
        finally:
            try:
                await page.close()
            except Exception:
                pass


# ---------------------------------------------------------------------------
# Input / Output Helpers (JSON or SQLite)
# ---------------------------------------------------------------------------

def load_targets(input_path: Path) -> List[Dict[str, Any]]:
    if input_path.suffix.lower() == ".json":
        raw = json.loads(input_path.read_text(encoding="utf-8"))
        items = raw if isinstance(raw, list) else raw.get("leads", [])
        targets = []
        for it in items:
            murl = it.get("mapsUrl") or it.get("maps_url") or ""
            if not murl.startswith("http"):
                continue
            targets.append({
                "slug": it.get("slug") or re.sub(r"[^a-z0-9]+", "-", (it.get("name") or "").lower()).strip("-"),
                "name": it.get("name", ""),
                "city": it.get("city", ""),
                "state": it.get("state", ""),
                "maps_url": murl,
            })
        return targets

    if input_path.suffix.lower() in (".db", ".sqlite", ".sqlite3"):
        conn = sqlite3.connect(input_path)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT name, city, state, maps_url FROM companies WHERE coalesce(maps_url, '') LIKE 'http%' ORDER BY id"
        ).fetchall()
        conn.close()
        return [
            {
                "slug": re.sub(r"[^a-z0-9]+", "-", (r["name"] or "").lower()).strip("-"),
                "name": r["name"],
                "city": r["city"] or "",
                "state": r["state"] or "",
                "maps_url": r["maps_url"],
            }
            for r in rows
        ]

    raise ValueError(f"Unsupported input format: {input_path}")


async def run_pipeline(args):
    input_path = Path(args.input).resolve()
    output_path = Path(args.output).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    targets = load_targets(input_path)
    if args.slug:
        wanted = {s.strip() for s in args.slug.split(",") if s.strip()}
        targets = [t for t in targets if t["slug"] in wanted]

    # Load existing results when resuming
    existing: Dict[str, Dict[str, Any]] = {}
    if args.resume and output_path.exists():
        try:
            prev = json.loads(output_path.read_text(encoding="utf-8"))
            if isinstance(prev, list):
                for rec in prev:
                    if rec.get("slug") and not rec.get("error"):
                        existing[rec["slug"]] = rec
        except Exception:
            pass

    pending = [t for t in targets if t["slug"] not in existing]
    if args.limit and args.limit > 0:
        pending = pending[: args.limit]

    print(
        f"[gmaps_deep_enricher] Targets: {len(targets)} | Already done: {len(existing)} | "
        f"Running now: {len(pending)} (max_reviews={args.max_reviews})"
    )
    if not pending:
        print("[gmaps_deep_enricher] Nothing to process.")
        return

    enricher = GMapsDeepEnricher(headless=not args.headed, max_reviews=args.max_reviews)
    await enricher.start()
    results_map = dict(existing)
    try:
        for idx, item in enumerate(pending, 1):
            rec = await enricher.enrich_one(item)
            results_map[rec["slug"]] = rec

            # Save incrementally after every contractor
            ordered = [results_map[t["slug"]] for t in targets if t["slug"] in results_map]
            output_path.write_text(json.dumps(ordered, ensure_ascii=False, indent=2), encoding="utf-8")

            if rec.get("error"):
                print(f"  [{idx}/{len(pending)}] ERR {rec['slug']}: {rec['error']}")
            else:
                sigs = rec.get("signals", {})
                active_sigs = [k for k, v in sigs.items() if isinstance(v, dict) and v.get("enabled")]
                attrs_cnt = sum(len(v) for v in (rec.get("about", {}).get("attributes") or {}).values())
                profs = list((rec.get("profiles") or {}).keys())
                print(
                    f"  [{idx}/{len(pending)}] OK  {rec['slug']} ({rec['elapsed_sec']}s) | "
                    f"cat='{rec['primary_category']}' | hrs={len(rec['hours']['schedule'])}d "
                    f"(24/7={rec['hours']['is_24_7']}) | about_attrs={attrs_cnt} | "
                    f"desc={len(rec['about']['owner_description'])}ch | topics={len(rec['review_topics'])} | "
                    f"revs={rec['reviews_deep_count']} | profiles={profs} | signals={active_sigs}"
                )

            if idx < len(pending):
                await asyncio.sleep(random.uniform(args.delay_min, args.delay_max))
    finally:
        await enricher.close()

    print(f"\n[gmaps_deep_enricher] Saved {len(results_map)} enriched records -> {output_path}")


def main():
    parser = argparse.ArgumentParser(description="gmaps_deep_enricher — Pass-2 Deep Google Maps Enricher")
    parser.add_argument("--input", default="site_data/leads_150.json", help="Input JSON or SQLite DB path")
    parser.add_argument("--output", default="site_data/enriched_deep.json", help="Output JSON path")
    parser.add_argument("--limit", type=int, default=0, help="Max companies to process in this run (0 = all)")
    parser.add_argument("--slug", default="", help="Comma-separated slug(s) to enrich")
    parser.add_argument("--resume", action="store_true", help="Skip slugs already present in output JSON")
    parser.add_argument("--max-reviews", type=int, default=30, help="Target number of reviews to extract per company")
    parser.add_argument("--delay-min", type=float, default=1.0, help="Min polite delay between profiles (sec)")
    parser.add_argument("--delay-max", type=float, default=2.2, help="Max polite delay between profiles (sec)")
    parser.add_argument("--headed", action="store_true", help="Run Chromium visibly (non-headless)")
    args = parser.parse_args()
    asyncio.run(run_pipeline(args))


if __name__ == "__main__":
    main()
