#!/usr/bin/env python3
"""
Enriches all 150 contractors in site_data/leads_150.json with:
1. Unique, company-specific Hero subheadline & Services lead tailored strictly
   to that contractor's actual services, property types, and review signals.
2. Strict quote deduplication:
   - Picks a dedicated `heroReviewIndex` (preferring a text-only review) separate
     from the `featuredReviewIndex` (best photo-backed review for #reviews Spotlight).
   - Assigns unique reviewer quotes across `#standards` (never repeating the Hero
     reviewer and never quoting the same reviewer twice in Standards!).
3. Zero clichés, zero meta-copy ("Google Maps", "verified by", etc.).
"""

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
LEADS_FILE = ROOT / "site_data" / "leads_150.json"

PAIN_KEYWORDS = {
    "clean_edges": ["clean", "neat", "mess", "overspray", "edge", "edges", "spotless", "careful", "cleanup", "clean up", "tidy", "concrete", "brick", "lawn", "grass", "tape"],
    "transparent_pricing": ["fair price", "reasonable", "honest", "quote", "estimate", "budget", "affordable", "transparent", "price", "priced", "value", "cost"],
    "punctual_comm": ["on time", "punctual", "responsive", "communicat", "when promised", "prompt", "fast", "within the hour", "same day", "quick", "timely", "schedule", "kept me informed"],
    "prep_durability": ["detail", "attention to detail", "prep", "thick", "quality", "smooth", "lasting", "held up", "years", "brand new", "durable", "thorough", "care about"],
    "drainage_grade": ["drainage", "grade", "grading", "slope", "runoff", "water", "pitch", "level", "smooth transition", "incline", "steep", "base"],
    "commercial_hoa": ["parking lot", "hoa", "community", "commercial", "business", "church", "association", "repeat", "again", "tenants", "minimal disruption"],
    "accountability": ["family", "owner", "personally", "stood behind", "came back", "follow up", "fixed", "proud", "pride", "care", "respectful", "courteous", "polite"],
}


NEGATIVE_PATTERNS = [
    re.compile(r"\b(buyer beware|do not hire|don't hire|zero stars|one star|1 star|not recommend|would not recommend|wouldn't recommend)\b", re.I),
    re.compile(r"\b(very disappointed|extremely dissatisfied|disappointed with the quality|fell well short|stiffed us|overpriced for the job|warn others to not trust|runs away from his problems)\b", re.I),
    re.compile(r"\b(avoid\.\s+cracks returned|never showed up|did not show up|waiting and waiting and waiting|cracks started appearing)\b", re.I),
    re.compile(r"\b(complete garbage|con company|stay away|foul language|rude,\s*argumentative|did not seal the cracks that were part of my estimate)\b", re.I),
]


def is_negative_review(text: str) -> bool:
    if not text:
        return False
    return any(p.search(text) for p in NEGATIVE_PATTERNS)


def find_unique_quote(
    reviews: List[Dict[str, Any]],
    keywords: List[str],
    used_authors: set,
) -> Optional[Tuple[str, str]]:
    """Find a concise sentence from a reviewer NOT in used_authors matching keywords."""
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
                if any(k in s_clean.lower() for k in keywords) and 22 <= len(s_clean) <= 185:
                    return author, s_clean
            snippet = txt[:145].rsplit(" ", 1)[0].rstrip(",;:") + ("…" if len(txt) > 145 else "")
            return author, snippet
    return None


def build_unique_company_copy(lead: Dict[str, Any]) -> Dict[str, str]:
    """Generate distinct, grounded EN & RU Hero subheadline + Services intro per contractor."""
    city = lead.get("city") or lead.get("state") or ""
    loc_en = f"{city}, {lead['state']}" if lead.get("city") else lead["state"]
    loc_ru = f"{city}, {lead['stateRu']}" if lead.get("city") else lead["stateRu"]

    revs = lead.get("reviews") or []
    blob = " ".join((r.get("text") or "").lower() for r in revs)
    svc_keys = {s["key"] for s in (lead.get("services") or [])}

    # Detect actual property types mentioned in THIS company's reviews/services
    props_en = []
    props_ru = []
    if "driveway" in blob or "driveway_paving" in svc_keys or "sealcoating" in svc_keys:
        if any(k in blob for k in ["large driveway", "long driveway", "steep", "private road", "1300ft", "rural"]):
            props_en.append("long residential driveways")
            props_ru.append("протяжённых частных подъездных путей")
        elif any(k in blob for k in ["widened", "extension", "expanding", "expansion"]):
            props_en.append("driveway replacements and extensions")
            props_ru.append("замены и расширения подъездных путей")
        else:
            props_en.append("residential driveways")
            props_ru.append("частных подъездных путей")

    if any(k in blob for k in ["hoa", "gated community", "association", "condo", "community"]):
        props_en.append("HOA community roads")
        props_ru.append("дорог жилых комплексов (HOA)")

    if "parking_lots" in svc_keys or any(k in blob for k in ["parking lot", "commercial", "business", "church", "plaza"]):
        props_en.append("commercial parking lots")
        props_ru.append("коммерческих парковок")

    if any(k in blob for k in ["walkway", "apron", "curb", "basketball court", "patio"]):
        if len(props_en) < 3:
            props_en.append("driveway aprons")
            props_ru.append("примыканий к гаражу")

    if not props_en:
        if "line_striping" in svc_keys:
            props_en = ["commercial parking lots", "ADA stalls", "traffic lanes"]
            props_ru = ["коммерческих парковок", "мест ADA", "проезжих зон"]
        else:
            props_en = ["residential driveways", "paved surfaces"]
            props_ru = ["частных заездов", "асфальтовых площадок"]

    props_en = props_en[:3]
    props_ru = props_ru[:3]

    if len(props_en) == 1:
        prop_str_en = props_en[0]
        prop_str_ru = props_ru[0]
    elif len(props_en) == 2:
        prop_str_en = f"{props_en[0]} and {props_en[1]}"
        prop_str_ru = f"{props_ru[0]} и {props_ru[1]}"
    else:
        prop_str_en = f"{props_en[0]}, {props_en[1]}, and {props_en[2]}"
        prop_str_ru = f"{props_ru[0]}, {props_ru[1]} и {props_ru[2]}"

    # Detect unique real operational flavor from THEIR reviews
    is_family = any(k in blob for k in ["family owned", "family-owned", "brothers", "father and son", "family business"])
    has_repeat = any(k in blob for k in ["second time", "third time", "multiple times", "repeat", "again", "past seven years", "years ago"])
    has_drainage = "grading_drainage" in svc_keys or any(k in blob for k in ["drainage", "runoff", "slope", "grade"])
    has_striping = "line_striping" in svc_keys
    has_patching = "patching_repair" in svc_keys
    has_cracks = "crack_sealing" in svc_keys
    is_striping_only = svc_keys.issubset({"line_striping", "parking_lots"})
    is_paving_heavy = "driveway_paving" in svc_keys and "sealcoating" not in svc_keys
    is_hybrid = "driveway_paving" in svc_keys and "sealcoating" in svc_keys
    owner = (lead.get("ownerName") or "").strip()

    if is_striping_only:
        hero_en = f"Crisp stall lines, ADA stencils, and lot layout updates for {prop_str_en} across {loc_en}."
        hero_ru = f"Чёткая разметка парковочных мест, зон ADA и проездов для {prop_str_ru} в {loc_ru}."
    elif is_paving_heavy and has_drainage:
        hero_en = f"Hot-mix paving, slope grading, and base restoration for {prop_str_en} in {loc_en}."
        hero_ru = f"Укладка горячего асфальта, планировка уклонов и ремонт основания для {prop_str_ru} в {loc_ru}."
    elif is_family:
        hero_en = f"Family-operated crew handling {prop_str_en} across {loc_en} with direct on-site oversight."
        hero_ru = f"Семейная бригада в {loc_ru}: выполняем работы для {prop_str_ru} с личным контролем на объекте."
    elif is_hybrid:
        hero_en = f"Paving, resurfacing, and protective sealcoating for {prop_str_en} across {loc_en}."
        hero_ru = f"Асфальтирование, обновление покрытия и защитный силкоатинг для {prop_str_ru} в {loc_ru}."
    elif has_striping and "sealcoating" in svc_keys:
        hero_en = f"Sealcoating, hot crack sealing, and crisp lot striping for {prop_str_en} in {loc_en}."
        hero_ru = f"Силкоатинг, герметизация трещин и парковочная разметка для {prop_str_ru} в {loc_ru}."
    elif has_repeat and has_patching:
        hero_en = f"Surface patching, crack repair, and protective sealing for {prop_str_en} in {loc_en}."
        hero_ru = f"Локальный ремонт, заливка трещин и защитный силкоатинг для {prop_str_ru} в {loc_ru}."
    elif has_repeat:
        hero_en = f"Trusted by returning local homeowners and property managers for {prop_str_en} in {loc_en}."
        hero_ru = f"Обслуживание и восстановление {prop_str_ru} в {loc_ru} для постоянных частных и коммерческих клиентов."
    elif is_paving_heavy:
        hero_en = f"Full asphalt installation, resurfacing, and structural repairs for {prop_str_en} in {loc_en}."
        hero_ru = f"Укладка, обновление и капитальный ремонт асфальта для {prop_str_ru} в {loc_ru}."
    elif has_cracks:
        hero_en = f"Surface cleaning, hot crack filling, and protective sealcoating for {prop_str_en} in {loc_en}."
        hero_ru = f"Очистка основания, горячая заливка трещин и силкоатинг для {prop_str_ru} в {loc_ru}."
    else:
        hero_en = f"Protective sealing, crack repair, and surface care for {prop_str_en} across {loc_en}."
        hero_ru = f"Защитное покрытие, герметизация трещин и уход за асфальтом для {prop_str_ru} в {loc_ru}."

    # Distinct Services section intro (does NOT repeat hero_en verbatim!)
    if is_striping_only:
        svc_lead_en = f"High-visibility layout and striping work scheduled around tenant and customer traffic in {city}."
        svc_lead_ru = f"Парковочная разметка и обновление схем движения с удобным графиком работ в {city}."
    elif "parking_lots" in svc_keys and ("driveway_paving" in svc_keys or "sealcoating" in svc_keys):
        svc_lead_en = f"Residential and commercial asphalt services tailored to property size and surface wear in {city}."
        svc_lead_ru = f"Частные и коммерческие работы с подбором технологии под состояние покрытия в {city}."
    elif is_paving_heavy:
        svc_lead_en = f"New installations, overlays, and targeted repairs built for lasting base support in {city}."
        svc_lead_ru = f"Новое асфальтирование, обновление слоёв и локальный ремонт основания в {city}."
    else:
        svc_lead_en = f"Preventive asphalt care and surface restoration built for local weather cycles in {city}."
        svc_lead_ru = f"Профилактическая защита и восстановление асфальта с учётом сезонных перепадов в {city}."

    return {
        "heroSubEn": hero_en,
        "heroSubRu": hero_ru,
        "servicesLeadEn": svc_lead_en,
        "servicesLeadRu": svc_lead_ru,
    }


def main():
    leads = json.loads(LEADS_FILE.read_text(encoding="utf-8"))
    unique_subs = set()

    removed_neg = 0
    for lead in leads:
        # 0. Filter out any 1-star / negative complaint reviews that lacked a scraped star count
        orig_revs = lead.get("reviews") or []
        clean_revs = [r for r in orig_revs if not is_negative_review(r.get("text") or "")]
        if len(clean_revs) < len(orig_revs) and clean_revs:
            removed_neg += len(orig_revs) - len(clean_revs)
            lead["reviews"] = clean_revs
            lead["reviewPhotosCount"] = sum(len(r.get("photos") or []) for r in clean_revs)

        # 1. Enrich tailored per-company copy
        copy_pack = build_unique_company_copy(lead)
        lead["copy"] = copy_pack
        unique_subs.add(copy_pack["heroSubEn"])

        # 2. Pick strictly distinct Hero review vs Featured Spotlight review
        revs = lead.get("reviews") or []
        photo_indices = [i for i, r in enumerate(revs) if r.get("photos")]
        text_indices = [i for i, r in enumerate(revs) if not r.get("photos")]

        featured_idx = photo_indices[0] if photo_indices else (0 if revs else None)
        if text_indices:
            hero_idx = text_indices[0]
        elif len(revs) > 1:
            hero_idx = 1 if featured_idx == 0 else 0
        else:
            hero_idx = featured_idx

        lead["featuredReviewIdx"] = featured_idx
        lead["heroReviewIdx"] = hero_idx

        # 3. Assign strictly unique reviewer quotes across Standards (never repeating Hero author!)
        used_authors = set()
        if hero_idx is not None and hero_idx < len(revs):
            used_authors.add((revs[hero_idx].get("author") or "").strip())

        for p in lead.get("pains") or []:
            kws = PAIN_KEYWORDS.get(p.get("key", ""), [])
            match = find_unique_quote(revs, kws, used_authors)
            if match:
                p["proofAuthor"], p["proofQuote"] = match
                used_authors.add(match[0])
            else:
                p["proofAuthor"] = None
                p["proofQuote"] = None

    LEADS_FILE.write_text(json.dumps(leads, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"SUCCESS: Enriched all {len(leads)} leads with unique company copy ({len(unique_subs)} distinct Hero descriptions) & deduplicated quotes!")


if __name__ == "__main__":
    main()
