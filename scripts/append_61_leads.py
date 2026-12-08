#!/usr/bin/env python3
"""
Appends the 61 remaining unused pure Asphalt/Sealcoating leads from
data/asphalt_contractors.db into site_data/leads_150.json WITHOUT altering any
of the existing 150 leads or their slugs.

Also downloads and optimizes strictly review-linked photos (`review_id IS NOT NULL`)
for the 61 new leads from their Google CDN URLs stored in the DB, saves them under
`site_data/photos/<slug>/`, writes `site_data/batch2_61_slugs.json`, and updates
`/Users/workpc/Documents/Zonus creative studio/src/asphalt-slugs.json`.
"""

import hashlib
import io
import json
import re
import sqlite3
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_asphalt_data as bad  # noqa: E402

DB_PATH = ROOT / "data" / "asphalt_contractors.db"
LEADS_FILE = ROOT / "site_data" / "leads_150.json"
BATCH2_SLUGS_FILE = ROOT / "site_data" / "batch2_61_slugs.json"
OUT_PHOTOS_DIR = ROOT / "site_data" / "photos"
ZONUS_SLUGS_FILE = Path("/Users/workpc/Documents/Zonus creative studio/src/asphalt-slugs.json")


def upgrade_google_photo_url(url: str) -> str:
    """Upgrade Google thumbnail sizes (=w300-h225-p-k-no) to crisp =w1000."""
    if not url:
        return ""
    if "=w" in url:
        return re.sub(r"=w\d+-h\d+[^&]*$", "=w1000", url)
    if "=s" in url:
        return re.sub(r"=s\d+[^&]*$", "=w1000", url)
    return url


def download_and_optimize_one(url: str, out_path: Path) -> Optional[str]:
    """Download a single review photo, verify >= 220x160, save JPEG <= 900px, return MD5 or None."""
    for try_url in (upgrade_google_photo_url(url), url):
        try:
            req = urllib.request.Request(
                try_url,
                headers={
                    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
                    "Referer": "https://www.google.com/",
                },
            )
            with urllib.request.urlopen(req, timeout=12) as resp:
                raw = resp.read()
            if len(raw) < 2500:
                continue
            md5 = hashlib.md5(raw).hexdigest()
            with Image.open(io.BytesIO(raw)) as im:
                im = ImageOps.exif_transpose(im)
                w, h = im.size
                if w < 220 or h < 160:
                    continue
                if im.mode != "RGB":
                    im = im.convert("RGB")
                max_side = 900
                if max(w, h) > max_side:
                    im.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
                out_path.parent.mkdir(parents=True, exist_ok=True)
                im.save(out_path, format="JPEG", quality=72, optimize=True, progressive=True)
            return md5
        except Exception:
            continue
    return None


def fetch_review_photos_for_company(
    slug: str,
    reviews: List[Dict[str, Any]],
    db_photos_by_rev: Dict[str, List[str]],
) -> int:
    """Download up to 3 distinct review-linked photos per review (strictly matching review_id)."""
    dest_dir = OUT_PHOTOS_DIR / slug
    tasks: List[Tuple[Dict[str, Any], str]] = []

    for r in reviews:
        rid = str(r.get("reviewId") or "")
        if not rid or rid not in db_photos_by_rev:
            continue
        # Deduplicate raw URLs per review first (same URL often appears twice in DB)
        seen_urls = set()
        urls = []
        for u in db_photos_by_rev[rid]:
            base = u.split("=")[0]
            if base in seen_urls or "avatar" in u.lower():
                continue
            seen_urls.add(base)
            urls.append(u)
            if len(urls) >= 3:
                break
        for u in urls:
            tasks.append((r, u))

    if not tasks:
        return 0

    seen_md5 = set()
    saved = 0
    with ThreadPoolExecutor(max_workers=6) as ex:
        fut_map = {}
        for idx_t, (rev_obj, url) in enumerate(tasks):
            tmp_path = dest_dir / f"tmp_{rev_obj['idx']}_{idx_t}.jpg"
            fut_map[ex.submit(download_and_optimize_one, url, tmp_path)] = (rev_obj, tmp_path)

        # Process in deterministic order
        results = []
        for fut in as_completed(fut_map):
            rev_obj, tmp_path = fut_map[fut]
            md5 = fut.result()
            results.append((rev_obj["idx"], tmp_path.name, rev_obj, tmp_path, md5))
        results.sort(key=lambda x: (x[0], x[1]))

        for _ridx, _tname, rev_obj, tmp_path, md5 in results:
            if not md5 or md5 in seen_md5 or len(rev_obj["photos"]) >= 3:
                if tmp_path.exists():
                    tmp_path.unlink(missing_ok=True)
                continue
            final_name = f"r{rev_obj['idx']}_p{len(rev_obj['photos']) + 1}.jpg"
            final_path = dest_dir / final_name
            tmp_path.replace(final_path)
            seen_md5.add(md5)
            rev_obj["photos"].append(f"/photos/{slug}/{final_name}")
            saved += 1

    return saved


def main():
    existing_leads = json.loads(LEADS_FILE.read_text(encoding="utf-8"))
    # Keep first 150 untouched (idempotent if re-run!)
    base_150 = [l for l in existing_leads if l.get("batch", 1) == 1]
    if len(base_150) > 150:
        base_150 = base_150[:150]
    for l in base_150:
        l["batch"] = 1

    used_phones = {re.sub(r"\D", "", l.get("phoneE164") or l.get("phone") or "")[-10:] for l in base_150}
    used_names = {l["name"].strip().lower() for l in base_150}

    # Build complete taken_slugs set across ALL zonus.co projects + existing 150
    taken_slugs = set(bad.RESERVED_SLUGS)
    taken_slugs.update(l["slug"] for l in base_150)
    for fn in ["septic-slugs.json", "fencing-slugs.json", "tree-slugs.json"]:
        p = bad.ZONUS_SRC_DIR / fn
        if p.exists():
            taken_slugs.update(json.loads(p.read_text(encoding="utf-8")))
    taken_slugs.update({
        "barton", "spicola", "collins", "griffin", "weinberg", "canter", "kurtzman",
        "farnell", "rayburn", "kottkamp", "green", "kieffer", "stein", "mcmullan",
        "eckhardt", "patterson", "gibson", "rusch", "sarahan", "raines", "cipolla",
        "boomer", "lober", "goyette", "javore", "daria", "ruslan", "askar", "ainura", "natalia", "anna",
    })

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    rows = cur.execute("""
        SELECT * FROM companies
        WHERE is_qualified = 1 AND phone IS NOT NULL AND trim(phone) != ''
        ORDER BY id ASC
    """).fetchall()

    new_rows = []
    for r in rows:
        ph = re.sub(r"\D", "", r["phone"] or "")[-10:]
        if (ph and ph in used_phones) or (r["name"].strip().lower() in used_names):
            continue
        new_rows.append(r)

    print(f"Base leads preserved: {len(base_150)} | New unused pure leads to build: {len(new_rows)}")

    ws_labels = {
        "no_website": ("No website listed on Google Maps", "Нет сайта в Google Maps"),
        "broken": ("Current website link fails to open", "Текущий сайт не открывается"),
        "facebook": ("Uses Facebook page instead of website", "Только Facebook вместо сайта"),
        "aggregator": ("Listed on directory instead of own site", "Только каталог вместо своего сайта"),
    }

    batch2_leads: List[Dict[str, Any]] = []
    batch2_slugs: List[str] = []
    total_photos_saved = 0
    companies_with_photos = 0
    companies_with_owner = 0

    for offset, c in enumerate(new_rows):
        idx = len(base_150) + offset
        name = c["name"].strip()
        city = (c["city"] or "").strip()
        state = (c["state"] or "").strip().upper()
        slug = bad.make_slug(name, city, state, taken_slugs)
        e164_phone, pretty_phone = bad.clean_phone_e164(c["phone"])
        tz_info = bad.get_timezone_info(state)

        raw_revs = cur.execute(
            "SELECT * FROM reviews WHERE company_id = ? ORDER BY rating DESC, id ASC",
            (c["id"],),
        ).fetchall()

        cleaned_revs = []
        seen_rev_ids = set()
        for r in raw_revs:
            rid = r["review_id"] or f"rev_{r['id']}"
            if rid in seen_rev_ids:
                continue
            seen_rev_ids.add(rid)
            txt = bad.clean_review_text(r["review_text"] or "")
            if len(txt) < 15:
                continue
            cleaned_revs.append({
                "idx": len(cleaned_revs) + 1,
                "reviewId": rid,
                "author": (r["author_name"] or "Customer").strip(),
                "rating": float(r["rating"] or 5.0),
                "date": (r["date_text"] or "").strip(),
                "text": txt,
                "summaryRu": bad.build_ru_review_summary(txt),
                "photos": [],
            })

        # Fetch review-linked photo URLs strictly matching review_id
        photo_rows = cur.execute(
            "SELECT review_id, photo_url FROM photos WHERE company_id = ? AND review_id IS NOT NULL AND trim(coalesce(photo_url,'')) != ''",
            (c["id"],),
        ).fetchall()
        db_photos_by_rev: Dict[str, List[str]] = {}
        for pr in photo_rows:
            db_photos_by_rev.setdefault(str(pr["review_id"]), []).append(pr["photo_url"])

        saved_cnt = fetch_review_photos_for_company(slug, cleaned_revs, db_photos_by_rev)
        total_photos_saved += saved_cnt
        if saved_cnt > 0:
            companies_with_photos += 1

        cleaned_revs.sort(key=lambda r: (-(1 if r["photos"] else 0), -r["rating"], -min(len(r["text"]), 350)))
        display_reviews = cleaned_revs[:6]

        owner_name = bad.extract_owner_or_lead(cleaned_revs, name)
        if owner_name:
            companies_with_owner += 1

        services = bad.extract_services(name, cleaned_revs)
        equipment = bad.extract_equipment_no_photos(name, cleaned_revs, services)
        pains, advantages, offer = bad.extract_pains_and_advantages(
            name, city, state, float(c["rating"] or 5.0), int(c["reviews_count"] or len(cleaned_revs)),
            owner_name, services, cleaned_revs
        )

        ws = c["website_status_type"] or "no_website"
        ws_en, ws_ru = ws_labels.get(ws, ("Needs mobile showcase", "Нужен мобильный сайт"))

        lead_obj = {
            "id": idx + 1,
            "dbId": c["id"],
            "batch": 2,
            "manager": "batch2",
            "slug": slug,
            "name": name,
            "spokenName": bad.make_spoken_name(name),
            "city": city,
            "state": state,
            "stateRu": bad.STATE_NAMES_RU.get(state, state),
            "address": (c["address"] or f"{city}, {state}").strip(),
            "phone": pretty_phone,
            "phoneE164": e164_phone,
            "rating": round(float(c["rating"] or 5.0), 1),
            "reviewCount": int(c["reviews_count"] or len(cleaned_revs)),
            "mapsUrl": (c["maps_url"] or "").strip(),
            "website": (c["website"] or "").strip(),
            "websiteStatus": ws,
            "websiteIssueEn": ws_en,
            "websiteIssueRu": ws_ru,
            "estimatedAvgTicket": float(c["estimated_avg_ticket"] or 3500),
            "ownerName": owner_name,
            "timezone": tz_info["tz"],
            "tzRank": tz_info["tzRank"],
            "tzIana": tz_info["iana"],
            "tzOffset": tz_info["utcOffset"],
            "palette": bad.PALETTES[idx % len(bad.PALETTES)],
            "offer": offer,
            "services": services,
            "equipment": equipment,
            "pains": pains,
            "advantages": advantages,
            "reviews": display_reviews,
            "reviewPhotosCount": saved_cnt,
            "zonusUrl": f"https://zonus.co/{slug}",
            "zonusRuUrl": f"https://zonus.co/{slug}/ru",
        }
        batch2_leads.append(lead_obj)
        batch2_slugs.append(slug)
        if (offset + 1) % 10 == 0 or offset + 1 == len(new_rows):
            print(f"  Processed {offset + 1}/{len(new_rows)} (photos saved so far: {total_photos_saved})", flush=True)

    conn.close()

    all_leads = base_150 + batch2_leads
    LEADS_FILE.write_text(json.dumps(all_leads, ensure_ascii=False, indent=2), encoding="utf-8")
    BATCH2_SLUGS_FILE.write_text(json.dumps(batch2_slugs, ensure_ascii=False, indent=2), encoding="utf-8")

    # Update zonus.co asphalt-slugs.json with all 211 slugs
    all_slugs = [l["slug"] for l in all_leads]
    assert len(all_slugs) == len(set(all_slugs)), "Duplicate slug detected!"
    ZONUS_SLUGS_FILE.write_text(json.dumps(all_slugs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(
        f"\nSUCCESS: {len(all_leads)} total leads ({len(base_150)} batch1 + {len(batch2_leads)} batch2)!\n"
        f"  Batch 2 stats: {companies_with_photos}/{len(batch2_leads)} with review photos ({total_photos_saved} optimized JPEGs), "
        f"{companies_with_owner}/{len(batch2_leads)} with extracted owner names.\n"
        f"  Updated {ZONUS_SLUGS_FILE} -> {len(all_slugs)} slugs."
    )


if __name__ == "__main__":
    main()
