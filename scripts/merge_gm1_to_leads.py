#!/usr/bin/env python3
"""
Merges GM1 Pass-2 Deep Google Maps Enrichment (site_data/gm1_enriched.json +
optional site_data/gm1_extra20.json) into site_data/leads_150.json.

Produces strictly evidence-backed, Zero-Fabrication, Zero-Meta-Copy dynamic
modules and enriched review pools for render_pages.py:
  - Preserves all existing 150 slugs, dialer assignments, and review-linked photos
  - Filters out <4★ and negative/defensive reviews & owner replies
  - Deduplicates reviewer quotes strictly across Hero, Standards, Dynamic Modules,
    Spotlight, Subgrid Reviews, and Expandable More Reviews
  - Builds compact 7-day Hours summary + weekly table rows
  - Builds verified Identity Badges, Accepted Payments, Social Profiles,
    Craft Topic Chips (EN + RU), and Dynamic Operational Modules (only enabled
    when backed by real GM1 signals)
"""

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
LEADS_FILE = ROOT / "site_data" / "leads_150.json"
GM1_FILES = [
    ROOT / "site_data" / "gm1_enriched.json",
    ROOT / "site_data" / "gm1_extra20.json",
]

DAYS_EN = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DAY_SHORT_EN = {"Monday": "Mon", "Tuesday": "Tue", "Wednesday": "Wed", "Thursday": "Thu", "Friday": "Fri", "Saturday": "Sat", "Sunday": "Sun"}
DAY_SHORT_RU = {"Monday": "Пн", "Tuesday": "Вт", "Wednesday": "Ср", "Thursday": "Чт", "Friday": "Пт", "Saturday": "Сб", "Sunday": "Вс"}
DAY_FULL_RU = {"Monday": "Понедельник", "Tuesday": "Вторник", "Wednesday": "Среда", "Thursday": "Четверг", "Friday": "Пятница", "Saturday": "Суббота", "Sunday": "Воскресенье"}

NEGATIVE_REVIEW_RE = re.compile(
    r"\b(buyer beware|do not hire|don't hire|zero stars|one star|1 star|not recommend|"
    r"would not recommend|wouldn't recommend|very disappointed|extremely dissatisfied|"
    r"disappointed with the quality|fell well short|stiffed us|overpriced for the job|"
    r"warn others|runs away from his problems|never showed up|did not show up|horrible|"
    r"terrible|worst|scam|rip[- ]?off|fraud|unprofessional|ghosted|waste of money|"
    r"cracks started appearing|completely failing)\b",
    re.I,
)

NEGATIVE_OWNER_RESP_RE = re.compile(
    r"\b(misleading|fact check|apologize for the issues|sincerely apologize|sorry to hear|"
    r"never worked for you|no record of|false|defam|lawyer|legal|dispute|unfortunate|"
    r"not our customer|wrong company|never hired us|harass)\b",
    re.I,
)

NOISE_TOPICS = {
    "couple", "projects", "project", "company", "paving company", "asphalt company",
    "contractors", "contractor", "business", "experience", "service", "services",
    "job", "jobs", "work", "guys", "team", "lot", "year", "years", "time", "day",
    "days", "home", "house", "money", "people", "owner", "man", "men", "area",
    "neighbors", "neighbor", "street", "road", "place", "way", "thing", "things",
    "process", "end", "start", "bit", "spot", "spots", "week", "weeks", "month",
    "months", "morning", "today", "tomorrow", "son", "wife", "husband", "dad",
    "family", "friend", "friends", "review", "reviews", "stars", "star", "call",
    "phone", "email", "quote", "quotes", "bid", "bids",
}

TOPIC_RU_MAP = {
    "driveway paving": "Асфальтирование заездов",
    "driveway sealing": "Силкоатинг заездов",
    "driveway extension": "Расширение заездов",
    "road paving": "Асфальтирование дорог",
    "parking lot": "Коммерческие парковки",
    "parking lots": "Коммерческие парковки",
    "parking lot striping": "Разметка парковок",
    "line striping": "Парковочная разметка",
    "striping": "Разметка парковок",
    "sealcoating": "Силкоатинг",
    "seal coat": "Силкоатинг",
    "seal coating": "Силкоатинг",
    "crack filling": "Заливка трещин",
    "crack sealing": "Герметизация трещин",
    "cracks": "Ремонт трещин",
    "patching": "Ямочный ремонт",
    "potholes": "Ремонт выбоин",
    "resurfacing": "Обновление покрытия",
    "repaving": "Перекладка асфальта",
    "thick asphalt": "Толстый слой асфальта",
    "blacktop": "Асфальтовое покрытие",
    "asphalt": "Асфальтирование",
    "fair pricing": "Честная смета",
    "fair price": "Честная цена",
    "reasonable price": "Разумная цена",
    "reasonable pricing": "Разумная смета",
    "great price": "Выгодная цена",
    "competitive price": "Конкурентная цена",
    "pricing": "Прозрачные цены",
    "price": "Прозрачная цена",
    "punctuality": "Пунктуальность",
    "timely manner": "Точно в срок",
    "on time": "Приезд вовремя",
    "communication": "Связь на всех этапах",
    "responsive": "Быстрый отклик",
    "attention to detail": "Внимание к деталям",
    "clean up": "Чистая уборка участка",
    "cleanup": "Чистая уборка участка",
    "clean": "Аккуратная работа",
    "neat": "Аккуратные кромки",
    "edges": "Ровные кромки",
    "edging": "Обработка кромок",
    "prep work": "Тщательная подготовка",
    "drainage": "Отвод воды и уклоны",
    "grading": "Планировка уклона",
    "slope": "Правильный уклон",
    "quality work": "Высокое качество",
    "quality of work": "Качество покрытия",
    "workmanship": "Культура работ",
    "courteous staff": "Вежливая бригада",
    "helpful crew": "Внимательная бригада",
    "efficient team": "Слаженная бригада",
    "professional crew": "Опытная бригада",
    "customer satisfaction": "Контроль результата",
    "customer service": "Сервис для клиентов",
    "follow up": "Обратная связь",
    "estimate": "Быстрый расчёт",
    "estimates": "Понятные сметы",
    "apron": "Примыкания к гаражу",
    "curb": "Бордюры и кромки",
    "gravel": "Подготовка щебня",
    "chip seal": "Поверхностная обработка",
    "tennis court": "Спортивные площадки",
    "basketball court": "Спортивные площадки",
}

PAYMENT_RU_MAP = {
    "credit cards": "Банковские карты",
    "debit cards": "Дебетовые карты",
    "checks": "Чеки",
    "cash": "Наличные",
    "cash-only": "Только наличные",
    "nfc mobile payments": "Бесконтактная оплата (NFC)",
    "google pay": "Google Pay",
    "apple pay": "Apple Pay",
    "american express": "American Express",
    "mastercard": "Mastercard",
    "visa": "Visa",
    "discover": "Discover",
}

PAIN_KEYWORDS = {
    "clean_edges": ["clean", "neat", "mess", "overspray", "edge", "edges", "spotless", "careful", "cleanup", "clean up", "tidy", "concrete", "brick", "lawn", "grass", "tape", "residue"],
    "transparent_pricing": ["fair price", "reasonable", "honest", "quote", "estimate", "budget", "affordable", "transparent", "price", "priced", "value", "cost", "no hidden"],
    "punctual_comm": ["on time", "punctual", "responsive", "communicat", "when promised", "prompt", "fast", "within the hour", "same day", "quick", "timely", "schedule", "kept me informed"],
    "prep_durability": ["detail", "attention to detail", "prep", "thick", "quality", "smooth", "lasting", "held up", "years", "brand new", "durable", "thorough", "care about"],
    "drainage_grade": ["drainage", "grade", "grading", "slope", "runoff", "water", "pitch", "level", "smooth transition", "incline", "steep", "base"],
    "commercial_hoa": ["parking lot", "hoa", "community", "commercial", "business", "church", "association", "repeat", "again", "tenants", "minimal disruption", "property manager"],
    "accountability": ["family", "owner", "personally", "stood behind", "stand behind", "came back", "follow up", "fixed", "proud", "pride", "care", "respectful", "courteous", "polite"],
}


def clean_owner_response(raw: str) -> str:
    if not raw:
        return ""
    s = re.sub(r"\s+", " ", raw).strip()
    # Strip GM1 prefix artifacts like "ago ", "2 months ago ", "a year ago "
    s = re.sub(
        r"^(?:Response from the owner\s*)?(?:(?:\d+|a|an)\s+(?:second|minute|hour|day|week|month|year)s?\s+)?ago\s*",
        "",
        s,
        flags=re.I,
    ).strip()
    # Remove trailing "... More" or contact spam
    s = re.sub(r"\s*(?:…|\.\.\.)\s*More$", "", s, flags=re.I).strip()
    if len(s) < 22 or NEGATIVE_OWNER_RESP_RE.search(s):
        return ""
    if len(s) > 260:
        s = s[:255].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return s


def is_clean_positive_review(text: str, rating: Optional[float] = 5.0) -> bool:
    if rating is not None and rating < 4.0:
        return False
    if not text or len(text.strip()) < 35:
        return False
    if NEGATIVE_REVIEW_RE.search(text):
        return False
    return True


def format_hours_value_ru(val: str) -> str:
    v = (val or "").strip()
    if not v:
        return ""
    vl = v.lower()
    if "closed" in vl:
        return "Выходной"
    if "open 24" in vl or "24 hours" in vl:
        return "Круглосуточно"
    return v.replace("am", "AM").replace("pm", "PM")


def build_hours_pack(hours_raw: Dict[str, Any]) -> Dict[str, Any]:
    sched = (hours_raw or {}).get("schedule") or {}
    is_247 = bool((hours_raw or {}).get("is_24_7"))
    weekend = bool((hours_raw or {}).get("weekend_hours"))

    rows = []
    for d in DAYS_EN:
        val = (sched.get(d) or "").strip()
        if val:
            rows.append({
                "dayEn": d,
                "shortEn": DAY_SHORT_EN[d],
                "dayRu": DAY_FULL_RU[d],
                "shortRu": DAY_SHORT_RU[d],
                "hoursEn": val,
                "hoursRu": format_hours_value_ru(val),
                "isClosed": "closed" in val.lower(),
            })

    if not rows:
        return {
            "hasSchedule": False,
            "is247": is_247,
            "weekendHours": weekend,
            "summaryEn": "Open 24/7" if is_247 else "",
            "summaryRu": "Круглосуточно 24/7" if is_247 else "",
            "rows": [],
        }

    if is_247:
        summary_en = "Open 24 Hours · 7 Days a Week"
        summary_ru = "Круглосуточно · без выходных (24/7)"
    else:
        open_rows = [r for r in rows if not r["isClosed"]]
        if not open_rows:
            summary_en = ""
            summary_ru = ""
        else:
            unique_hrs = list(dict.fromkeys(r["hoursEn"] for r in open_rows))
            if len(open_rows) == 7 and len(unique_hrs) == 1:
                summary_en = f"Daily: {unique_hrs[0]}"
                summary_ru = f"Ежедневно: {format_hours_value_ru(unique_hrs[0])}"
            elif len(open_rows) == 6 and rows[6]["isClosed"] and len(unique_hrs) == 1:
                summary_en = f"Mon–Sat: {unique_hrs[0]}"
                summary_ru = f"Пн–Сб: {format_hours_value_ru(unique_hrs[0])}"
            elif len(open_rows) == 5 and rows[5]["isClosed"] and rows[6]["isClosed"] and len(unique_hrs) == 1:
                summary_en = f"Mon–Fri: {unique_hrs[0]}"
                summary_ru = f"Пн–Пт: {format_hours_value_ru(unique_hrs[0])}"
            else:
                # Build compact first-open..last-open summary
                first_r, last_r = open_rows[0], open_rows[-1]
                mon_h = sched.get("Monday") or first_r["hoursEn"]
                if "closed" in mon_h.lower():
                    mon_h = first_r["hoursEn"]
                summary_en = f"{first_r['shortEn']}–{last_r['shortEn']}: {mon_h}"
                summary_ru = f"{first_r['shortRu']}–{last_r['shortRu']}: {format_hours_value_ru(mon_h)}"

    return {
        "hasSchedule": len(rows) >= 5,
        "is247": is_247,
        "weekendHours": weekend,
        "summaryEn": summary_en,
        "summaryRu": summary_ru,
        "rows": rows,
    }


def extract_clean_topics(raw_topics: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    out = []
    seen = set()
    for t in raw_topics or []:
        name = (t.get("topic") or "").strip()
        cnt = int(t.get("count") or 0)
        key = name.lower()
        if not name or cnt < 2 or key in NOISE_TOPICS or key in seen:
            continue
        if len(name) < 4 or len(name) > 28:
            continue
        # Require at least one craft/quality hint OR multi-word phrase not pure filler
        if key not in TOPIC_RU_MAP and len(key.split()) == 1 and key not in {
            "driveway", "driveways", "asphalt", "sealcoating", "paving", "cracks",
            "striping", "patching", "drainage", "grading", "curb", "apron",
            "honest", "responsive", "punctual", "clean", "neat", "professional",
            "courteous", "reliable", "thorough", "affordable", "quality", "warranty",
        }:
            continue
        seen.add(key)
        label_en = " ".join(w.capitalize() for w in name.split())
        label_ru = TOPIC_RU_MAP.get(key) or label_en
        out.append({"topic": key, "labelEn": label_en, "labelRu": label_ru, "count": cnt})
        if len(out) >= 6:
            break
    return out


def extract_payments(about: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    attrs = (about or {}).get("attributes") or {}
    raw_pay = attrs.get("Payments") or []
    en_list = []
    ru_list = []
    seen = set()
    for p in raw_pay:
        p_clean = p.strip()
        k = p_clean.lower()
        if not p_clean or k in seen:
            continue
        seen.add(k)
        en_list.append(p_clean)
        ru_list.append(PAYMENT_RU_MAP.get(k, p_clean))
    return en_list[:5], ru_list[:5]


def pick_sentence_for_signal(
    pool: List[Dict[str, Any]],
    signal_evidence: List[Dict[str, Any]],
    keywords: List[str],
    used_authors: set,
) -> Optional[Tuple[str, str]]:
    # 1. Try GM1 signal's exact evidence first (if author not used and review is positive)
    for ev in signal_evidence or []:
        author = (ev.get("author") or "").strip()
        quote = (ev.get("quote") or "").strip()
        if not author or author in used_authors or not quote:
            continue
        if NEGATIVE_REVIEW_RE.search(quote):
            continue
        if 25 <= len(quote) <= 190:
            return author, quote
        if len(quote) > 190:
            return author, quote[:175].rsplit(" ", 1)[0].rstrip(",;:") + "…"

    # 2. Fallback: scan deep positive review pool for a fresh author matching keywords
    for r in pool:
        author = (r.get("author") or "").strip()
        if not author or author in used_authors:
            continue
        txt = r.get("text") or ""
        tl = txt.lower()
        if any(k in tl for k in keywords):
            sentences = re.split(r"(?<=[.!?])\s+", txt)
            for s in sentences:
                sc = s.strip()
                if any(k in sc.lower() for k in keywords) and 28 <= len(sc) <= 185:
                    return author, sc
            snippet = txt[:155].rsplit(" ", 1)[0].rstrip(",;:") + ("…" if len(txt) > 155 else "")
            return author, snippet
    return None


def find_unique_quote(
    reviews: List[Dict[str, Any]],
    keywords: List[str],
    used_authors: set,
) -> Optional[Tuple[str, str]]:
    for r in reviews:
        author = (r.get("author") or "").strip()
        if not author or author in used_authors:
            continue
        txt = r.get("text") or ""
        tl = txt.lower()
        if any(k in tl for k in keywords):
            sentences = re.split(r"(?<=[.!?])\s+", txt)
            for s in sentences:
                s_clean = s.strip()
                if any(k in s_clean.lower() for k in keywords) and 24 <= len(s_clean) <= 185:
                    return author, s_clean
            snippet = txt[:150].rsplit(" ", 1)[0].rstrip(",;:") + ("…" if len(txt) > 150 else "")
            return author, snippet
    return None


def reconcile_lead_truth(lead: Dict[str, Any], gm1_rec: Optional[Dict[str, Any]], all_positive_pool: List[Dict[str, Any]]) -> None:
    """
    Single Source of Truth normalizer:
    1. Reconciles services vs equipment so equipment NEVER claims machinery for an unoffered service.
    2. Rebuilds offer.headlineEn/Ru & copy.heroSubEn/Ru strictly from verified services (Zero Fabrication).
    """
    svcs = lead.get("services") or []
    svc_keys = {s["key"] for s in svcs}
    rev_blob = " ".join((r.get("text") or "").lower() for r in all_positive_pool)

    # If a company explicitly has sealcoating mentioned multiple times in deep reviews (e.g. rocky-mountain-asphalt-service)
    # and already had sealcoating gear, ensure sealcoating is in services rather than contradicting equipment
    if "sealcoating" not in svc_keys and re.search(r"\b(sealcoat|seal\s*coat|squeegee.*seal|sealed\s+(?:my|our|the)\s+(?:asphalt\s+)?driveway)\b", rev_blob):
        svcs.append({
            "key": "sealcoating",
            "titleEn": "Asphalt Sealcoating",
            "titleRu": "Силкоатинг (защитная герметизация асфальта)",
            "specEn": "Surface prep + full protective coat",
            "specRu": "Очистка основания + сплошной защитный слой",
            "descEn": "Protective sealcoat application shielding driveways and paved areas from UV oxidation, moisture, oil spots, and freeze-thaw wear.",
            "descRu": "Нанесение защитного покрытия на асфальт для защиты от влаги, ультрафиолета, масляных пятен и разрушения в холодный сезон.",
        })
        lead["services"] = svcs
        svc_keys.add("sealcoating")

    has_paving = bool(svc_keys & {"driveway_paving", "private_roads", "grading_drainage"})
    has_patch = "patching_repair" in svc_keys
    has_seal = "sealcoating" in svc_keys
    has_crack = "crack_filling" in svc_keys
    has_comm = "parking_lots" in svc_keys
    has_stripe = "line_striping" in svc_keys
    is_striping_only = svc_keys.issubset({"line_striping", "parking_lots"}) and not has_paving and not has_seal and not has_patch

    # 1. Strictly gate equipment by verified services (zero contradictory machinery!)
    clean_eq = []
    for eq in (lead.get("equipment") or []):
        et = ((eq.get("titleEn") or "") + " " + (eq.get("descEn") or "")).lower()
        if re.search(r"paving\s*&\s*compaction|hot-mix\s+asphalt\s+placement|asphalt\s+paver|vibratory\s+roller", et):
            if not (has_paving or has_patch):
                continue
        if re.search(r"sealcoat|squeegee|spray\s+tank", et):
            if not has_seal:
                continue
        if re.search(r"crack\s+routing|hot-seal\s+gear|crack-fill", et):
            if not (has_crack or has_seal):
                continue
        if re.search(r"airless\s+line\s+striping|stencil\s+kit", et):
            if not has_stripe:
                continue
        clean_eq.append(eq)
    lead["equipment"] = clean_eq

    # 2. Strictly gate Standards (pains) descriptions against unoffered services
    clean_pains = []
    for p in (lead.get("pains") or []):
        pc = dict(p)
        if pc.get("key") == "drainage_grade" and not (has_paving or has_patch):
            continue
        if pc.get("key") == "clean_edges" and not has_seal:
            # Keep clean_edges for paving/striping only with clean non-sealant copy
            if re.search(r"overspray|sealant|sealer", (pc.get("descEn") or "").lower()):
                pc["titleEn"] = "Clean Borders & Complete Site Cleanup"
                pc["titleRu"] = "Аккуратные кромки и полная уборка участка"
                pc["descEn"] = "Crisp, well-defined edges along concrete aprons, walkways, and lawns with full debris cleanup before the crew pulls out."
                pc["descRu"] = "Ровные кромки вдоль бетонных примыканий, дорожек и газонов с полной уборкой мусора перед отъездом бригады."
        clean_pains.append(pc)
    lead["pains"] = clean_pains

    # 3. Rebuild Hero Offer Headline strictly from verified services (NEVER say 'Paving' without paving!)
    city = lead.get("city") or ""
    loc_en = f"{city}, {lead['state']}" if city else lead["state"]
    loc_ru = f"{city}, {lead['stateRu']}" if city else lead["stateRu"]

    if is_striping_only:
        h_en = f"Parking Lot Line Striping & Markings in {loc_en}"
        h_ru = f"Разметка парковок и нанесение дорожных знаков в {loc_ru}"
    elif has_paving and has_seal:
        h_en = f"Asphalt Paving & Protective Sealcoating in {loc_en}"
        h_ru = f"Асфальтирование и защитный силкоатинг в {loc_ru}"
    elif has_paving and has_comm:
        h_en = f"Driveway & Parking Lot Paving in {loc_en}"
        h_ru = f"Асфальтирование заездов и парковок в {loc_ru}"
    elif has_paving and has_patch:
        h_en = f"Driveway Paving & Asphalt Repair in {loc_en}"
        h_ru = f"Укладка и ремонт асфальта в {loc_ru}"
    elif has_paving:
        h_en = f"Asphalt Driveway Paving in {loc_en}"
        h_ru = f"Асфальтирование заездов и площадок в {loc_ru}"
    elif has_seal and has_crack:
        h_en = f"Asphalt Sealcoating & Hot Crack Sealing in {loc_en}"
        h_ru = f"Силкоатинг асфальта и герметизация трещин в {loc_ru}"
    elif has_seal and has_stripe:
        h_en = f"Asphalt Sealcoating & Line Striping in {loc_en}"
        h_ru = f"Силкоатинг и разметка парковок в {loc_ru}"
    elif has_seal and has_patch:
        h_en = f"Asphalt Sealcoating & Surface Patching in {loc_en}"
        h_ru = f"Силкоатинг и локальный ремонт асфальта в {loc_ru}"
    elif has_seal and has_comm:
        h_en = f"Driveway & Parking Lot Sealcoating in {loc_en}"
        h_ru = f"Силкоатинг заездов и парковок в {loc_ru}"
    elif has_seal:
        h_en = f"Asphalt Sealcoating in {loc_en}"
        h_ru = f"Силкоатинг асфальта в {loc_ru}"
    elif has_patch and has_comm:
        h_en = f"Parking Lot Maintenance & Asphalt Patching in {loc_en}"
        h_ru = f"Обслуживание парковок и ремонт асфальта в {loc_ru}"
    elif has_comm:
        h_en = f"Commercial Parking Lot Maintenance in {loc_en}"
        h_ru = f"Обслуживание коммерческих парковок в {loc_ru}"
    else:
        h_en = f"Asphalt Repair & Maintenance in {loc_en}"
        h_ru = f"Ремонт и обслуживание асфальта в {loc_ru}"

    lead.setdefault("offer", {})["headlineEn"] = h_en
    lead["offer"]["headlineRu"] = h_ru

    # 4. Rebuild Hero Subheadline & Services Lead strictly from verified services (Zero Fabrication!)
    props_en, props_ru = [], []
    if has_paving or has_seal or has_crack or has_patch or "driveway" in rev_blob:
        if not is_striping_only:
            props_en.append("residential driveways")
            props_ru.append("частных подъездных путей")
    if has_comm or has_stripe:
        props_en.append("commercial parking lots")
        props_ru.append("коммерческих парковок")
    if "private_roads" in svc_keys:
        props_en.append("private roads")
        props_ru.append("частных дорог")
    if not props_en:
        props_en = ["paved driveways and lots"]
        props_ru = ["подъездных путей и площадок"]

    prop_en = " and ".join(props_en[:2]) if len(props_en) <= 2 else f"{props_en[0]}, {props_en[1]}, and {props_en[2]}"
    prop_ru = " и ".join(props_ru[:2]) if len(props_ru) <= 2 else f"{props_ru[0]}, {props_ru[1]} и {props_ru[2]}"

    is_family = bool(((gm1_rec or {}).get("signals") or {}).get("family_owned", {}).get("enabled"))
    if is_striping_only:
        sub_en = f"Crisp stall lines, ADA stencils, and lot layout updates for {prop_en} across {loc_en}."
        sub_ru = f"Чёткая разметка парковочных мест, зон ADA и схем движения для {prop_ru} в {loc_ru}."
        svc_lead_en = f"High-visibility layout and striping work scheduled around customer and tenant traffic in {city or lead['state']}."
        svc_lead_ru = f"Парковочная разметка и обновление схем движения с удобным графиком работ в {city or lead['stateRu']}."
    elif has_paving and has_seal:
        sub_en = f"Asphalt paving, resurfacing, and protective sealcoating for {prop_en} across {loc_en}."
        sub_ru = f"Укладка асфальта, обновление покрытия и защитный силкоатинг для {prop_ru} в {loc_ru}."
        svc_lead_en = f"Complete asphalt installation and preventive maintenance tailored to property size in {city or lead['state']}."
        svc_lead_ru = f"Асфальтирование и профилактическая защита покрытия с подбором технологии под объект в {city or lead['stateRu']}."
    elif has_paving and "grading_drainage" in svc_keys:
        sub_en = f"Hot-mix paving, slope grading, and base restoration for {prop_en} in {loc_en}."
        sub_ru = f"Укладка горячего асфальта, планировка уклонов и восстановление основания для {prop_ru} в {loc_ru}."
        svc_lead_en = f"New asphalt installations, grading, and structural repairs built for lasting base support in {city or lead['state']}."
        svc_lead_ru = f"Новое асфальтирование, планировка уклонов и ремонт основания в {city or lead['stateRu']}."
    elif has_paving:
        sub_en = f"Full asphalt installation, resurfacing, and structural repairs for {prop_en} in {loc_en}."
        sub_ru = f"Укладка, обновление и капитальный ремонт асфальта для {prop_ru} в {loc_ru}."
        svc_lead_en = f"New asphalt installations, overlays, and durable surface work built for local weather in {city or lead['state']}."
        svc_lead_ru = f"Укладка нового асфальта, обновление слоёв и надёжное основание для климата {city or lead['stateRu']}."
    elif has_seal and has_stripe:
        sub_en = f"Protective sealcoating{', hot crack sealing,' if has_crack else ''} and crisp lot striping for {prop_en} in {loc_en}."
        sub_ru = f"Защитный силкоатинг{', герметизация трещин' if has_crack else ''} и чёткая разметка для {prop_ru} в {loc_ru}."
        svc_lead_en = f"Preventive sealcoating and high-visibility lot markings built for local weather cycles in {city or lead['state']}."
        svc_lead_ru = f"Защитный силкоатинг и чёткая парковочная разметка с учётом сезонных перепадов в {city or lead['stateRu']}."
    elif has_seal and has_crack:
        sub_en = f"Surface cleaning, hot crack sealing, and protective sealcoating for {prop_en} in {loc_en}."
        sub_ru = f"Очистка основания, горячая герметизация трещин и защитный силкоатинг для {prop_ru} в {loc_ru}."
        svc_lead_en = f"Preventive asphalt care and crack protection tailored to surface wear in {city or lead['state']}."
        svc_lead_ru = f"Профилактическая защита асфальта и герметизация трещин с учётом состояния покрытия в {city or lead['stateRu']}."
    elif has_seal:
        sub_en = (
            f"Family-operated crew handling protective sealcoating for {prop_en} across {loc_en}."
            if is_family else
            f"Thorough surface prep and protective sealcoating for {prop_en} across {loc_en}."
        )
        sub_ru = (
            f"Семейная бригада в {loc_ru}: выполняем защитный силкоатинг для {prop_ru} с личным контролем."
            if is_family else
            f"Тщательная подготовка поверхности и защитный силкоатинг для {prop_ru} в {loc_ru}."
        )
        svc_lead_en = f"Preventive sealcoating and careful border edging built for local weather cycles in {city or lead['state']}."
        svc_lead_ru = f"Профилактический силкоатинг и аккуратная обработка кромок для климата {city or lead['stateRu']}."
    elif has_patch:
        sub_en = f"Targeted asphalt patching and surface restoration for {prop_en} in {loc_en}."
        sub_ru = f"Локальный ямочный ремонт и восстановление покрытия для {prop_ru} в {loc_ru}."
        svc_lead_en = f"Durable asphalt patching and commercial surface upkeep tailored to property wear in {city or lead['state']}."
        svc_lead_ru = f"Долговечный ямочный ремонт и обслуживание асфальтовых площадок в {city or lead['stateRu']}."
    else:
        sub_en = f"Scheduled surface care and maintenance for {prop_en} across {loc_en}."
        sub_ru = f"Плановое обслуживание и уход за покрытием для {prop_ru} в {loc_ru}."
        svc_lead_en = f"Scheduled commercial and property maintenance tailored to traffic flow in {city or lead['state']}."
        svc_lead_ru = f"Плановое обслуживание объектов с удобной организацией работ в {city or lead['stateRu']}."

    lead["copy"] = {
        "heroSubEn": sub_en,
        "heroSubRu": sub_ru,
        "servicesLeadEn": svc_lead_en,
        "servicesLeadRu": svc_lead_ru,
    }


def build_dynamic_modules(
    lead: Dict[str, Any],
    gm1_rec: Dict[str, Any],
    hours_pack: Dict[str, Any],
    all_positive_pool: List[Dict[str, Any]],
    used_authors: set,
) -> List[Dict[str, Any]]:
    """
    Build up to 3 strictly evidence-backed operational highlight modules.
    Each module ONLY renders if backed by real GM1 signals/attributes AND
    wording strictly matches THIS company's verified `services` (Single Source of Truth!).
    """
    sigs = gm1_rec.get("signals") or {}
    about_attrs = (gm1_rec.get("about") or {}).get("attributes") or {}
    service_opts = {x.lower() for x in (about_attrs.get("Service options") or [])}
    svc_keys = {s["key"] for s in (lead.get("services") or [])}
    has_paving = bool(svc_keys & {"driveway_paving", "private_roads", "grading_drainage"})
    has_patch = "patching_repair" in svc_keys
    has_seal = "sealcoating" in svc_keys
    has_stripe = "line_striping" in svc_keys

    city = lead.get("city") or lead.get("state") or ""
    owner = (lead.get("ownerName") or "").strip()
    modules = []

    # Module 1: Commercial, HOA & Off-Hours Scheduling
    comm_sig = sigs.get("commercial_hoa") or {}
    if comm_sig.get("enabled"):
        sched_en = "Weekend and off-hours scheduling keeps lots accessible for tenants, staff, and visitors." if (hours_pack["weekendHours"] or hours_pack["is247"]) else "Phased work zones keep business entrances and resident access moving smoothly."
        sched_ru = "Работаем по выходным и в нерабочие часы, чтобы не перекрывать доступ жильцам и клиентам." if (hours_pack["weekendHours"] or hours_pack["is247"]) else "Поэтапная организация работ сохраняет проезд для жильцов, сотрудников и посетителей."
        if has_paving:
            act_en, act_ru = "Scheduled paving and surface maintenance", "Плановое асфальтирование и обслуживание"
        elif has_seal and has_stripe:
            act_en, act_ru = "Scheduled sealcoating and line striping", "Плановый силкоатинг и разметка"
        elif has_seal:
            act_en, act_ru = "Scheduled sealcoating and protective maintenance", "Плановый силкоатинг и защитный уход"
        elif has_stripe:
            act_en, act_ru = "Scheduled lot striping and layout updates", "Плановая разметка и обновление схем"
        else:
            act_en, act_ru = "Scheduled surface maintenance and repairs", "Плановое обслуживание и ремонт"

        q = pick_sentence_for_signal(
            all_positive_pool,
            comm_sig.get("evidence") or [],
            ["parking lot", "hoa", "commercial", "church", "property manager", "community", "business", "tenants"],
            used_authors,
        )
        if q:
            used_authors.add(q[0])
        modules.append({
            "key": "commercial_hoa",
            "tagEn": "Commercial & HOA",
            "tagRu": "Коммерция и HOA",
            "titleEn": "Parking Lots, HOAs & Multi-Unit Properties",
            "titleRu": "Парковки, жилые комплексы (HOA) и бизнес-объекты",
            "descEn": f"{act_en} for commercial lots, churches, and community properties around {city}. {sched_en}",
            "descRu": f"{act_ru} для парковок, дорог HOA и коммерческих площадок в {city}. {sched_ru}",
            "quoteAuthor": q[0] if q else None,
            "quoteText": q[1] if q else None,
        })

    # Module 2: Family-Owned or Veteran-Owned Direct Leadership
    vet_sig = sigs.get("veteran_owned") or {}
    fam_sig = sigs.get("family_owned") or {}
    if vet_sig.get("enabled") or fam_sig.get("enabled"):
        if vet_sig.get("enabled"):
            tag_en, tag_ru = "Veteran-Owned", "Ветеранский бизнес"
            title_en = "Veteran-Owned Crew With Direct Accountability"
            title_ru = "Дисциплина и личная ответственность на каждом объекте"
            desc_en = (
                f"Led directly by {owner} and crew — clear timelines, thorough prep, and disciplined execution from first call to final walkthrough."
                if owner else
                "Clear timelines, thorough prep, and disciplined execution from the initial walkthrough to final inspection."
            )
            desc_ru = (
                f"Бригадой лично руководит {owner}: чёткие сроки, аккуратная подготовка и контроль результата на каждом этапе."
                if owner else
                "Чёткие сроки, тщательная подготовка и личный контроль качества от замера до сдачи объекта."
            )
            q = pick_sentence_for_signal(all_positive_pool, vet_sig.get("evidence") or [], ["veteran", "owner", "disciplin", "proud", "accountab"], used_authors)
        else:
            tag_en, tag_ru = "Family-Owned", "Семейный бизнес"
            title_en = "Family-Operated Crew, Hands-On Oversight"
            title_ru = "Семейная бригада с личным контролем на участке"
            desc_en = (
                f"You work directly with {owner} and the family crew — no handoffs to unknown subcontractors, just consistent care for your property."
                if owner else
                "You deal directly with the family crew doing the work — no handoffs to outside subcontractors and direct care for every job."
            )
            desc_ru = (
                f"На объекте работает сама семейная бригада во главе с {owner} — без передачи заказа случайным субподрядчикам."
                if owner else
                "Вы общаетесь напрямую с семейной бригадой, которая сама выполняет работы на участке — без посредников и субподрядчиков."
            )
            q = pick_sentence_for_signal(all_positive_pool, fam_sig.get("evidence") or [], ["family", "brothers", "father", "son", "husband", "wife"], used_authors)
        if q:
            used_authors.add(q[0])
        modules.append({
            "key": "heritage",
            "tagEn": tag_en,
            "tagRu": tag_ru,
            "titleEn": title_en,
            "titleRu": title_ru,
            "descEn": desc_en,
            "descRu": desc_ru,
            "quoteAuthor": q[0] if q else None,
            "quoteText": q[1] if q else None,
        })

    # Module 3: Backed Workmanship & Accountability (wording matched strictly to services!)
    war_sig = sigs.get("warranty_licensing") or {}
    if war_sig.get("enabled"):
        q = pick_sentence_for_signal(
            all_positive_pool,
            war_sig.get("evidence") or [],
            ["stand behind", "stood behind", "warranty", "guarantee", "licensed", "insured", "came back", "no extra charge", "no cost"],
            used_authors,
        )
        if q:
            used_authors.add(q[0])
        if has_paving or has_patch:
            w_title_en = "Standing Behind Every Driveway & Repair"
            w_desc_en = "Thorough prep, written scope, and real follow-through after the job is done — if an edge or seam needs attention, the crew comes back to make it right."
            w_desc_ru = "Тщательная подготовка, зафиксированный объём работ и реальная поддержка после сдачи — бригада отвечает за свой результат."
        elif has_seal:
            w_title_en = "Standing Behind Every Sealcoating Job"
            w_desc_en = "Thorough surface cleaning, neat edging, written scope, and real follow-through — if any spot needs touch-up after curing, the crew comes back to make it right."
            w_desc_ru = "Тщательная очистка, аккуратные кромки, понятная смета и реальная поддержка — если после высыхания потребуется доработка, бригада всё исправит."
        else:
            w_title_en = "Standing Behind Every Completed Project"
            w_desc_en = "Clear written scope, crisp execution, and accountable follow-through after completion so every client gets lasting value."
            w_desc_ru = "Зафиксированный объём работ, аккуратное исполнение и личная ответственность бригады за результат после сдачи."
        modules.append({
            "key": "warranty_backed",
            "tagEn": "Backed Workmanship",
            "tagRu": "Ответственность за результат",
            "titleEn": w_title_en,
            "titleRu": "Поддержка после сдачи и гарантия качества работ",
            "descEn": w_desc_en,
            "descRu": w_desc_ru,
            "quoteAuthor": q[0] if q else None,
            "quoteText": q[1] if q else None,
        })

    # Module 4: Fast Photo / Online Estimates OR 24/7 / Weekend Scheduling
    est_sig = sigs.get("photo_online_estimates") or {}
    fast_sig = sigs.get("emergency_fast") or {}
    has_online_est = bool(est_sig.get("enabled")) or ("online estimates" in service_opts)
    if len(modules) < 3 and (has_online_est or hours_pack["is247"] or fast_sig.get("enabled")):
        if has_online_est:
            q = pick_sentence_for_signal(
                all_positive_pool,
                est_sig.get("evidence") or [],
                ["online", "photo", "picture", "text", "quick estimate", "same day", "within the hour", "prompt"],
                used_authors,
            )
            if q:
                used_authors.add(q[0])
            modules.append({
                "key": "fast_estimate",
                "tagEn": "Quick Estimates",
                "tagRu": "Быстрый расчёт",
                "titleEn": "Fast Quotes & Flexible Site Walkthroughs",
                "titleRu": "Оперативный расчёт и быстрый выезд на замер",
                "descEn": "Start with a quick phone call or online estimate request — clear written pricing and fast turnaround so your project doesn't sit in limbo.",
                "descRu": "Быстрая оценка объёма по телефону или онлайн и оперативный выезд на осмотр участка без недельного ожидания сметы.",
                "quoteAuthor": q[0] if q else None,
                "quoteText": q[1] if q else None,
            })
        elif hours_pack["is247"] or fast_sig.get("enabled"):
            q = pick_sentence_for_signal(
                all_positive_pool,
                fast_sig.get("evidence") or [],
                ["same day", "next day", "within the hour", "right away", "weekend", "fast", "prompt", "quick"],
                used_authors,
            )
            if q:
                used_authors.add(q[0])
            urgent_en = (
                "Round-the-clock availability for urgent repairs, commercial lots, and tight property schedules."
                if (has_paving or has_patch) else
                "Round-the-clock availability for tight commercial schedules, weather windows, and quick turnarounds."
            )
            urgent_ru = (
                "Круглосуточная готовность для срочного ремонта покрытия, коммерческих парковок и объектов с плотным графиком."
                if (has_paving or has_patch) else
                "Круглосуточная готовность для объектов с плотным графиком, ночных работ и быстрых сроков."
            )
            modules.append({
                "key": "fast_dispatch",
                "tagEn": "24/7 Availability" if hours_pack["is247"] else "Fast Turnaround",
                "tagRu": "График 24/7" if hours_pack["is247"] else "Оперативные сроки",
                "titleEn": "Rapid Response & Flexible Scheduling",
                "titleRu": "Быстрый отклик и удобное время проведения работ",
                "descEn": (
                    urgent_en if hours_pack["is247"] else
                    "Prompt quote callbacks and flexible weekday or weekend scheduling to fit around weather windows and your routine."
                ),
                "descRu": (
                    urgent_ru if hours_pack["is247"] else
                    "Быстрая обратная связь по заявкам и гибкий график с учётом погодных окон и вашего расписания."
                ),
                "quoteAuthor": q[0] if q else None,
                "quoteText": q[1] if q else None,
            })

    return modules[:3]


def main():
    leads = json.loads(LEADS_FILE.read_text(encoding="utf-8"))

    # Load all GM1 records
    gm1_by_slug: Dict[str, Dict[str, Any]] = {}
    gm1_by_url: Dict[str, Dict[str, Any]] = {}
    gm1_by_name_state: Dict[Tuple[str, str], Dict[str, Any]] = {}

    for gf in GM1_FILES:
        if not gf.exists():
            continue
        recs = json.loads(gf.read_text(encoding="utf-8"))
        for r in recs:
            if r.get("error"):
                continue
            if r.get("slug"):
                gm1_by_slug[r["slug"]] = r
            u = (r.get("maps_url") or "").split("?")[0]
            if u:
                gm1_by_url[u] = r
            ns = ((r.get("name") or "").lower().strip(), (r.get("state") or "").upper().strip())
            if ns[0]:
                gm1_by_name_state[ns] = r

    matched = 0
    total_more_revs = 0
    total_modules = 0
    total_hours = 0
    total_topics = 0
    total_owner_replies = 0

    for lead in leads:
        u = (lead.get("mapsUrl") or "").split("?")[0]
        ns = ((lead.get("name") or "").lower().strip(), (lead.get("state") or "").upper().strip())
        gm1 = gm1_by_slug.get(lead["slug"]) or gm1_by_url.get(u) or gm1_by_name_state.get(ns)

        if not gm1:
            lead["gm1"] = None
            continue
        matched += 1

        # 1. Build clean GM1 deep reviews map by normalized author
        deep_raw = gm1.get("reviews_deep") or []
        deep_by_author: Dict[str, Dict[str, Any]] = {}
        deep_positive: List[Dict[str, Any]] = []
        for rv in deep_raw:
            author = (rv.get("author_name") or "").strip()
            rating = rv.get("rating")
            txt = (rv.get("text") or "").strip()
            resp = clean_owner_response(rv.get("owner_response") or "")
            ak = author.lower()
            if author and ak not in deep_by_author:
                deep_by_author[ak] = {
                    "author": author,
                    "rating": float(rating) if rating else 5.0,
                    "date": (rv.get("date_text") or "").strip(),
                    "text": txt,
                    "ownerResponse": resp,
                }
            if author and is_clean_positive_review(txt, float(rating) if rating else 5.0):
                deep_positive.append({
                    "author": author,
                    "rating": float(rating) if rating else 5.0,
                    "date": (rv.get("date_text") or "").strip(),
                    "text": txt,
                    "photos": [],
                    "ownerResponse": resp,
                })

        # 2. Enrich existing photo-linked reviews with accurate rating & cleaned ownerResponse
        existing_revs = lead.get("reviews") or []
        cleaned_existing = []
        seen_existing_authors = set()
        for r in existing_revs:
            author = (r.get("author") or "").strip()
            ak = author.lower()
            gmatch = deep_by_author.get(ak)
            rating = gmatch["rating"] if gmatch else float(r.get("rating") or 5.0)
            if not is_clean_positive_review(r.get("text") or "", rating):
                continue
            r_copy = dict(r)
            r_copy["rating"] = rating
            if gmatch and gmatch.get("ownerResponse"):
                r_copy["ownerResponse"] = gmatch["ownerResponse"]
            elif "ownerResponse" not in r_copy:
                r_copy["ownerResponse"] = ""
            cleaned_existing.append(r_copy)
            if ak:
                seen_existing_authors.add(ak)

        # Ensure we have at least 6 strong reviews in `lead["reviews"]` (keeping photo reviews first!)
        photo_revs = [r for r in cleaned_existing if r.get("photos")]
        text_revs = [r for r in cleaned_existing if not r.get("photos")]
        # Top up from deep_positive (preferring detailed reviews with owner responses)
        extra_candidates = [
            r for r in deep_positive
            if r["author"].lower() not in seen_existing_authors
        ]
        # Prefer medium-length substantive reviews (80..420 chars) with optional owner responses
        extra_candidates.sort(
            key=lambda r: (
                1 if r.get("ownerResponse") else 0,
                1 if 90 <= len(r["text"]) <= 380 else 0,
                min(len(r["text"]), 320),
            ),
            reverse=True,
        )

        # Fill main reviews list up to 6 items if fewer than 6
        main_revs = list(photo_revs) + list(text_revs)
        used_main_authors = {r["author"].lower() for r in main_revs}
        leftover_deep = []
        for cand in extra_candidates:
            ak = cand["author"].lower()
            if ak in used_main_authors:
                continue
            if len(main_revs) < 6:
                main_revs.append(cand)
                used_main_authors.add(ak)
            else:
                leftover_deep.append(cand)
                used_main_authors.add(ak)

        lead["reviews"] = main_revs
        lead["reviewPhotosCount"] = sum(len(r.get("photos") or []) for r in main_revs)

        # 3. Pick strictly distinct Hero quote vs Featured Spotlight review
        photo_indices = [i for i, r in enumerate(main_revs) if r.get("photos")]
        text_indices = [i for i, r in enumerate(main_revs) if not r.get("photos")]
        featured_idx = photo_indices[0] if photo_indices else (0 if main_revs else None)

        # For Hero quote, prefer a concise punchy text review (70..230 chars) NOT equal to featured_idx
        hero_idx = None
        for ti in text_indices:
            if ti != featured_idx and 60 <= len(main_revs[ti].get("text") or "") <= 260:
                hero_idx = ti
                break
        if hero_idx is None:
            if text_indices:
                hero_idx = next((ti for ti in text_indices if ti != featured_idx), text_indices[0])
            elif len(main_revs) > 1:
                hero_idx = 1 if featured_idx == 0 else 0
            else:
                hero_idx = featured_idx

        lead["featuredReviewIdx"] = featured_idx
        lead["heroReviewIdx"] = hero_idx

        # 4. Re-assign strictly unique reviewer quotes for Band 4 (#standards) from FULL positive pool
        full_pool = main_revs + leftover_deep
        reconcile_lead_truth(lead, gm1, full_pool)
        used_quote_authors = set()
        if hero_idx is not None and hero_idx < len(main_revs):
            used_quote_authors.add((main_revs[hero_idx].get("author") or "").strip())
        if featured_idx is not None and featured_idx < len(main_revs):
            used_quote_authors.add((main_revs[featured_idx].get("author") or "").strip())

        for p in lead.get("pains") or []:
            kws = PAIN_KEYWORDS.get(p.get("key", ""), [])
            m = find_unique_quote(full_pool, kws, used_quote_authors)
            if m:
                p["proofAuthor"], p["proofQuote"] = m
                used_quote_authors.add(m[0])
            else:
                p["proofAuthor"] = None
                p["proofQuote"] = None

        # 5. Hours, Topics, Payments, Badges, Social Profiles
        hours_pack = build_hours_pack(gm1.get("hours") or {})
        if hours_pack["hasSchedule"]:
            total_hours += 1

        topics = extract_clean_topics(gm1.get("review_topics") or [])
        if topics:
            total_topics += 1

        pay_en, pay_ru = extract_payments(gm1.get("about") or {})
        sigs = gm1.get("signals") or {}
        about_attrs = (gm1.get("about") or {}).get("attributes") or {}
        service_opts = {x.lower() for x in (about_attrs.get("Service options") or [])}

        # Verified compact Hero badges (max 3 — zero clutter, 100% evidence-backed!)
        badges = []
        if (sigs.get("veteran_owned") or {}).get("enabled"):
            badges.append({"en": "Veteran-Owned", "ru": "Ветеранский бизнес"})
        elif (sigs.get("family_owned") or {}).get("enabled"):
            badges.append({"en": "Family-Owned", "ru": "Семейный бизнес"})
        if hours_pack["is247"]:
            badges.append({"en": "Open 24/7", "ru": "24/7"})
        elif hours_pack["weekendHours"]:
            badges.append({"en": "Weekend Hours", "ru": "Работаем в выходные"})
        if "online estimates" in service_opts or (sigs.get("photo_online_estimates") or {}).get("enabled"):
            badges.append({"en": "Online Estimates", "ru": "Онлайн-расчёт"})
        badges = badges[:3]

        # 6. Dynamic Operational Modules (up to 3, unique authors not used in Hero/Spotlight/Standards!)
        modules = build_dynamic_modules(lead, gm1, hours_pack, full_pool, used_quote_authors)
        total_modules += len(modules)

        # 7. More Reviews (up to 6 additional verified 5-star reviews for native <details> disclosure)
        more_reviews = leftover_deep[:6]
        total_more_revs += len(more_reviews)
        total_owner_replies += sum(1 for r in (main_revs + more_reviews) if r.get("ownerResponse"))

        # 8. Verified social profiles
        raw_profiles = gm1.get("profiles") or {}
        clean_profiles = []
        for net, purl in raw_profiles.items():
            if isinstance(purl, str) and purl.startswith("http"):
                clean_profiles.append({"network": net.capitalize(), "url": purl})

        lead["gm1"] = {
            "primaryCategory": gm1.get("primary_category") or "",
            "hours": hours_pack,
            "badges": badges,
            "topics": topics,
            "paymentsEn": pay_en,
            "paymentsRu": pay_ru,
            "hasOnlineEstimates": ("online estimates" in service_opts) or bool((sigs.get("photo_online_estimates") or {}).get("enabled")),
            "profiles": clean_profiles,
            "modules": modules,
            "moreReviews": more_reviews,
            "deepReviewsTotal": gm1.get("reviews_deep_count", 0),
        }

    LEADS_FILE.write_text(json.dumps(leads, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"SUCCESS: Merged GM1 data into {matched}/{len(leads)} leads in {LEADS_FILE}")
    print(f"  - Leads with 7-day schedule: {total_hours}")
    print(f"  - Leads with clean craft topics: {total_topics}")
    print(f"  - Total dynamic operational modules generated: {total_modules} (avg {total_modules/max(matched,1):.1f}/site)")
    print(f"  - Total extra deep reviews for <details> disclosure: {total_more_revs}")
    print(f"  - Total verified owner replies attached to reviews: {total_owner_replies}")


if __name__ == "__main__":
    main()
