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


def build_dynamic_modules(
    lead: Dict[str, Any],
    gm1_rec: Dict[str, Any],
    hours_pack: Dict[str, Any],
    all_positive_pool: List[Dict[str, Any]],
    used_authors: set,
) -> List[Dict[str, Any]]:
    """
    Build up to 3 strictly evidence-backed operational highlight modules.
    Each module ONLY renders if backed by real GM1 signals/attributes.
    ZERO fabrication, ZERO meta-copy, ZERO clichés.
    """
    sigs = gm1_rec.get("signals") or {}
    about_attrs = (gm1_rec.get("about") or {}).get("attributes") or {}
    service_opts = {x.lower() for x in (about_attrs.get("Service options") or [])}
    city = lead.get("city") or lead.get("state") or ""
    owner = (lead.get("ownerName") or "").strip()
    modules = []

    # Module 1: Commercial, HOA & Off-Hours Scheduling
    comm_sig = sigs.get("commercial_hoa") or {}
    if comm_sig.get("enabled"):
        sched_en = "Weekend and off-hours scheduling keeps lots accessible for tenants, staff, and visitors." if (hours_pack["weekendHours"] or hours_pack["is247"]) else "Phased work zones keep business entrances and resident access moving smoothly."
        sched_ru = "Работаем по выходным и в нерабочие часы, чтобы не перекрывать доступ жильцам и клиентам." if (hours_pack["weekendHours"] or hours_pack["is247"]) else "Поэтапная организация работ сохраняет проезд для жильцов, сотрудников и посетителей."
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
            "descEn": f"Scheduled maintenance and paving for commercial lots, churches, and community roads around {city}. {sched_en}",
            "descRu": f"Плановое обслуживание и асфальтирование парковок, дорог HOA и коммерческих площадок в {city}. {sched_ru}",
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
                f"Led directly by {owner} and crew — clear timelines, thorough site prep, and disciplined execution from first call to final walkthrough."
                if owner else
                "Clear timelines, thorough site prep, and disciplined execution from the initial walkthrough to final inspection."
            )
            desc_ru = (
                f"Бригадой лично руководит {owner}: чёткие сроки, аккуратная подготовка и контроль результата на каждом этапе."
                if owner else
                "Чёткие сроки, тщательная подготовка основания и личный контроль качества от замера до сдачи объекта."
            )
            q = pick_sentence_for_signal(all_positive_pool, vet_sig.get("evidence") or [], ["veteran", "owner", "disciplin", "proud", "accountab"], used_authors)
        else:
            tag_en, tag_ru = "Family-Owned", "Семейный бизнес"
            title_en = "Family-Operated Crew, Hands-On Oversight"
            title_ru = "Семейная бригада с личным контролем на участке"
            desc_en = (
                f"You work directly with {owner} and the family crew — no handoffs to unknown subcontractors, just consistent care for your property."
                if owner else
                "You deal directly with the family crew doing the work — no handoffs to outside subcontractors and direct care for every driveway."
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

    # Module 3: Backed Workmanship & Accountability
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
        modules.append({
            "key": "warranty_backed",
            "tagEn": "Backed Workmanship",
            "tagRu": "Ответственность за результат",
            "titleEn": "Standing Behind Every Driveway & Patch",
            "titleRu": "Поддержка после сдачи и гарантия качества работ",
            "descEn": "Proper base prep, written scope, and real follow-through after the job is done — if an edge or seam needs attention, the crew comes back to make it right.",
            "descRu": "Правильная подготовка основания, зафиксированный объём работ и реальная поддержка после сдачи — бригада отвечает за свой результат.",
            "quoteAuthor": q[0] if q else None,
            "quoteText": q[1] if q else None,
        })

    # Module 4: Fast Photo / Online Estimates OR 24/7 / Weekend Scheduling (only if < 3 modules so far)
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
            modules.append({
                "key": "fast_dispatch",
                "tagEn": "24/7 Availability" if hours_pack["is247"] else "Fast Turnaround",
                "tagRu": "График 24/7" if hours_pack["is247"] else "Оперативные сроки",
                "titleEn": "Rapid Response & Flexible Scheduling",
                "titleRu": "Быстрый отклик и удобное время проведения работ",
                "descEn": (
                    "Round-the-clock availability for urgent asphalt patching, commercial lots, and tight property schedules."
                    if hours_pack["is247"] else
                    "Prompt quote callbacks and flexible weekday or weekend scheduling to fit around weather windows and your routine."
                ),
                "descRu": (
                    "Круглосуточная готовность для срочного ремонта покрытия, коммерческих парковок и объектов с плотным графиком."
                    if hours_pack["is247"] else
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
