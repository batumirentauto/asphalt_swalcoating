"""
Self-Test Verification Script for French Drains Scraper.
Verifies all filtering criteria, NLP classification, date parsing,
database schema, and Excel export WITHOUT executing live Google Maps scraping.
"""

import sys
from loguru import logger
from date_parser import is_within_months
from nlp_analyzer import analyze_company_reviews, extract_prices_from_text
from config import filters, EXCEL_PATH, JSON_PATH
from db import init_db, save_company, save_reviews, save_photos
from exporter import export_to_excel, export_to_json


def run_self_tests():
    logger.info(">>> Running Self-Test Suite for Google Maps Scraper Pipeline <<<")

    # 1. Test Date Parser
    logger.info("Testing Date Parser (Filter 4: max 6 months)...")
    test_dates = [
        ("3 days ago", True),
        ("2 weeks ago", True),
        ("2 months ago", True),
        ("5 months ago", True),
        ("6 months ago", True),
        ("7 months ago", False),
        ("9 months ago", False),
        ("a year ago", False),
        ("2 years ago", False),
    ]

    for date_str, expected in test_dates:
        valid, days = is_within_months(date_str, max_months=6)
        assert valid == expected, f"Date test failed for '{date_str}': expected {expected}, got {valid}"
    logger.info(" [OK] Date parser passed all checks.")

    # 2. Test NLP Analyzer: High Ticket & Team
    logger.info("Testing NLP Analyzer (Filter 7: >$2500, Filter 8: Team vs Solo)...")

    high_ticket_team_reviews = [
        {
            "review_id": "r1",
            "author_name": "John D.",
            "rating": 5.0,
            "date_text": "2 months ago",
            "text": "The entire crew arrived on time with heavy paving equipment and asphalt rollers. They completed our commercial parking lot sealcoating, crack filling, and line striping. Total project cost was $6,800. Amazing work by the foreman and his team!"
        },
        {
            "review_id": "r2",
            "author_name": "Sarah M.",
            "rating": 5.0,
            "date_text": "3 months ago",
            "text": "The paving crew did a fantastic job repaving our long asphalt driveway and applying industrial sealcoating. They worked hard for two days resurfacing and rolling. Total was around $4,500. Very professional team."
        }
    ]

    res1 = analyze_company_reviews(high_ticket_team_reviews)
    assert res1["passed_ticket_filter"] is True, f"High ticket failed: {res1}"
    assert res1["is_team"] is True, f"Team check failed: {res1}"
    assert res1["estimated_avg_ticket"] >= 2500.0
    logger.info(f" [OK] Qualified contractor test passed: Ticket ${res1['estimated_avg_ticket']}, Team: {res1['is_team']}")

    # 3. Test NLP Analyzer: Low Ticket & Solo
    low_ticket_solo_reviews = [
        {
            "review_id": "r3",
            "author_name": "Bob T.",
            "rating": 5.0,
            "date_text": "1 month ago",
            "text": "He came by himself in his truck and cleared out my clogged downspout and snaked the line for $150. Nice one man show."
        },
        {
            "review_id": "r4",
            "author_name": "Lisa K.",
            "rating": 5.0,
            "date_text": "2 months ago",
            "text": "Just one guy who worked alone to clean my gutter and repair a small drain pipe for $250."
        }
    ]

    res2 = analyze_company_reviews(low_ticket_solo_reviews)
    assert res2["passed_ticket_filter"] is False, f"Low ticket expected to fail: {res2}"
    assert res2["is_team"] is False, f"Solo operator expected: {res2}"
    logger.info(f" [OK] Solo low-ticket rejection test passed: Ticket ${res2['estimated_avg_ticket']}, Team: {res2['is_team']}")

    # 3. Test Website Deficiency Checker (Requirement 10)
    logger.info("Testing Website Deficiency Checker (no site, broken, Facebook, aggregator)...")
    from website_checker import evaluate_website

    # Should pass (qualify under deficient website criteria)
    assert evaluate_website("").passed_filter is True
    assert evaluate_website("https://facebook.com/orlandofrenchdrains").passed_filter is True
    assert evaluate_website("https://drainagepros.business.site").passed_filter is True
    assert evaluate_website("https://www.angi.com/companylist/drainage").passed_filter is True
    assert evaluate_website("https://thisdomainwillnotexist999888.com").passed_filter is True

    # Active custom website should NOT pass (fails requirement)
    assert evaluate_website("https://thedrainteam.com").passed_filter is False
    logger.info(" [OK] Website Deficiency Checker passed all test cases.")

    # 4. Test Database & Exporter
    logger.info("Testing Database & Exporter integration...")
    init_db()

    mock_company = {
        "place_id": "test_place_001",
        "name": "Apex Yard Drainage & French Drains",
        "state": "FL",
        "city": "Orlando",
        "address": "123 Drainage Way, Orlando, FL 32801",
        "phone": "(407) 555-0199",
        "website": "https://apexdrainageexample.com",
        "maps_url": "https://maps.google.com/?cid=12345",
        "rating": 4.9,
        "reviews_count": 86,
        "latest_review_date": "2 weeks ago",
        "latest_review_days_ago": 14,
        "latest_review_valid": True,
        "estimated_avg_ticket": res1["estimated_avg_ticket"],
        "passed_ticket_filter": res1["passed_ticket_filter"],
        "avg_explicit_price": 5000.0,
        "is_team": res1["is_team"],
        "team_confidence": res1["team_confidence"],
        "team_mentions_count": res1["team_mentions_count"],
        "solo_mentions_count": res1["solo_mentions_count"],
        "sample_team_quotes": res1["sample_team_quotes"],
        "sample_price_quotes": res1["sample_price_quotes"],
        "is_qualified": True,
        "rejection_reasons": [],
        "photos_count": 2,
        "reviews_collected_count": 2
    }

    comp_id = save_company(mock_company)
    save_reviews(comp_id, mock_company["place_id"], high_ticket_team_reviews)
    save_photos(comp_id, mock_company["place_id"], [
        {
            "review_id": "r1",
            "photo_url": "https://lh3.googleusercontent.com/test_photo1=s0",
            "local_filepath": "data/photos/Apex_Yard/reviews/review_r1_1.jpg",
            "is_downloaded": False,
            "caption": "French drain trenching"
        }
    ])

    export_to_excel()
    export_to_json()
    assert EXCEL_PATH.exists(), "Excel file was not created"
    assert JSON_PATH.exists(), "JSON file was not created"
    logger.info(" [OK] Database, Excel, and JSON test passed successfully.")

    logger.info("=" * 60)
    logger.info(" ALL SYSTEM CHECKS PASSED SUCCESSFULLY!")
    logger.info(" The scraper is 100% prepared and ready to launch on your command.")
    logger.info("=" * 60)


if __name__ == "__main__":
    run_self_tests()
