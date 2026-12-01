"""
NLP & Review Analyzer for Contractor Filtering:
1. Average Ticket Filter (> $2500):
   - Extracts explicit price mentions ($3,500, $5k, etc.)
   - Evaluates project scope keywords (french drain installation, excavation, catch basins vs minor unclogging/cleaning)
   - Calculates estimated average ticket and pass/fail flag.
2. Team vs Solo Contractor Filter:
   - Distinguishes multi-person crews from solo operators/handymen
   - Detects crew mentions, foreman, trucks, machinery vs "he came alone", "one man show".
"""

import re
import os
from typing import List, Dict, Any, Optional


# Price extraction patterns
PRICE_PATTERNS = [
    r'\$\s?([0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{2})?)',           # $3,500 or $3500
    r'\b([0-9]{1,3}(?:,[0-9]{3})*)\s?(?:dollars|bucks)\b',        # 3500 dollars
    r'\$\s?([0-9]+(?:\.[0-9]+)?)\s?[kK]\b',                       # $3.5k, $5k
    r'\b([0-9]+(?:\.[0-9]+)?)\s?[kK]\s?(?:dollars|bucks)?\b',     # 4k, 5k dollars
]

# Keywords that indicate major asphalt sealcoating & paving projects (typically > $2,500 - $15,000+)
HIGH_TICKET_KEYWORDS = [
    "sealcoating", "seal coating", "sealcoat", "seal coat", "asphalt sealcoating",
    "blacktop sealcoating", "driveway sealing", "driveway sealcoating", "slurry seal",
    "asphalt paving", "paving contractor", "driveway paving", "parking lot paving",
    "small paving", "commercial paving", "residential paving", "repave", "repaving",
    "asphalt repair", "asphalt patching", "pothole repair", "crack filling", "crack sealing",
    "hot rubberized crack", "hot rubber", "asphalt overlay", "resurfacing", "asphalt resurfacing",
    "milling", "asphalt milling", "blacktop", "tarmac", "infrared repair", "infrared asphalt",
    "parking lot", "striping", "line striping", "pavement markings", "speed bump",
    "curb repair", "concrete curb", "hot mix asphalt", "asphalt installation", "grading",
    "excavation", "roller", "asphalt roller", "paver", "skid steer", "bobcat", "dump truck"
]

# Keywords that indicate low-ticket minor repairs/maintenance (< $500 - $1,500)
LOW_TICKET_KEYWORDS = [
    "gutter cleaning", "cleaned gutter", "mowing", "lawn care", "lawn service",
    "power washing fence", "pressure wash house", "sprinkler head", "aeration",
    "leaf removal", "sprayed weeds", "handyman quick fix", "minor repair"
]

# Keywords indicating an organized crew/team
TEAM_KEYWORDS = [
    r'\bcrew\b', r'\bcrews\b', r'\bteam\b', r'\bteams\b',
    r'\bforeman\b', r'\bworkers\b', r'\bthe guys\b', r'\btechnicians\b',
    r'\bstaff\b', r'\bsupervisor\b', r'\bproject manager\b',
    r'\btrucks\b', r'\bmachinery\b', r'\bheavy equipment\b',
    r'\bexcavator\b', r'\bbobcat\b', r'\btwo men\b', r'\bthree men\b',
    r'\b4 men\b', r'\b3 men\b', r'\bwhole crew\b', r'\bthe crew arrived\b',
    r'\bhardworking crew\b', r'\bthey worked\b', r'\bthey arrived\b',
    r'\bthe team was\b', r'\bthe crew was\b', r'\bgroup of guys\b'
]

# Keywords indicating a single solo operator / one-man band
SOLO_KEYWORDS = [
    r'\bby himself\b', r'\bworked alone\b', r'\bone man show\b',
    r'\bjust him\b', r'\bonly him\b', r'\bhe came alone\b',
    r'\bhe worked alone\b', r'\bhe did it all himself\b',
    r'\bone man operation\b', r'\bsolo contractor\b', r'\bjust one guy\b'
]


def extract_prices_from_text(text: str) -> List[float]:
    """Extracts dollar amounts mentioned in a review text."""
    if not text:
        return []
    prices = []

    # Pattern for $X, $XX, $XXX, $X,XXX, $XXXXX (with optional cents)
    matches_num = re.findall(r'\$\s?([0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{2})?|\b[0-9]{2,6}(?:\.[0-9]{2})?)\b', text)
    for m in matches_num:
        try:
            val = float(m.replace(',', ''))
            if 50 <= val <= 100000:
                prices.append(val)
        except ValueError:
            pass

    # Pattern for $Xk or $X.Xk (e.g. $4k, $5.5k)
    matches_k = re.findall(r'\$\s?([0-9]+(?:\.[0-9]+)?)\s?[kK]\b', text)
    for m in matches_k:
        try:
            val = float(m) * 1000.0
            if 500 <= val <= 100000:
                prices.append(val)
        except ValueError:
            pass

    return list(set(prices))


def analyze_company_reviews(reviews: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Analyzes all reviews for a contractor company to evaluate:
    1. Average ticket estimate (> $2500)
    2. Team vs Solo classification
    """
    all_extracted_prices = []
    high_ticket_mentions = 0
    low_ticket_mentions = 0
    team_signals_count = 0
    solo_signals_count = 0
    sample_team_quotes = []
    sample_price_quotes = []

    total_reviews = len(reviews)
    if total_reviews == 0:
        return {
            "estimated_avg_ticket": 0,
            "passed_ticket_filter": False,
            "extracted_prices": [],
            "avg_explicit_price": 0,
            "is_team": False,
            "team_confidence": 0.0,
            "team_mentions_count": 0,
            "solo_mentions_count": 0,
            "sample_team_quotes": [],
            "sample_price_quotes": [],
            "summary_reason": "No reviews available"
        }

    for rev in reviews:
        text = rev.get("text", "") or ""
        lower_text = text.lower()
        if not lower_text:
            continue

        # 1. Price analysis
        prices = extract_prices_from_text(text)
        if prices:
            all_extracted_prices.extend(prices)
            sample_price_quotes.append(f"${int(prices[0])}: '{text[:120]}...'")

        for kw in HIGH_TICKET_KEYWORDS:
            if kw in lower_text:
                high_ticket_mentions += 1
                break

        for kw in LOW_TICKET_KEYWORDS:
            if kw in lower_text:
                low_ticket_mentions += 1
                break

        # 2. Team vs Solo analysis
        has_team = False
        for pattern in TEAM_KEYWORDS:
            if re.search(pattern, lower_text):
                team_signals_count += 1
                has_team = True
                if len(sample_team_quotes) < 3:
                    snippet = text.strip().replace("\n", " ")
                    if len(snippet) > 150:
                        snippet = snippet[:150] + "..."
                    sample_team_quotes.append(snippet)
                break

        if not has_team:
            for pattern in SOLO_KEYWORDS:
                if re.search(pattern, lower_text):
                    solo_signals_count += 1
                    break

    # Calculate average ticket
    # In French drain & yard drainage, industry average is $3,500 - $8,500.
    # If explicit prices were found:
    if all_extracted_prices:
        avg_explicit_price = sum(all_extracted_prices) / len(all_extracted_prices)
        estimated_avg_ticket = avg_explicit_price
    else:
        avg_explicit_price = 0
        # Estimate based on scope
        # If primarily asphalt sealcoating, paving, resurfacing installations and not cheap maintenance:
        scope_ratio = high_ticket_mentions / max(1, (high_ticket_mentions + low_ticket_mentions))
        if scope_ratio >= 0.7 and high_ticket_mentions >= 3:
            # High probability of full scale asphalt paving/sealcoating projects ($3,500 baseline benchmark)
            estimated_avg_ticket = 3500.0
        elif scope_ratio >= 0.5 or high_ticket_mentions >= 2:
            estimated_avg_ticket = 2800.0
        elif high_ticket_mentions >= 1:
            estimated_avg_ticket = 2600.0
        elif low_ticket_mentions > high_ticket_mentions:
            estimated_avg_ticket = 1200.0
        else:
            estimated_avg_ticket = 2600.0

    passed_ticket_filter = estimated_avg_ticket >= 2500.0

    # Team vs Solo decision
    # If reviews consistently mention crew, foreman, workers, team:
    team_ratio = team_signals_count / max(1, total_reviews)
    is_team = False
    team_confidence = 0.0

    if team_signals_count >= 2 and team_signals_count >= solo_signals_count * 2:
        is_team = True
        team_confidence = min(1.0, 0.5 + (team_signals_count / 10.0))
    elif team_signals_count >= 1 and solo_signals_count == 0:
        is_team = True
        team_confidence = 0.65
    elif solo_signals_count >= 2 and team_signals_count <= 1:
        is_team = False
        team_confidence = 0.1
    else:
        # Default heuristic: if team mentioned at least once and company has 17+ reviews
        is_team = (team_signals_count > 0 and solo_signals_count == 0)
        team_confidence = 0.5 if is_team else 0.3

    return {
        "estimated_avg_ticket": round(estimated_avg_ticket, 2),
        "passed_ticket_filter": passed_ticket_filter,
        "extracted_prices": all_extracted_prices,
        "avg_explicit_price": round(avg_explicit_price, 2) if avg_explicit_price else None,
        "high_ticket_mentions": high_ticket_mentions,
        "low_ticket_mentions": low_ticket_mentions,
        "is_team": is_team,
        "team_confidence": round(team_confidence, 2),
        "team_mentions_count": team_signals_count,
        "solo_mentions_count": solo_signals_count,
        "sample_team_quotes": sample_team_quotes,
        "sample_price_quotes": sample_price_quotes[:3]
    }
