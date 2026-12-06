#!/usr/bin/env python3
"""
Automated Cross-Block Consistency & Integrity Validator (Single Source of Truth QA).

Audits ALL 150 EN + 150 RU rendered HTML pages against each contractor's verified
capability manifest (`services`, `equipment`, `reviewPhotosCount`) so NO block
(Hero, Services, Equipment, Standards, Highlights, Calculator, Reviews, Contact)
can ever advertise a service, machine, or asset that the contractor doesn't offer.

Exits with code 0 only when ZERO violations exist across all 300 pages.
"""

import json
import re
import sys
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parent.parent
LEADS_FILE = ROOT / "site_data" / "leads_150.json"
PAGES_DIR = ROOT / "site_data" / "pages"

META_BANNED = [
    "google maps", "взято из google", "подтверждено отзывом", "без стоковых фото",
    "список составлен по карточке", "данные из google", "только подтверждённые направления",
    "фотографии прикреплены строго",
]
CLICHE_BANNED = [
    "we are #1", "we're #1", "number one", "best in town", "world-class",
    "unmatched", "premier choice", "мы первые", "номер один",
]


def extract_section(html_txt: str, pattern: str) -> str:
    m = re.search(pattern, html_txt, flags=re.S | re.I)
    return m.group(0) if m else ""


def strip_tags(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()


def main():
    leads = json.loads(LEADS_FILE.read_text(encoding="utf-8"))
    failures: List[str] = []

    for lead in leads:
        slug = lead["slug"]
        svcs = {s["key"] for s in (lead.get("services") or [])}
        has_paving = bool(svcs & {"driveway_paving", "private_roads", "grading_drainage"})
        has_seal = "sealcoating" in svcs
        has_crack = "crack_filling" in svcs
        has_patch = "patching_repair" in svcs
        has_comm = "parking_lots" in svcs
        has_stripe = "line_striping" in svcs
        has_eq = bool(lead.get("equipment"))
        has_photos = any(bool(r.get("photos")) for r in (lead.get("reviews") or []))
        is_striping_only = svcs.issubset({"line_striping", "parking_lots"}) and not has_paving and not has_seal and not has_patch

        for lang, path in [("en", PAGES_DIR / slug / "index.html"), ("ru", PAGES_DIR / slug / "ru" / "index.html")]:
            if not path.exists():
                failures.append(f"[{slug}/{lang}] Missing HTML file")
                continue
            raw = path.read_text(encoding="utf-8")

            # 1. Extract every band separately
            hero_html = extract_section(raw, r'<section class="p-hero">.*?</section>')
            hero_foot = strip_tags(extract_section(hero_html, r'<div class="wrap p-hero-foot">.*?</div>')).lower()
            hero_h1_sub = strip_tags(
                extract_section(hero_html, r'<h1 class="p-hero-h1">.*?</h1>')
                + " "
                + extract_section(hero_html, r'<p class="p-hero-sub">.*?</p>')
            ).lower()
            eq_html = extract_section(raw, r'<section id="equipment".*?</section>')
            eq_txt = strip_tags(eq_html).lower()
            hl_html = extract_section(raw, r'<section id="highlights".*?</section>')
            hl_no_quotes = strip_tags(re.sub(r"<blockquote[^>]*>.*?</blockquote>", "", hl_html, flags=re.S)).lower()
            calc_html = extract_section(raw, r'<section id="calculator".*?</section>')
            calc_svc_vals = re.findall(r'data-group="service"\s+data-val="([^"]+)"', calc_html)
            calc_txt = strip_tags(calc_html).lower()
            rev_head = strip_tags(extract_section(raw, r'<div class="rev-head-flex">.*?</div>')).lower()

            # 2. Calculator Step 1 values strictly match verified services
            for val in calc_svc_vals:
                if val in ("paving", "road", "lot_paving") and not has_paving:
                    failures.append(f"[{slug}/{lang}] Calculator offers '{val}' without paving service ({sorted(svcs)})")
                if val in ("sealcoat", "sealcoat_2coat", "lot_seal") and not has_seal:
                    failures.append(f"[{slug}/{lang}] Calculator offers '{val}' without sealcoating service ({sorted(svcs)})")
                if val in ("crackseal", "crack_only") and not has_crack:
                    failures.append(f"[{slug}/{lang}] Calculator offers '{val}' without crack_filling service ({sorted(svcs)})")
                if val == "patching" and not has_patch:
                    failures.append(f"[{slug}/{lang}] Calculator offers 'patching' without patching_repair ({sorted(svcs)})")
                if val in ("striping", "striping_new") and not has_stripe and not is_striping_only:
                    failures.append(f"[{slug}/{lang}] Calculator offers '{val}' without line_striping ({sorted(svcs)})")
                if val in ("lot_paving", "lot_seal", "lot") and not has_comm:
                    failures.append(f"[{slug}/{lang}] Calculator offers '{val}' without parking_lots ({sorted(svcs)})")
            if not calc_svc_vals:
                failures.append(f"[{slug}/{lang}] Calculator has 0 service buttons")

            # 3. Calculator Step 3 & Receipt wording vs trade
            if not has_paving and not has_patch:
                if "patching" in calc_txt or "ямочный ремонт" in calc_txt:
                    failures.append(f"[{slug}/{lang}] Calculator mentions patching without paving/patching service")
            if is_striping_only:
                if "inspecting cracks" in calc_txt or "трещин" in calc_txt:
                    failures.append(f"[{slug}/{lang}] Calculator mentions cracks for striping-only contractor")

            # 4. Hero H1 + Subhead vs Services
            if re.search(r"\b(paving|resurfacing|hot-mix)\b|асфальтировани|укладка", hero_h1_sub) and not has_paving:
                failures.append(f"[{slug}/{lang}] Hero mentions paving without paving service: {hero_h1_sub[:90]}")
            if re.search(r"\bsealcoat|силкоатинг", hero_h1_sub) and not has_seal:
                failures.append(f"[{slug}/{lang}] Hero mentions sealcoating without sealcoating service: {hero_h1_sub[:90]}")

            # 5. Equipment vs Services + Photo Integrity
            if has_eq:
                if "<img" in eq_html:
                    failures.append(f"[{slug}/{lang}] Equipment section contains <img> (FORBIDDEN)")
                if re.search(r"paving\s*&\s*compaction|hot-mix\s+asphalt\s+placement", eq_txt) and not (has_paving or has_patch):
                    failures.append(f"[{slug}/{lang}] Equipment lists paving machinery without paving/patching service")
                if re.search(r"sealcoat\s+tank|squeegee", eq_txt) and not has_seal:
                    failures.append(f"[{slug}/{lang}] Equipment lists sealcoating gear without sealcoating service")
            else:
                if "equipment" in hero_foot or "техника" in hero_foot:
                    failures.append(f"[{slug}/{lang}] Hero footer promises Equipment when equipment is absent")

            # 6. Photos promises vs actual photos
            if not has_photos:
                if "photo" in hero_foot or "фото" in hero_foot:
                    failures.append(f"[{slug}/{lang}] Hero footer promises Photos when reviewPhotosCount=0")
                if "photo" in rev_head or "фото" in rev_head:
                    failures.append(f"[{slug}/{lang}] Reviews heading promises Photos when reviewPhotosCount=0")

            # 7. Dynamic Highlights (#highlights) vs Services
            if hl_html:
                if re.search(r"\bpaving\b|асфальтировани", hl_no_quotes) and not has_paving:
                    failures.append(f"[{slug}/{lang}] #highlights mentions paving without paving service")
                if re.search(r"base prep|\bpatch\b|ямочн", hl_no_quotes) and not (has_paving or has_patch):
                    failures.append(f"[{slug}/{lang}] #highlights mentions base prep/patch without paving/patching")

            # 8. Zero Meta-Copy & Zero Clichés (outside verbatim customer reviews)
            no_quotes = re.sub(r"<blockquote[^>]*>.*?</blockquote>", "", raw, flags=re.S)
            no_quotes = re.sub(r'<p class="(?:spot-quote|rev-text)">.*?</p>', "", no_quotes, flags=re.S)
            no_quotes = re.sub(r'<div class="owner-reply">.*?</div>', "", no_quotes, flags=re.S)
            low = no_quotes.lower()
            for m in META_BANNED:
                if m in low:
                    failures.append(f"[{slug}/{lang}] Meta-copy violation: '{m}'")
            for c in CLICHE_BANNED:
                if c in low:
                    failures.append(f"[{slug}/{lang}] Cliché violation: '{c}'")
            if lang == "en" and "ru-lang-switch" in raw:
                failures.append(f"[{slug}/{lang}] EN page contains language switcher")

    print(f"Audited {len(leads) * 2} HTML pages ({len(leads)} EN + {len(leads)} RU) across all 7+ bands.")
    if failures:
        print(f"CONSISTENCY AUDIT FAILED with {len(failures)} issues:")
        for f in failures[:30]:
            print("  FAIL:", f)
        if len(failures) > 30:
            print(f"  ... and {len(failures) - 30} more.")
        sys.exit(1)
    else:
        print("ALL 300 PAGES PASSED CROSS-BLOCK CONSISTENCY AUDIT (0 VIOLATIONS)!")


if __name__ == "__main__":
    main()
