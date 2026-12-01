"""
Website status and deficiency detector for Google Maps lead generation.

Filters contractors who meet any of the following 4 criteria:
1. No website (empty or not provided in Google Maps)
2. Broken or non-functional website (DNS failure, HTTP 4xx/5xx, connection timeout, SSL error, parked/expired domain)
3. Facebook page used as website (facebook.com, fb.me, fb.com)
4. Aggregator or free builder profile (Yelp, Angi, Thumbtack, HomeAdvisor, BBB, Houzz, business.site, etc.)
"""

import asyncio
import re
from typing import Optional, Tuple
from urllib.parse import urlparse
import aiohttp
from loguru import logger
from pydantic import BaseModel


FACEBOOK_DOMAINS = {
    "facebook.com",
    "www.facebook.com",
    "m.facebook.com",
    "web.facebook.com",
    "fb.com",
    "www.fb.com",
    "fb.me",
}

AGGREGATOR_DOMAINS = {
    # Major home improvement & service directories
    "yelp.com",
    "angi.com",
    "angieslist.com",
    "thumbtack.com",
    "homeadvisor.com",
    "bbb.org",
    "houzz.com",
    "porch.com",
    "yellowpages.com",
    "yellowbook.com",
    "superpages.com",
    "manta.com",
    "nextdoor.com",
    "bark.com",
    "buildzoom.com",
    "chamberofcommerce.com",
    "merchantcircle.com",
    "citysearch.com",
    "dexknows.com",
    "mapquest.com",
    "alignable.com",
    "judysbook.com",
    "local.com",
    "uspto.report",
    "zoominfo.com",
    "kompass.com",
    "spoke.com",
    "dandb.com",
}

FREE_BUILDER_DOMAINS = {
    # Free subdomains and basic profile builders
    "business.site",      # Google Business Profile website
    "google.com/business",
    "sites.google.com",
    "wixsite.com",        # Free Wix
    "weebly.com",         # Free Weebly
    "wordpress.com",      # Free WordPress subdomains
    "blogspot.com",
    "site123.me",
    "carrd.co",
    "godaddysites.com",   # Basic GoDaddy builder
    "strikingly.com",
    "mystrikingly.com",
    "squarespace.com",    # Subdomains on squarespace.com
    "webflow.io",
    "jimdosite.com",
    "canva.site",
    "linktr.ee",
    "linktree.com",
    "flowcode.com",
}

PARKED_DOMAIN_PHRASES = [
    "domain is for sale",
    "buy this domain",
    "hugedomains",
    "domain parking",
    "parked free",
    "godaddy parking",
    "domain may be for sale",
    "this domain has expired",
    "renew this domain",
    "account suspended",
    "default web site page",
    "cpanel default page",
    "inquire about this domain",
    "parked on",
    "sedo.com",
    "afternic.com",
    "dan.com",
    "under construction",
    "website is coming soon",
    "coming soon - check back soon",
]


class WebsiteCheckResult(BaseModel):
    url: str
    passed_filter: bool           # True if matches any of the 4 target criteria
    status_type: str             # "no_website", "broken", "facebook", "aggregator", "active_custom"
    status_code: Optional[int] = None
    final_url: Optional[str] = None
    details: str = ""


def _extract_domain(url: str) -> str:
    """Extracts root/subdomain from URL cleanly."""
    if not url:
        return ""
    if not url.startswith("http://") and not url.startswith("https://"):
        url = "https://" + url
    parsed = urlparse(url)
    domain = parsed.netloc.lower()
    if domain.startswith("www."):
        domain = domain[4:]
    return domain


def is_facebook_domain(domain: str) -> bool:
    """Checks if domain is a Facebook domain."""
    if not domain:
        return False
    return any(domain == fb or domain.endswith("." + fb) for fb in FACEBOOK_DOMAINS)


def is_aggregator_or_builder(domain: str) -> Tuple[bool, str]:
    """Checks if domain is an aggregator or free builder."""
    if not domain:
        return False, ""
    for agg in AGGREGATOR_DOMAINS:
        if domain == agg or domain.endswith("." + agg):
            return True, f"Aggregator directory ({agg})"
    for builder in FREE_BUILDER_DOMAINS:
        if domain == builder or domain.endswith("." + builder):
            return True, f"Free website builder ({builder})"
    return False, ""


def check_parked_content(text: str) -> Tuple[bool, str]:
    """Checks if page body or title contains domain parking/for-sale markers."""
    text_lower = text[:5000].lower()
    for phrase in PARKED_DOMAIN_PHRASES:
        if phrase in text_lower:
            return True, f"Parked/for-sale domain marker detected: '{phrase}'"
    return False, ""


async def evaluate_website_async(url: Optional[str], session: Optional[aiohttp.ClientSession] = None) -> WebsiteCheckResult:
    """
    Evaluates website URL against the 4 target criteria:
    1. No website
    2. Broken or non-functional
    3. Facebook page
    4. Aggregator or free builder
    """
    raw_url = (url or "").strip()

    # Rule 1: No website provided
    if not raw_url:
        return WebsiteCheckResult(
            url="",
            passed_filter=True,
            status_type="no_website",
            details="No website listed on Google Maps",
        )

    # Clean domain
    initial_domain = _extract_domain(raw_url)

    # Rule 3: Direct Facebook link
    if is_facebook_domain(initial_domain):
        return WebsiteCheckResult(
            url=raw_url,
            passed_filter=True,
            status_type="facebook",
            final_url=raw_url,
            details=f"Facebook page bound to profile ({initial_domain})",
        )

    # Rule 4: Direct Aggregator or Builder link
    is_agg, agg_reason = is_aggregator_or_builder(initial_domain)
    if is_agg:
        return WebsiteCheckResult(
            url=raw_url,
            passed_filter=True,
            status_type="aggregator",
            final_url=raw_url,
            details=agg_reason,
        )

    # Format URL with protocol if missing
    test_url = raw_url
    if not test_url.startswith("http://") and not test_url.startswith("https://"):
        test_url = "https://" + test_url

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }

    # Verify site accessibility via HTTP request
    created_session = False
    if session is None:
        timeout = aiohttp.ClientTimeout(total=8, connect=4)
        session = aiohttp.ClientSession(
            timeout=timeout,
            headers=headers,
            connector=aiohttp.TCPConnector(ssl=True), # Check real SSL
        )
        created_session = True

    try:
        try:
            async with session.get(test_url, allow_redirects=True) as response:
                final_url = str(response.url)
                final_domain = _extract_domain(final_url)
                status_code = response.status

                # Check if redirected to Facebook
                if is_facebook_domain(final_domain):
                    return WebsiteCheckResult(
                        url=raw_url,
                        passed_filter=True,
                        status_type="facebook",
                        status_code=status_code,
                        final_url=final_url,
                        details=f"Redirects to Facebook page ({final_domain})",
                    )

                # Check if redirected to Aggregator
                is_redir_agg, redir_agg_reason = is_aggregator_or_builder(final_domain)
                if is_redir_agg:
                    return WebsiteCheckResult(
                        url=raw_url,
                        passed_filter=True,
                        status_type="aggregator",
                        status_code=status_code,
                        final_url=final_url,
                        details=f"Redirects to {redir_agg_reason}",
                    )

                # Rule 2: HTTP error status (404, 410, 500, 502, 503, 504, etc.)
                if status_code in (404, 410, 500, 502, 503, 504):
                    return WebsiteCheckResult(
                        url=raw_url,
                        passed_filter=True,
                        status_type="broken",
                        status_code=status_code,
                        final_url=final_url,
                        details=f"HTTP server error status: {status_code}",
                    )

                # Check for parked domain markers in page content
                try:
                    content = await response.text(errors="ignore")
                    is_parked, parked_detail = check_parked_content(content)
                    if is_parked:
                        return WebsiteCheckResult(
                            url=raw_url,
                            passed_filter=True,
                            status_type="broken",
                            status_code=status_code,
                            final_url=final_url,
                            details=parked_detail,
                        )
                except Exception:
                    pass

                # If status is 200, 301, 302, 403 (e.g. Cloudflare protected) and not parked -> Active custom website
                return WebsiteCheckResult(
                    url=raw_url,
                    passed_filter=False,
                    status_type="active_custom",
                    status_code=status_code,
                    final_url=final_url,
                    details=f"Active custom website (HTTP {status_code})",
                )

        except aiohttp.ClientSSLError as ssl_err:
            # SSL Certificate failed/expired -> Broken
            return WebsiteCheckResult(
                url=raw_url,
                passed_filter=True,
                status_type="broken",
                details=f"SSL certificate error / invalid HTTPS ({str(ssl_err)[:80]})",
            )
        except aiohttp.ClientConnectorError as conn_err:
            # DNS lookup failed or host unreachable -> Broken
            return WebsiteCheckResult(
                url=raw_url,
                passed_filter=True,
                status_type="broken",
                details=f"Connection failed / DNS NXDOMAIN ({str(conn_err)[:80]})",
            )
        except asyncio.TimeoutError:
            # Timeout -> Unresponsive / Broken
            return WebsiteCheckResult(
                url=raw_url,
                passed_filter=True,
                status_type="broken",
                details="Request timed out after 8 seconds (unresponsive host)",
            )
        except Exception as e:
            return WebsiteCheckResult(
                url=raw_url,
                passed_filter=True,
                status_type="broken",
                details=f"Network error ({type(e).__name__}: {str(e)[:80]})",
            )
    finally:
        if created_session:
            await session.close()


def evaluate_website(url: Optional[str]) -> WebsiteCheckResult:
    """Synchronous helper for evaluate_website_async."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import nest_asyncio
            nest_asyncio.apply()
            return loop.run_until_complete(evaluate_website_async(url))
        else:
            return asyncio.run(evaluate_website_async(url))
    except Exception:
        return asyncio.run(evaluate_website_async(url))
