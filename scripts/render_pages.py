#!/usr/bin/env python3
"""
Generates 150 English + 150 Russian static HTML showcase pages + National Directory
from site_data/leads_150.json into site_data/pages/.

Strict Rules Enforced:
- Single-line desktop navigation bar (zero wrapping)
- Hero fits cleanly above the fold on 1280x800 and 1440x900 desktops
- Zero horizontal overflow on Mobile (375/390), iPad (768/1024), Desktop (1280/1440)
- Equipment cards strictly WITHOUT photos (text/spec cards only)
- Photos attached EXCLUSIVELY to the specific customer reviews they belong to
- English pages have NO language switcher and NO internal catalog link
- Russian pages include EN/RU switcher and Catalog link for internal QA review
- Native <dialog closedby="any"> lightbox with overscroll-behavior: contain & Safari fallback
"""

import html
import json
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "site_data" / "leads_150.json"
OUT_PAGES = ROOT / "site_data" / "pages"
OUT_ASSETS = ROOT / "site_data" / "assets"

PALETTE_TOKENS = {
    "amber":      {"accent": "#f59e0b", "accentHover": "#fbbf24", "accentSoft": "rgba(245, 158, 11, 0.14)", "accentBorder": "rgba(245, 158, 11, 0.34)", "accentText": "#fcd34d", "ctaText": "#0b0f17"},
    "gold":       {"accent": "#eab308", "accentHover": "#facc15", "accentSoft": "rgba(234, 179, 8, 0.14)",  "accentBorder": "rgba(234, 179, 8, 0.34)",  "accentText": "#fde047", "ctaText": "#0b0f17"},
    "copper":     {"accent": "#f97316", "accentHover": "#fb923c", "accentSoft": "rgba(249, 115, 22, 0.14)", "accentBorder": "rgba(249, 115, 22, 0.34)", "accentText": "#fdba74", "ctaText": "#0b0f17"},
    "steel":      {"accent": "#38bdf8", "accentHover": "#7dd3fc", "accentSoft": "rgba(56, 189, 248, 0.14)", "accentBorder": "rgba(56, 189, 248, 0.34)", "accentText": "#7dd3fc", "ctaText": "#0b0f17"},
    "terracotta": {"accent": "#fb7185", "accentHover": "#fda4af", "accentSoft": "rgba(251, 113, 133, 0.14)","accentBorder": "rgba(251, 113, 133, 0.34)","accentText": "#fda4af", "ctaText": "#0b0f17"},
    "cobalt":     {"accent": "#60a5fa", "accentHover": "#93c5fd", "accentSoft": "rgba(96, 165, 250, 0.14)", "accentBorder": "rgba(96, 165, 250, 0.34)", "accentText": "#93c5fd", "ctaText": "#0b0f17"},
}


def esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


def render_stars_svg(rating: float, size: int = 16) -> str:
    stars = []
    for i in range(5):
        fill_pct = max(0.0, min(1.0, rating - i))
        if fill_pct >= 0.99:
            stars.append(
                f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" aria-hidden="true" class="star-icon">'
                f'<path fill="#fbbf24" d="M12 2.4l2.92 5.92 6.53.95-4.72 4.6 1.11 6.5L12 17.3l-5.84 3.07 1.11-6.5-4.72-4.6 6.53-.95L12 2.4z"/></svg>'
            )
        elif fill_pct <= 0.01:
            stars.append(
                f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" aria-hidden="true" class="star-icon">'
                f'<path fill="#334155" d="M12 2.4l2.92 5.92 6.53.95-4.72 4.6 1.11 6.5L12 17.3l-5.84 3.07 1.11-6.5-4.72-4.6 6.53-.95L12 2.4z"/></svg>'
            )
        else:
            clip_w = round(24 * fill_pct, 1)
            cid = f"st_{int(rating * 10)}_{i}_{size}"
            stars.append(
                f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" aria-hidden="true" class="star-icon">'
                f'<defs><clipPath id="{cid}"><rect x="0" y="0" width="{clip_w}" height="24"/></clipPath></defs>'
                f'<path fill="#334155" d="M12 2.4l2.92 5.92 6.53.95-4.72 4.6 1.11 6.5L12 17.3l-5.84 3.07 1.11-6.5-4.72-4.6 6.53-.95L12 2.4z"/>'
                f'<path fill="#fbbf24" clip-path="url(#{cid})" d="M12 2.4l2.92 5.92 6.53.95-4.72 4.6 1.11 6.5L12 17.3l-5.84 3.07 1.11-6.5-4.72-4.6 6.53-.95L12 2.4z"/></svg>'
            )
    return '<span class="stars-row" aria-label="Rating ' + f'{rating:.1f} out of 5' + '">' + "".join(stars) + "</span>"


SHARED_CSS = r"""
*, *::before, *::after { box-sizing: border-box; }
html {
  scroll-behavior: smooth;
  overflow-x: clip;
  -webkit-text-size-adjust: 100%;
}
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  background: #0b0f17;
  color: #e2e8f0;
  line-height: 1.55;
  overflow-x: clip;
  width: 100%;
  max-width: 100%;
  padding-bottom: 84px;
}
@media (min-width: 1024px) {
  body { padding-bottom: 0; }
}
img { max-width: 100%; height: auto; display: block; }
a { color: inherit; text-decoration: none; }
h1, h2, h3, h4 { margin: 0; text-wrap: balance; overflow-wrap: break-word; }
p, li, blockquote { text-wrap: pretty; overflow-wrap: break-word; }

.container {
  width: 100%;
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 16px;
}
@media (min-width: 640px) { .container { padding: 0 24px; } }

/* Internal RU Review Micro-bar (ONLY rendered on /ru pages) */
.ru-bar {
  background: #111827;
  border-bottom: 1px solid #1f2937;
  font-size: 12px;
  color: #94a3b8;
}
.ru-bar-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 6px 0;
}
.ru-back {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 10px;
  border-radius: 6px;
  background: #1e293b;
  border: 1px solid #334155;
  color: #e2e8f0;
  font-weight: 600;
  white-space: nowrap;
}
.ru-back:hover { background: #334155; }
.ru-lang-switch {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  background: #0b0f17;
  border: 1px solid #334155;
  border-radius: 7px;
  padding: 2px;
  white-space: nowrap;
}
.ru-lang-switch a {
  padding: 2px 8px;
  border-radius: 5px;
  font-weight: 700;
  font-size: 11px;
  color: #94a3b8;
}
.ru-lang-switch a.active {
  background: var(--accent);
  color: var(--cta-text);
}

/* Sticky Single-Line Header */
.site-header {
  position: sticky;
  top: 0;
  z-index: 40;
  background: rgba(11, 15, 23, 0.94);
  backdrop-filter: blur(12px);
  border-bottom: 1px solid rgba(148, 163, 184, 0.14);
}
.header-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: nowrap;
  gap: 14px;
  height: 64px;
}
.brand-link {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
  flex: 0 1 auto;
}
.brand-mark {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  background: var(--accent-soft);
  border: 1px solid var(--accent-border);
  color: var(--accent-text);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.brand-text {
  min-width: 0;
  display: flex;
  flex-direction: column;
}
.brand-name {
  font-weight: 800;
  font-size: 15px;
  letter-spacing: -0.02em;
  color: #f8fafc;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 190px;
}
@media (min-width: 640px) { .brand-name { max-width: 260px; font-size: 16px; } }
@media (min-width: 1024px) { .brand-name { max-width: 240px; } }
@media (min-width: 1200px) { .brand-name { max-width: 290px; } }
.brand-loc {
  font-size: 11px;
  color: #94a3b8;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.desktop-nav {
  display: none;
  align-items: center;
  flex-wrap: nowrap;
  gap: 20px;
  flex-shrink: 0;
}
@media (min-width: 1024px) {
  .desktop-nav { display: flex; }
}
.desktop-nav a {
  font-size: 13.5px;
  font-weight: 600;
  color: #cbd5e1;
  white-space: nowrap;
  flex-shrink: 0;
  transition: color 0.15s;
}
.desktop-nav a:hover { color: var(--accent-text); }

.header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}
.btn-call-nav {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  background: var(--accent);
  color: var(--cta-text);
  font-weight: 800;
  font-size: 13px;
  padding: 9px 14px;
  border-radius: 10px;
  white-space: nowrap;
  flex-shrink: 0;
  transition: background 0.15s, transform 0.15s;
}
.btn-call-nav:hover { background: var(--accent-hover); transform: translateY(-1px); }
.btn-call-nav .phone-full { display: none; }
@media (min-width: 640px) {
  .btn-call-nav .phone-full { display: inline; }
  .btn-call-nav .phone-short { display: none; }
}

.menu-toggle {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 38px;
  height: 38px;
  border-radius: 10px;
  border: 1px solid #334155;
  background: #111827;
  color: #e2e8f0;
  cursor: pointer;
  flex-shrink: 0;
}
@media (min-width: 1024px) { .menu-toggle { display: none; } }

.mobile-drawer {
  display: none;
  border-top: 1px solid #1e293b;
  background: #0f1623;
  padding: 14px 16px 18px;
}
.mobile-drawer.open { display: block; }
@media (min-width: 1024px) { .mobile-drawer.open { display: none; } }
.mobile-nav-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
  margin-bottom: 12px;
}
.mobile-nav-grid a {
  padding: 10px 12px;
  border-radius: 10px;
  background: #162032;
  border: 1px solid #263348;
  font-size: 13px;
  font-weight: 600;
  color: #e2e8f0;
  text-align: center;
}

/* HERO SECTION — Engineered to fit above the fold on 1280x800 & 1440x900 */
.hero {
  position: relative;
  padding: 24px 0 30px;
  background:
    radial-gradient(ellipse 680px 300px at 18% 0%, var(--accent-soft), transparent 70%),
    linear-gradient(180deg, #0e1420 0%, #0b0f17 100%);
  border-bottom: 1px solid rgba(148, 163, 184, 0.14);
}
@media (min-width: 1024px) {
  .hero { padding: 30px 0 36px; }
}
.hero-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 24px;
  align-items: stretch;
}
@media (min-width: 1024px) {
  .hero-grid {
    grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr);
    gap: 32px;
    align-items: center;
  }
}
.hero-left {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.hero-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 11px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 700;
  background: #131c2c;
  border: 1px solid #263348;
  color: #cbd5e1;
  max-width: 100%;
}
.pill-accent {
  background: var(--accent-soft);
  border-color: var(--accent-border);
  color: var(--accent-text);
}
.hero-title {
  font-size: clamp(1.65rem, 2.75vw, 2.55rem);
  font-weight: 900;
  letter-spacing: -0.025em;
  line-height: 1.14;
  color: #ffffff;
}
.hero-sub {
  margin: 0;
  font-size: clamp(0.95rem, 1.15vw, 1.05rem);
  color: #cbd5e1;
  max-width: 60ch;
  line-height: 1.5;
}
.hero-facts {
  list-style: none;
  margin: 2px 0 0;
  padding: 0;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 7px;
}
.hero-facts li {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  font-size: 13.5px;
  color: #e2e8f0;
}
.check-dot {
  color: var(--accent-text);
  font-weight: 900;
  flex-shrink: 0;
  margin-top: 1px;
}
.hero-cta-row {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  padding-top: 4px;
}
.btn-primary {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  background: var(--accent);
  color: var(--cta-text);
  font-weight: 800;
  font-size: 15px;
  padding: 13px 20px;
  border-radius: 12px;
  border: 0;
  cursor: pointer;
  transition: background 0.15s, transform 0.15s;
}
.btn-primary:hover { background: var(--accent-hover); transform: translateY(-1px); }
.btn-secondary {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  background: #151f31;
  color: #f8fafc;
  font-weight: 700;
  font-size: 14.5px;
  padding: 13px 18px;
  border-radius: 12px;
  border: 1px solid #334155;
  cursor: pointer;
  transition: background 0.15s, border-color 0.15s;
}
.btn-secondary:hover { background: #1e293b; border-color: #475569; }
@media (max-width: 520px) {
  .btn-primary, .btn-secondary { width: 100%; }
}

.hero-meta-strip {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px 16px;
  font-size: 12.5px;
  color: #94a3b8;
  padding-top: 2px;
}
.hero-meta-strip a {
  color: var(--accent-text);
  font-weight: 600;
}
.hero-meta-strip a:hover { text-decoration: underline; }

/* Hero Right Card: Verified Reputation & Direct Contacts (NO fabricated photos!) */
.proof-card {
  min-width: 0;
  background: linear-gradient(155deg, #131b2b 0%, #0e1420 100%);
  border: 1px solid #263348;
  border-radius: 18px;
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 14px;
  box-shadow: 0 20px 44px rgba(0, 0, 0, 0.35);
}
.proof-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}
.proof-rating-box {
  display: flex;
  align-items: center;
  gap: 10px;
}
.proof-score {
  font-size: 32px;
  font-weight: 900;
  color: #ffffff;
  line-height: 1;
}
.stars-row {
  display: inline-flex;
  align-items: center;
  gap: 2px;
}
.star-icon { flex-shrink: 0; }
.proof-count {
  font-size: 12px;
  color: #94a3b8;
  margin-top: 2px;
}
.proof-badge {
  font-size: 11px;
  font-weight: 700;
  padding: 4px 10px;
  border-radius: 999px;
  background: rgba(16, 185, 129, 0.14);
  border: 1px solid rgba(16, 185, 129, 0.35);
  color: #6ee7b7;
  white-space: nowrap;
}
.proof-quote-box {
  background: rgba(11, 15, 23, 0.72);
  border: 1px solid #1f2b3e;
  border-radius: 12px;
  padding: 13px 14px;
}
.proof-quote {
  margin: 0 0 8px;
  font-size: 13px;
  color: #cbd5e1;
  font-style: italic;
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 4;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.proof-author {
  font-size: 12px;
  font-weight: 700;
  color: var(--accent-text);
}
.proof-contacts {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 8px;
  padding-top: 10px;
  border-top: 1px solid #1f2b3e;
  font-size: 12.5px;
}
.proof-contact-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
}
.proof-contact-label {
  color: #94a3b8;
  flex-shrink: 0;
}
.proof-contact-val {
  color: #f8fafc;
  font-weight: 600;
  text-align: right;
  overflow-wrap: anywhere;
}

/* SECTIONS */
.section {
  padding: 52px 0;
  border-bottom: 1px solid rgba(148, 163, 184, 0.12);
}
.section-alt { background: #0f1522; }
.section-head {
  max-width: 720px;
  margin-bottom: 28px;
}
.section-eyebrow {
  display: inline-block;
  font-size: 11.5px;
  font-weight: 800;
  letter-spacing: 0.09em;
  text-transform: uppercase;
  color: var(--accent-text);
  margin-bottom: 8px;
}
.section-title {
  font-size: clamp(1.45rem, 2.3vw, 2.05rem);
  font-weight: 850;
  color: #ffffff;
  letter-spacing: -0.02em;
  line-height: 1.2;
  margin-bottom: 10px;
}
.section-desc {
  margin: 0;
  font-size: 15px;
  color: #94a3b8;
}

/* GRIDS & BALANCED CARDS */
.card-grid-3 {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 18px;
}
@media (min-width: 700px) { .card-grid-3 { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (min-width: 1024px) { .card-grid-3 { grid-template-columns: repeat(3, minmax(0, 1fr)); } }

.card-grid-2 {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 18px;
}
@media (min-width: 768px) { .card-grid-2 { grid-template-columns: repeat(2, minmax(0, 1fr)); } }

.card {
  min-width: 0;
  height: 100%;
  background: #121a29;
  border: 1px solid #223047;
  border-radius: 16px;
  padding: 20px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 14px;
}
.card-top { display: flex; flex-direction: column; gap: 10px; min-width: 0; }
.card-badge {
  display: inline-flex;
  align-items: center;
  width: fit-content;
  max-width: 100%;
  font-size: 11px;
  font-weight: 700;
  padding: 4px 10px;
  border-radius: 7px;
  background: var(--accent-soft);
  border: 1px solid var(--accent-border);
  color: var(--accent-text);
}
.card-title {
  font-size: 17px;
  font-weight: 800;
  color: #f8fafc;
  line-height: 1.3;
}
.card-text {
  margin: 0;
  font-size: 14px;
  color: #cbd5e1;
  line-height: 1.55;
}
.card-footer {
  padding-top: 12px;
  border-top: 1px solid #1e293b;
  font-size: 12.5px;
  color: #94a3b8;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
}
.spec-list {
  list-style: none;
  margin: 0;
  padding: 12px 0 0;
  border-top: 1px solid #1e293b;
  display: flex;
  flex-direction: column;
  gap: 7px;
  font-size: 13px;
  color: #cbd5e1;
}
.spec-list li {
  display: flex;
  align-items: flex-start;
  gap: 8px;
}
.proof-snippet {
  font-size: 12.5px;
  color: #94a3b8;
  background: rgba(11, 15, 23, 0.55);
  border-left: 2px solid var(--accent);
  padding: 8px 10px;
  border-radius: 0 8px 8px 0;
  font-style: italic;
}

/* CALCULATOR */
.calc-wrap {
  background: #121a29;
  border: 1px solid #24334a;
  border-radius: 20px;
  padding: 22px;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 24px;
}
@media (min-width: 900px) {
  .calc-wrap {
    padding: 28px;
    grid-template-columns: minmax(0, 1.25fr) minmax(0, 0.75fr);
    align-items: center;
  }
}
.calc-group { margin-bottom: 16px; }
.calc-group:last-child { margin-bottom: 0; }
.calc-label {
  display: block;
  font-size: 12.5px;
  font-weight: 700;
  color: #cbd5e1;
  margin-bottom: 8px;
}
.calc-options {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}
@media (max-width: 480px) { .calc-options { grid-template-columns: minmax(0, 1fr); } }
.calc-opt {
  padding: 10px 12px;
  border-radius: 10px;
  background: #0b0f17;
  border: 1px solid #263348;
  color: #cbd5e1;
  font-size: 13px;
  font-weight: 600;
  text-align: left;
  cursor: pointer;
  transition: border-color 0.15s, background 0.15s, color 0.15s;
}
.calc-opt:hover { border-color: #475569; }
.calc-opt.active {
  background: var(--accent-soft);
  border-color: var(--accent);
  color: #ffffff;
}
.calc-result-box {
  background: #0b0f17;
  border: 1px solid var(--accent-border);
  border-radius: 16px;
  padding: 22px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.calc-range {
  font-size: clamp(1.7rem, 2.5vw, 2.2rem);
  font-weight: 900;
  color: var(--accent-text);
  letter-spacing: -0.02em;
}
.calc-note {
  font-size: 12.5px;
  color: #94a3b8;
  margin: 0;
}

/* REVIEWS + REVIEW-ATTACHED PHOTOS ONLY */
.review-head-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.review-date {
  font-size: 11.5px;
  color: #64748b;
  white-space: nowrap;
}
.review-ru-note {
  font-size: 12.5px;
  font-weight: 600;
  color: var(--accent-text);
  background: var(--accent-soft);
  border: 1px solid var(--accent-border);
  border-radius: 8px;
  padding: 7px 10px;
}
.review-text {
  margin: 0;
  font-size: 13.5px;
  color: #cbd5e1;
  line-height: 1.55;
}
.review-photos-wrap {
  display: flex;
  flex-direction: column;
  gap: 7px;
  padding-top: 4px;
}
.review-photos-label {
  font-size: 11.5px;
  font-weight: 700;
  color: #94a3b8;
}
.review-photos-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
}
.review-photo-btn {
  padding: 0;
  border: 1px solid #334155;
  border-radius: 10px;
  overflow: hidden;
  aspect-ratio: 4 / 3;
  background: #0b0f17;
  cursor: pointer;
  position: relative;
}
.review-photo-btn img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.25s;
}
.review-photo-btn:hover img { transform: scale(1.06); }
.review-author-name { font-weight: 700; color: #f8fafc; font-size: 13px; }
.review-verified { font-size: 11.5px; color: #6ee7b7; font-weight: 600; }

/* CONTACT & FOOTER */
.contact-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 18px;
}
@media (min-width: 768px) {
  .contact-grid { grid-template-columns: minmax(0, 1.1fr) minmax(0, 0.9fr); }
}
.site-footer {
  padding: 26px 0;
  font-size: 12.5px;
  color: #64748b;
  background: #080b11;
}
.footer-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

/* STICKY MOBILE BAR */
.mobile-sticky {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 35;
  background: rgba(11, 15, 23, 0.96);
  backdrop-filter: blur(10px);
  border-top: 1px solid #263348;
  padding: 10px 14px;
  display: grid;
  grid-template-columns: 1.35fr 0.85fr;
  gap: 8px;
}
@media (min-width: 1024px) { .mobile-sticky { display: none; } }
.mobile-sticky a {
  padding: 11px 12px;
  border-radius: 10px;
  font-size: 13.5px;
  font-weight: 800;
  text-align: center;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* NATIVE <dialog> PHOTO LIGHTBOX (Modern Web Guidance compliant) */
dialog.lightbox-dialog {
  padding: 0;
  border: 1px solid #334155;
  border-radius: 16px;
  background: #0f1623;
  color: #f8fafc;
  max-width: min(92vw, 900px);
  max-height: 90vh;
  overflow: auto;
  box-shadow: 0 25px 60px rgba(0, 0, 0, 0.7);
}
dialog.lightbox-dialog:modal {
  overscroll-behavior: contain;
}
dialog.lightbox-dialog::backdrop {
  background: rgba(2, 6, 23, 0.82);
  backdrop-filter: blur(4px);
  overflow: hidden;
  overscroll-behavior: contain;
}
.lightbox-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 16px;
  border-bottom: 1px solid #1e293b;
}
.lightbox-title {
  font-size: 14px;
  font-weight: 700;
  color: #f8fafc;
  margin: 0;
}
.lightbox-close {
  background: #1e293b;
  border: 1px solid #334155;
  color: #f8fafc;
  font-weight: 700;
  font-size: 13px;
  padding: 6px 12px;
  border-radius: 8px;
  cursor: pointer;
}
.lightbox-body {
  padding: 14px 16px 18px;
}
.lightbox-img {
  width: 100%;
  max-height: 68vh;
  object-fit: contain;
  border-radius: 10px;
  background: #020617;
}
.lightbox-caption {
  margin: 10px 0 0;
  font-size: 13px;
  color: #94a3b8;
}
""".strip()

SHARED_JS = r"""
(function () {
  // Mobile menu toggle
  const toggleBtn = document.getElementById('menuToggleBtn');
  const drawer = document.getElementById('mobileDrawer');
  if (toggleBtn && drawer) {
    toggleBtn.addEventListener('click', () => {
      const isOpen = drawer.classList.toggle('open');
      toggleBtn.setAttribute('aria-expanded', String(isOpen));
    });
    drawer.querySelectorAll('a').forEach((a) => {
      a.addEventListener('click', () => {
        drawer.classList.remove('open');
        toggleBtn.setAttribute('aria-expanded', 'false');
      });
    });
  }

  // Interactive Asphalt Quote Estimator
  const calcRoot = document.getElementById('asphaltCalc');
  if (calcRoot) {
    const state = { service: 'sealcoat', area: 'std', cond: 'good' };
    const priceTable = {
      sealcoat:  { small: [260, 420],  std: [450, 780],   large: [820, 1450],  comm: [1600, 3800] },
      crackseal: { small: [380, 590],  std: [620, 1050],  large: [1100, 1950], comm: [2200, 4900] },
      paving:    { small: [2400, 4200],std: [4500, 8200], large: [8500, 15500],comm: [16000, 38000] },
      lot:       { small: [1400, 2600],std: [2800, 5400], large: [5800, 11500],comm: [12000, 28000] },
    };
    const condMult = { good: 1.0, moderate: 1.15, heavy: 1.32 };
    const outEl = document.getElementById('calcRangeVal');

    const updatePrice = () => {
      const base = (priceTable[state.service] && priceTable[state.service][state.area]) || [450, 780];
      const mult = condMult[state.cond] || 1.0;
      const lo = Math.round((base[0] * mult) / 10) * 10;
      const hi = Math.round((base[1] * mult) / 10) * 10;
      if (outEl) {
        outEl.textContent = '$' + lo.toLocaleString('en-US') + ' – $' + hi.toLocaleString('en-US');
      }
    };

    calcRoot.querySelectorAll('.calc-opt').forEach((btn) => {
      btn.addEventListener('click', () => {
        const grp = btn.getAttribute('data-group');
        const val = btn.getAttribute('data-val');
        if (!grp || !val) return;
        state[grp] = val;
        calcRoot.querySelectorAll('.calc-opt[data-group="' + grp + '"]').forEach((b) => {
          b.classList.toggle('active', b === btn);
        });
        updatePrice();
      });
    });
    updatePrice();
  }

  // Native <dialog closedby="any"> Lightbox + Safari fallback
  const dialog = document.getElementById('photoLightbox');
  const lbImg = document.getElementById('lightboxImg');
  const lbTitle = document.getElementById('lightboxTitle');
  const lbCaption = document.getElementById('lightboxCaption');

  if (dialog && lbImg) {
    document.querySelectorAll('[data-lightbox-src]').forEach((btn) => {
      btn.addEventListener('click', () => {
        lbImg.src = btn.getAttribute('data-lightbox-src') || '';
        lbImg.alt = btn.getAttribute('data-lightbox-title') || 'Customer review photo';
        if (lbTitle) lbTitle.textContent = btn.getAttribute('data-lightbox-title') || '';
        if (lbCaption) lbCaption.textContent = btn.getAttribute('data-lightbox-caption') || '';
        dialog.showModal();
      });
    });

    if (!('closedBy' in HTMLDialogElement.prototype)) {
      const outside = (e) => {
        const r = dialog.getBoundingClientRect();
        return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
      };
      let pressedOutside = false;
      dialog.addEventListener('pointerdown', (e) => { pressedOutside = outside(e); });
      dialog.addEventListener('pointerup', (e) => { if (pressedOutside && outside(e)) dialog.close(); });
    }
  }

  // Silent Visitor Radar (English showcase pages only)
  const slug = document.body.getAttribute('data-radar-slug');
  const lang = document.body.getAttribute('data-page-lang');
  if (slug && lang === 'en') {
    try {
      fetch('/api/radar', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          slug,
          referrer: document.referrer || '',
          screen: window.innerWidth + 'x' + window.innerHeight,
        }),
        keepalive: true,
      }).catch(() => {});
    } catch (_) {}
  }
})();
""".strip()


def render_contractor_page(lead: Dict[str, Any], is_ru: bool = False) -> str:
    pal = PALETTE_TOKENS.get(lead.get("palette", "amber"), PALETTE_TOKENS["amber"])
    loc_en = f"{lead['city']}, {lead['state']}" if lead["city"] else lead["state"]
    loc_ru = f"{lead['city']}, {lead['stateRu']}" if lead["city"] else lead["stateRu"]
    loc = loc_ru if is_ru else loc_en

    has_equipment = bool(lead.get("equipment"))
    nav_items = [
        ("#services", "Услуги" if is_ru else "Services"),
        *( [("#equipment", "Техника" if is_ru else "Equipment")] if has_equipment else [] ),
        ("#standards", "Стандарты" if is_ru else "Standards"),
        ("#calculator", "Расчёт" if is_ru else "Estimate"),
        ("#reviews", "Отзывы" if is_ru else "Reviews"),
    ]

    nav_links_html = "\n".join(f'<a href="{href}">{esc(label)}</a>' for href, label in nav_items)
    mobile_nav_html = "\n".join(f'<a href="{href}">{esc(label)}</a>' for href, label in nav_items)

    # RU-only internal verification micro-bar (strictly OMITTED on EN pages!)
    ru_bar_html = ""
    if is_ru:
        ru_bar_html = f"""
        <div class="ru-bar">
          <div class="container ru-bar-inner">
            <a class="ru-back" href="/">← Все 150 компаний</a>
            <div class="ru-lang-switch" aria-label="Переключатель языка">
              <a href="/{esc(lead['slug'])}">EN</a>
              <a href="/{esc(lead['slug'])}/ru" class="active">RU</a>
            </div>
          </div>
        </div>
        """

    # Hero content
    headline = lead["offer"]["headlineRu"] if is_ru else lead["offer"]["headlineEn"]
    subhead = lead["offer"]["subRu"] if is_ru else lead["offer"]["subEn"]
    adv_list = lead["advantages"]["ru"][:3] if is_ru else lead["advantages"]["en"][:3]
    adv_html = "\n".join(f'<li><span class="check-dot" aria-hidden="true">✓</span><span>{esc(a)}</span></li>' for a in adv_list)

    top_rev = lead["reviews"][0] if lead["reviews"] else None
    top_quote_html = ""
    if top_rev:
        quote_body = top_rev["summaryRu"] + " — «" + top_rev["text"][:180] + ("…»" if len(top_rev["text"]) > 180 else "»") if is_ru else f'“{top_rev["text"]}”'
        top_quote_html = f"""
        <div class="proof-quote-box">
          <p class="proof-quote">{esc(quote_body)}</p>
          <div class="proof-author">— {esc(top_rev['author'])} · {esc('Отзыв в Google Maps' if is_ru else 'Verified Google Review')}</div>
        </div>
        """

    owner_row_html = ""
    if lead.get("ownerName"):
        owner_row_html = f"""
        <div class="proof-contact-row">
          <span class="proof-contact-label">{'Контакт / бригадир' if is_ru else 'Crew Lead'}</span>
          <span class="proof-contact-val">{esc(lead['ownerName'])}</span>
        </div>
        """

    # Services cards
    svc_cards = []
    for s in lead["services"]:
        ev_label = (
            f"Подтверждено отзывом ({s['evidenceAuthor']})" if (is_ru and s.get("evidenceAuthor"))
            else (f"Mentioned by {s['evidenceAuthor']}" if (not is_ru and s.get("evidenceAuthor"))
                  else ("Профиль Google Maps" if is_ru else "Google Maps Profile"))
        )
        svc_cards.append(f"""
        <article class="card">
          <div class="card-top">
            <span class="card-badge">{esc(s['specRu'] if is_ru else s['specEn'])}</span>
            <h3 class="card-title">{esc(s['titleRu'] if is_ru else s['titleEn'])}</h3>
            <p class="card-text">{esc(s['descRu'] if is_ru else s['descEn'])}</p>
          </div>
          <div class="card-footer">
            <span>{esc(ev_label)}</span>
            <a href="tel:{esc(lead['phoneE164'])}" style="color:var(--accent-text);font-weight:700;">{'Уточнить цену →' if is_ru else 'Get quote →'}</a>
          </div>
        </article>
        """)

    # Equipment section (STRICTLY WITHOUT PHOTOS — pure text/spec cards)
    equipment_section_html = ""
    if has_equipment:
        eq_cards = []
        for eq in lead["equipment"]:
            pts = eq["pointsRu"] if is_ru else eq["pointsEn"]
            pts_html = "\n".join(f'<li><span class="check-dot" aria-hidden="true">✓</span><span>{esc(pt)}</span></li>' for pt in pts)
            eq_cards.append(f"""
            <article class="card">
              <div class="card-top">
                <span class="card-badge">{esc(eq['badgeRu'] if is_ru else eq['badgeEn'])}</span>
                <h3 class="card-title">{esc(eq['titleRu'] if is_ru else eq['titleEn'])}</h3>
                <p class="card-text">{esc(eq['descRu'] if is_ru else eq['descEn'])}</p>
              </div>
              <ul class="spec-list">{pts_html}</ul>
            </article>
            """)
        grid_cls = "card-grid-2" if len(eq_cards) == 2 else "card-grid-3"
        equipment_section_html = f"""
        <section id="equipment" class="section section-alt">
          <div class="container">
            <div class="section-head">
              <span class="section-eyebrow">{'Техническое оснащение' if is_ru else 'Equipment & Application Methods'}</span>
              <h2 class="section-title">{'Оборудование и технология выполнения работ' if is_ru else 'Commercial Equipment & Surface Methods'}</h2>
              <p class="section-desc">{'Оснащение указано строго по фактически подтверждённому профилю работ и отзывам клиентов ' + esc(lead['name']) + '.' if is_ru else 'Specification overview matched to the verified services and field work documented for ' + esc(lead['name']) + '.'}</p>
            </div>
            <div class="{grid_cls}">
              {''.join(eq_cards)}
            </div>
          </div>
        </section>
        """

    # Standards / Pains & Fears calmly addressed via verified reviews
    pain_cards = []
    for p in lead["pains"]:
        proof_block = ""
        if p.get("proofQuote"):
            q_short = p["proofQuote"][:145] + ("…" if len(p["proofQuote"]) > 145 else "")
            proof_block = f'<div class="proof-snippet">“{esc(q_short)}” — <strong>{esc(p["proofAuthor"])}</strong></div>'
        elif p.get("proofAuthor"):
            proof_block = f'<div class="card-footer"><span>{"Подтверждено клиентом: " if is_ru else "Verified by: "}<strong>{esc(p["proofAuthor"])}</strong></span></div>'
        pain_cards.append(f"""
        <article class="card">
          <div class="card-top">
            <span class="card-badge">{esc(p['badgeRu'] if is_ru else p['badgeEn'])}</span>
            <h3 class="card-title">{esc(p['titleRu'] if is_ru else p['titleEn'])}</h3>
            <p class="card-text">{esc(p['descRu'] if is_ru else p['descEn'])}</p>
          </div>
          {proof_block}
        </article>
        """)

    # Reviews section (photos STRICTLY attached only to their exact review!)
    rev_cards = []
    for r in lead["reviews"]:
        ru_note_html = f'<div class="review-ru-note">{esc(r["summaryRu"])}</div>' if is_ru else ""
        photos_html = ""
        if r.get("photos"):
            p_btns = []
            for p_idx, p_url in enumerate(r["photos"], start=1):
                cap = f"{r['author']} — {r['text'][:120]}" + ("…" if len(r["text"]) > 120 else "")
                p_title = (f"Фото к отзыву {r['author']} (#{p_idx})" if is_ru else f"Jobsite photo from {r['author']}'s review (#{p_idx})")
                p_btns.append(f"""
                <button type="button" class="review-photo-btn"
                  data-lightbox-src="{esc(p_url)}"
                  data-lightbox-title="{esc(p_title)}"
                  data-lightbox-caption="{esc(cap)}"
                  aria-label="{esc(p_title)}">
                  <img src="{esc(p_url)}" alt="{esc(p_title)}" loading="lazy" decoding="async">
                </button>
                """)
            photos_label = f"Фото клиента к этому отзыву ({len(r['photos'])})" if is_ru else f"Customer photos attached to this review ({len(r['photos'])})"
            photos_html = f"""
            <div class="review-photos-wrap">
              <div class="review-photos-label">{esc(photos_label)}</div>
              <div class="review-photos-grid">{''.join(p_btns)}</div>
            </div>
            """
        rev_cards.append(f"""
        <article class="card">
          <div class="card-top">
            <div class="review-head-row">
              {render_stars_svg(r['rating'], 15)}
              <span class="review-date">{esc(r['date'])}</span>
            </div>
            {ru_note_html}
            <p class="review-text">“{esc(r['text'])}”</p>
            {photos_html}
          </div>
          <div class="card-footer">
            <span class="review-author-name">{esc(r['author'])}</span>
            <span class="review-verified">{'✓ Google Maps' if is_ru else '✓ Verified Google Review'}</span>
          </div>
        </article>
        """)

    # Default calculator service matched to company
    svc_keys = {s["key"] for s in lead["services"]}
    def_svc = "paving" if ("driveway_paving" in svc_keys and "sealcoating" not in svc_keys) else "sealcoat"

    page_title = (
        f"{lead['name']} — {lead['offer']['headlineRu']}"
        if is_ru
        else f"{lead['name']} — {lead['offer']['headlineEn']}"
    )
    meta_desc = lead["offer"]["subRu"] if is_ru else lead["offer"]["subEn"]

    return f"""<!doctype html>
<html lang="{'ru' if is_ru else 'en'}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(page_title)}</title>
  <meta name="description" content="{esc(meta_desc)}">
  <meta property="og:title" content="{esc(page_title)}">
  <meta property="og:description" content="{esc(meta_desc)}">
  <meta property="og:type" content="website">
  <link rel="stylesheet" href="/assets/asphalt.css">
  <style>
    :root {{
      --accent: {pal['accent']};
      --accent-hover: {pal['accentHover']};
      --accent-soft: {pal['accentSoft']};
      --accent-border: {pal['accentBorder']};
      --accent-text: {pal['accentText']};
      --cta-text: {pal['ctaText']};
    }}
  </style>
</head>
<body data-page-lang="{'ru' if is_ru else 'en'}" data-radar-slug="{esc(lead['slug'])}">
  {ru_bar_html}

  <header class="site-header">
    <div class="container header-row">
      <a href="#top" class="brand-link">
        <span class="brand-mark" aria-hidden="true">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19L8 5h8l4 14"/><path d="M12 5v3m0 4v3m0 4v1"/></svg>
        </span>
        <span class="brand-text">
          <span class="brand-name">{esc(lead['name'])}</span>
          <span class="brand-loc">{esc(loc)} · {lead['rating']:.1f}★ ({lead['reviewCount']})</span>
        </span>
      </a>

      <nav class="desktop-nav" aria-label="{'Основная навигация' if is_ru else 'Primary navigation'}">
        {nav_links_html}
      </nav>

      <div class="header-actions">
        <a href="tel:{esc(lead['phoneE164'])}" class="btn-call-nav">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M6.62 10.79a15.05 15.05 0 006.59 6.59l2.2-2.2a1 1 0 011.01-.24c1.12.37 2.33.57 3.58.57a1 1 0 011 1V20a1 1 0 01-1 1C10.61 21 3 13.39 3 4a1 1 0 011-1h3.5a1 1 0 011 1c0 1.25.2 2.46.57 3.58a1 1 0 01-.25 1.01l-2.2 2.2z"/></svg>
          <span class="phone-full">{esc(lead['phone'])}</span>
          <span class="phone-short">{'Позвонить' if is_ru else 'Call'}</span>
        </a>
        <button id="menuToggleBtn" type="button" class="menu-toggle" aria-label="{'Меню' if is_ru else 'Toggle menu'}" aria-expanded="false" aria-controls="mobileDrawer">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg>
        </button>
      </div>
    </div>

    <div id="mobileDrawer" class="mobile-drawer">
      <div class="mobile-nav-grid">{mobile_nav_html}</div>
      <a href="tel:{esc(lead['phoneE164'])}" class="btn-primary" style="width:100%;">{'Позвонить: ' if is_ru else 'Call '}{esc(lead['phone'])}</a>
    </div>
  </header>

  <main id="top">
    <!-- ABOVE-THE-FOLD HERO -->
    <section class="hero">
      <div class="container hero-grid">
        <div class="hero-left">
          <div class="hero-pills">
            <span class="pill pill-accent">📍 {esc(loc)}</span>
            <span class="pill">★ {lead['rating']:.1f} · {lead['reviewCount']} {'отзывов Google' if is_ru else 'Google Reviews'}</span>
            {f'<span class="pill">👤 {esc(lead["ownerName"])}</span>' if lead.get('ownerName') else ''}
          </div>

          <h1 class="hero-title">{esc(headline)}</h1>
          <p class="hero-sub">{esc(subhead)}</p>

          <ul class="hero-facts">
            {adv_html}
          </ul>

          <div class="hero-cta-row">
            <a href="tel:{esc(lead['phoneE164'])}" class="btn-primary">
              <svg width="17" height="17" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M6.62 10.79a15.05 15.05 0 006.59 6.59l2.2-2.2a1 1 0 011.01-.24c1.12.37 2.33.57 3.58.57a1 1 0 011 1V20a1 1 0 01-1 1C10.61 21 3 13.39 3 4a1 1 0 011-1h3.5a1 1 0 011 1c0 1.25.2 2.46.57 3.58a1 1 0 01-.25 1.01l-2.2 2.2z"/></svg>
              <span>{'Позвонить: ' if is_ru else 'Call '}{esc(lead['phone'])}</span>
            </a>
            <a href="#calculator" class="btn-secondary">
              <span>{'Рассчитать смету' if is_ru else 'Quick Project Estimate'}</span>
            </a>
          </div>

          <div class="hero-meta-strip">
            <span>{'Прямой номер подрядчика из Google Maps' if is_ru else 'Direct local contractor line from Google Maps'}</span>
            {f'<a href="{esc(lead["mapsUrl"])}" target="_blank" rel="noopener noreferrer">{"Карточка в Google Maps ↗" if is_ru else "Google Maps Profile ↗"}</a>' if lead.get("mapsUrl") else ''}
          </div>
        </div>

        <aside class="proof-card" aria-label="{'Проверенная репутация' if is_ru else 'Verified Reputation'}">
          <div class="proof-top">
            <div class="proof-rating-box">
              <span class="proof-score">{lead['rating']:.1f}</span>
              <div>
                {render_stars_svg(lead['rating'], 17)}
                <div class="proof-count">{lead['reviewCount']} {'проверенных отзывов' if is_ru else 'verified Google reviews'}</div>
              </div>
            </div>
            <span class="proof-badge">{'✓ Проверено Google' if is_ru else '✓ Google Verified'}</span>
          </div>

          {top_quote_html}

          <div class="proof-contacts">
            {owner_row_html}
            <div class="proof-contact-row">
              <span class="proof-contact-label">{'Телефон' if is_ru else 'Phone'}</span>
              <a href="tel:{esc(lead['phoneE164'])}" class="proof-contact-val" style="color:var(--accent-text);">{esc(lead['phone'])}</a>
            </div>
            <div class="proof-contact-row">
              <span class="proof-contact-label">{'Адрес' if is_ru else 'Address'}</span>
              <span class="proof-contact-val">{esc(lead['address'])}</span>
            </div>
          </div>
        </aside>
      </div>
    </section>

    <!-- SERVICES -->
    <section id="services" class="section">
      <div class="container">
        <div class="section-head">
          <span class="section-eyebrow">{'Направления работ' if is_ru else 'Verified Services'}</span>
          <h2 class="section-title">{'Услуги ' + esc(lead['name']) + ' в ' + esc(loc) if is_ru else 'What ' + esc(lead['name']) + ' Handles in ' + esc(loc)}</h2>
          <p class="section-desc">{'Перечень сформирован строго по данным карточки Google Maps и реальным выполненным заказам из отзывов клиентов.' if is_ru else 'Services listed strictly from verified Google Maps details and completed customer jobs.'}</p>
        </div>
        <div class="{'card-grid-2' if len(svc_cards) == 2 else 'card-grid-3'}">
          {''.join(svc_cards)}
        </div>
      </div>
    </section>

    {equipment_section_html}

    <!-- STANDARDS / CLIENT PAINS & FEARS ADDRESSED CALMLY -->
    <section id="standards" class="section">
      <div class="container">
        <div class="section-head">
          <span class="section-eyebrow">{'Стандарты работы' if is_ru else 'Verified Work Standards'}</span>
          <h2 class="section-title">{'За что клиенты ценят ' + esc(lead['name']) if is_ru else 'What Customers Consistently Verify About ' + esc(lead['name'])}</h2>
          <p class="section-desc">{'Ключевые стандарты подготовки, аккуратности, сроков и прозрачной сметы, подтверждённые отзывами заказчиков.' if is_ru else 'Clear work standards covering clean borders, honest quotes, surface prep, and dependable scheduling — backed directly by client reviews.'}</p>
        </div>
        <div class="card-grid-2">
          {''.join(pain_cards)}
        </div>
      </div>
    </section>

    <!-- INSTANT PROJECT ESTIMATOR -->
    <section id="calculator" class="section section-alt">
      <div class="container">
        <div class="section-head">
          <span class="section-eyebrow">{'Ориентировочный расчёт' if is_ru else '10-Second Ballpark Estimator'}</span>
          <h2 class="section-title">{'Прикиньте бюджет до звонка' if is_ru else 'Estimate Your Asphalt Project Range'}</h2>
          <p class="section-desc">{'Выберите тип работ, примерную площадь и состояние покрытия, чтобы увидеть типовой диапазон стоимости.' if is_ru else 'Select your job type, approximate square footage, and current surface condition for a quick ballpark range.'}</p>
        </div>

        <div id="asphaltCalc" class="calc-wrap">
          <div>
            <div class="calc-group">
              <span class="calc-label">{'1. Тип работ' if is_ru else '1. Project Type'}</span>
              <div class="calc-options">
                <button type="button" class="calc-opt {'active' if def_svc == 'sealcoat' else ''}" data-group="service" data-val="sealcoat">{'Силкоатинг (защитный слой)' if is_ru else 'Driveway Sealcoating'}</button>
                <button type="button" class="calc-opt" data-group="service" data-val="crackseal">{'Заливка трещин + силкоатинг' if is_ru else 'Crack Fill + Sealcoating'}</button>
                <button type="button" class="calc-opt {'active' if def_svc == 'paving' else ''}" data-group="service" data-val="paving">{'Укладка / обновление асфальта' if is_ru else 'Driveway Paving / Resurface'}</button>
                <button type="button" class="calc-opt" data-group="service" data-val="lot">{'Коммерческая парковка / разметка' if is_ru else 'Commercial Lot / Striping'}</button>
              </div>
            </div>

            <div class="calc-group">
              <span class="calc-label">{'2. Примерная площадь' if is_ru else '2. Approximate Area'}</span>
              <div class="calc-options">
                <button type="button" class="calc-opt" data-group="area" data-val="small">{'Малая (< 1 000 кв. футов)' if is_ru else 'Compact (< 1,000 sq ft)'}</button>
                <button type="button" class="calc-opt active" data-group="area" data-val="std">{'Стандарт (1 000–2 500 кв. футов)' if is_ru else 'Standard (1,000–2,500 sq ft)'}</button>
                <button type="button" class="calc-opt" data-group="area" data-val="large">{'Большая (2 500–5 000 кв. футов)' if is_ru else 'Large (2,500–5,000 sq ft)'}</button>
                <button type="button" class="calc-opt" data-group="area" data-val="comm">{'Крупный объект (5 000+ кв. футов)' if is_ru else 'Commercial (5,000+ sq ft)'}</button>
              </div>
            </div>

            <div class="calc-group">
              <span class="calc-label">{'3. Текущее состояние асфальта' if is_ru else '3. Current Surface Condition'}</span>
              <div class="calc-options">
                <button type="button" class="calc-opt active" data-group="cond" data-val="good">{'Хорошее (плановый уход)' if is_ru else 'Good (Routine Care)'}</button>
                <button type="button" class="calc-opt" data-group="cond" data-val="moderate">{'Есть трещины и выцветание' if is_ru else 'Moderate Cracks & Wear'}</button>
                <button type="button" class="calc-opt" data-group="cond" data-val="heavy">{'Выбоины / просадка / ямочный ремонт' if is_ru else 'Potholes / Patching Needed'}</button>
              </div>
            </div>
          </div>

          <div class="calc-result-box">
            <span class="section-eyebrow" style="margin:0;">{'Ориентировочный диапазон' if is_ru else 'Estimated Ballpark Range'}</span>
            <div id="calcRangeVal" class="calc-range">$450 – $780</div>
            <p class="calc-note">{'Точная фиксированная смета подтверждается после осмотра покрытия и замера площади до начала работ.' if is_ru else 'Exact written price is confirmed after measuring square footage and inspecting cracks or base condition on-site.'}</p>
            <a href="tel:{esc(lead['phoneE164'])}" class="btn-primary" style="width:100%;">
              <span>{'Получить точную смету: ' if is_ru else 'Confirm Written Quote: '}{esc(lead['phone'])}</span>
            </a>
          </div>
        </div>
      </div>
    </section>

    <!-- VERIFIED GOOGLE REVIEWS (WITH REVIEW-ATTACHED PHOTOS ONLY) -->
    <section id="reviews" class="section">
      <div class="container">
        <div class="section-head">
          <span class="section-eyebrow">{'Отзывы клиентов' if is_ru else 'Verified Google Reviews'}</span>
          <h2 class="section-title">{'Реальные отзывы о ' + esc(lead['name']) if is_ru else 'Customer Reviews for ' + esc(lead['name'])}</h2>
          <p class="section-desc">{f"Оценка {lead['rating']:.1f}★ на основе {lead['reviewCount']} отзывов в Google Maps. Фотографии прикреплены строго к тем отзывам, к которым они относятся." if is_ru else f"Rated {lead['rating']:.1f}★ across {lead['reviewCount']} Google reviews. Photos shown below are customer-uploaded images attached directly to their respective reviews."}</p>
        </div>

        <div class="card-grid-3">
          {''.join(rev_cards)}
        </div>
      </div>
    </section>

    <!-- CONTACTS & SERVICE AREA -->
    <section id="contact" class="section section-alt">
      <div class="container">
        <div class="section-head">
          <span class="section-eyebrow">{'Контакты подрядчика' if is_ru else 'Direct Contacts & Location'}</span>
          <h2 class="section-title">{'Связаться с ' + esc(lead['name']) if is_ru else 'Contact ' + esc(lead['name'])}</h2>
        </div>

        <div class="contact-grid">
          <div class="card">
            <div class="card-top">
              <span class="card-badge">{'Данные из Google Maps' if is_ru else 'Verified Google Maps Listing'}</span>
              <h3 class="card-title">{esc(lead['name'])}</h3>
              <p class="card-text">📍 {esc(lead['address'])}</p>
              <p class="card-text">📞 <a href="tel:{esc(lead['phoneE164'])}" style="color:var(--accent-text);font-weight:800;">{esc(lead['phone'])}</a></p>
            </div>
            <div class="card-footer">
              <span>{esc(loc)}</span>
              {f'<a href="{esc(lead["mapsUrl"])}" target="_blank" rel="noopener noreferrer" style="color:var(--accent-text);font-weight:700;">{"Открыть в Google Maps ↗" if is_ru else "Open Google Maps ↗"}</a>' if lead.get("mapsUrl") else ''}
            </div>
          </div>

          <div class="card">
            <div class="card-top">
              <span class="card-badge">{'Бесплатный расчёт' if is_ru else 'Written Estimate'}</span>
              <h3 class="card-title">{'Обсудить ваш заезд или парковку' if is_ru else 'Request a Direct Written Quote'}</h3>
              <p class="card-text">{'Позвоните напрямую в бригаду, чтобы согласовать удобное время замера и получить понятную смету по вашему участку в ' + esc(loc) + '.' if is_ru else 'Call directly to check upcoming weather windows, schedule an on-site measurement, and get a written quote in ' + esc(loc) + '.'}</p>
            </div>
            <div>
              <a href="tel:{esc(lead['phoneE164'])}" class="btn-primary" style="width:100%;">
                <span>{'Позвонить: ' if is_ru else 'Call Now: '}{esc(lead['phone'])}</span>
              </a>
            </div>
          </div>
        </div>
      </div>
    </section>
  </main>

  <footer class="site-footer">
    <div class="container footer-row">
      <span>© {esc(lead['name'])} · {esc(loc)}</span>
      <span>{esc(lead['phone'])}</span>
    </div>
  </footer>

  <!-- Mobile Sticky Call Bar -->
  <div class="mobile-sticky">
    <a href="tel:{esc(lead['phoneE164'])}" style="background:var(--accent);color:var(--cta-text);">{'📞 Позвонить' if is_ru else '📞 Call ' + esc(lead['phone'])}</a>
    <a href="#calculator" style="background:#151f31;color:#f8fafc;border:1px solid #334155;">{'Расчёт' if is_ru else 'Estimate'}</a>
  </div>

  <!-- Native Lightbox Modal Dialog (closedby="any" + Safari fallback) -->
  <dialog id="photoLightbox" class="lightbox-dialog" closedby="any" aria-labelledby="lightboxTitle">
    <div class="lightbox-head">
      <h1 id="lightboxTitle" class="lightbox-title">{'Фотография из отзыва' if is_ru else 'Review Photo'}</h1>
      <form method="dialog">
        <button type="submit" class="lightbox-close">{'Закрыть' if is_ru else 'Close'}</button>
      </form>
    </div>
    <div class="lightbox-body">
      <img id="lightboxImg" class="lightbox-img" src="" alt="">
      <p id="lightboxCaption" class="lightbox-caption"></p>
    </div>
  </dialog>

  <script src="/assets/asphalt.js" defer></script>
</body>
</html>
"""


def render_directory_page(leads: List[Dict[str, Any]]) -> str:
    rows_html = []
    mgr_labels = {"daria": "Дарья", "ainura": "Айнура", "natalia": "Наталья"}
    for l in leads:
        mgr = l.get("assignedManager", "")
        rows_html.append(f"""
        <article class="dir-card" data-search="{esc((l['name'] + ' ' + l['city'] + ' ' + l['state'] + ' ' + mgr).lower())}" data-mgr="{esc(mgr)}">
          <div class="dir-top">
            <span class="dir-pill">{esc(l['state'])} · {esc(l['timezone'])}</span>
            <span class="dir-mgr">{esc(mgr_labels.get(mgr, mgr))}</span>
            <span class="dir-rating">★ {l['rating']:.1f} ({l['reviewCount']})</span>
          </div>
          <h2 class="dir-name">{esc(l['name'])}</h2>
          <p class="dir-meta">📍 {esc(l['city'])}, {esc(l['state'])} · 📞 {esc(l['phone'])}</p>
          <p class="dir-svcs">{esc(' • '.join(s['titleEn'] for s in l['services'][:3]))}</p>
          <div class="dir-links">
            <a href="/{esc(l['slug'])}" target="_blank" class="dir-btn primary">EN Витрина ↗</a>
            <a href="/{esc(l['slug'])}/ru" target="_blank" class="dir-btn">RU Проверка ↗</a>
          </div>
        </article>
        """)

    return f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Zonus Asphalt Showcase — 150 компаний и звонилки</title>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif; background: #0b0f17; color: #e2e8f0; padding: 24px 16px 48px; }}
    .wrap {{ max-width: 1220px; margin: 0 auto; }}
    h1 {{ margin: 0 0 8px; font-size: clamp(1.5rem, 2.5vw, 2.1rem); color: #fff; }}
    .sub {{ color: #94a3b8; font-size: 14px; margin: 0 0 20px; }}
    .dialers {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; margin-bottom: 22px; }}
    .dialer-link {{ display: flex; align-items: center; justify-content: space-between; padding: 14px 16px; border-radius: 14px; background: #131c2c; border: 1px solid rgba(245, 158, 11, 0.35); color: #fff; text-decoration: none; font-weight: 800; }}
    .dialer-link:hover {{ background: #1a263b; }}
    .dialer-badge {{ font-size: 12px; color: #fcd34d; background: rgba(245, 158, 11, 0.14); padding: 3px 9px; border-radius: 999px; }}
    .controls {{ display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 20px; }}
    .search-in {{ flex: 1 1 260px; padding: 11px 14px; border-radius: 10px; border: 1px solid #334155; background: #111827; color: #fff; font-size: 14px; }}
    .filter-btn {{ padding: 9px 14px; border-radius: 10px; border: 1px solid #334155; background: #111827; color: #cbd5e1; font-weight: 700; font-size: 13px; cursor: pointer; }}
    .filter-btn.active {{ background: #f59e0b; border-color: #f59e0b; color: #0b0f17; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 14px; }}
    .dir-card {{ background: #121a29; border: 1px solid #223047; border-radius: 14px; padding: 16px; display: flex; flex-direction: column; justify-content: space-between; gap: 10px; }}
    .dir-top {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 11.5px; }}
    .dir-pill {{ background: #1e293b; color: #cbd5e1; padding: 3px 8px; border-radius: 6px; font-weight: 700; }}
    .dir-mgr {{ background: rgba(16,185,129,0.14); color: #6ee7b7; padding: 3px 8px; border-radius: 6px; font-weight: 700; }}
    .dir-rating {{ margin-left: auto; color: #fcd34d; font-weight: 800; }}
    .dir-name {{ margin: 0; font-size: 16px; color: #fff; line-height: 1.3; }}
    .dir-meta {{ margin: 0; font-size: 12.5px; color: #94a3b8; }}
    .dir-svcs {{ margin: 0; font-size: 12px; color: #cbd5e1; }}
    .dir-links {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; padding-top: 6px; }}
    .dir-btn {{ text-align: center; padding: 8px 10px; border-radius: 9px; text-decoration: none; font-size: 12.5px; font-weight: 700; background: #1e293b; color: #e2e8f0; border: 1px solid #334155; }}
    .dir-btn.primary {{ background: #f59e0b; color: #0b0f17; border-color: #f59e0b; }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>Zonus Asphalt Sealcoating &amp; Paving — 150 Витрин</h1>
    <p class="sub">EN-версии без переключателя языков · RU-версии для проверки · 3 звонилки по 50 контактов (исходящий Zadarma: +1 585-438-0111)</p>

    <div class="dialers">
      <a class="dialer-link" href="/daria"><span>👩‍💼 Звонилка: Дарья</span><span class="dialer-badge">50 лидов →</span></a>
      <a class="dialer-link" href="/ainura"><span>👩‍💼 Звонилка: Айнура</span><span class="dialer-badge">50 лидов →</span></a>
      <a class="dialer-link" href="/natalia"><span>👩‍💼 Звонилка: Наталья</span><span class="dialer-badge">50 лидов →</span></a>
    </div>

    <div class="controls">
      <input id="q" class="search-in" type="search" placeholder="Поиск по названию, городу, штату...">
      <button type="button" class="filter-btn active" data-mgr="all">Все (150)</button>
      <button type="button" class="filter-btn" data-mgr="daria">Дарья (50)</button>
      <button type="button" class="filter-btn" data-mgr="ainura">Айнура (50)</button>
      <button type="button" class="filter-btn" data-mgr="natalia">Наталья (50)</button>
    </div>

    <div id="dirGrid" class="grid">
      {''.join(rows_html)}
    </div>
  </div>
  <script>
    const q = document.getElementById('q');
    const cards = Array.from(document.querySelectorAll('.dir-card'));
    let activeMgr = 'all';
    const apply = () => {{
      const v = (q.value || '').trim().toLowerCase();
      cards.forEach(c => {{
        const okMgr = activeMgr === 'all' || c.dataset.mgr === activeMgr;
        const okQ = !v || (c.dataset.search || '').includes(v);
        c.style.display = (okMgr && okQ) ? '' : 'none';
      }});
    }};
    q.addEventListener('input', apply);
    document.querySelectorAll('.filter-btn').forEach(b => {{
      b.addEventListener('click', () => {{
        activeMgr = b.dataset.mgr;
        document.querySelectorAll('.filter-btn').forEach(x => x.classList.toggle('active', x === b));
        apply();
      }});
    }});
  </script>
</body>
</html>
"""


def main():
    leads = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    OUT_ASSETS.mkdir(parents=True, exist_ok=True)
    OUT_PAGES.mkdir(parents=True, exist_ok=True)

    (OUT_ASSETS / "asphalt.css").write_text(SHARED_CSS, encoding="utf-8")
    (OUT_ASSETS / "asphalt.js").write_text(SHARED_JS, encoding="utf-8")

    for lead in leads:
        slug_dir = OUT_PAGES / lead["slug"]
        ru_dir = slug_dir / "ru"
        slug_dir.mkdir(parents=True, exist_ok=True)
        ru_dir.mkdir(parents=True, exist_ok=True)

        (slug_dir / "index.html").write_text(render_contractor_page(lead, is_ru=False), encoding="utf-8")
        (ru_dir / "index.html").write_text(render_contractor_page(lead, is_ru=True), encoding="utf-8")

    (OUT_PAGES / "index.html").write_text(render_directory_page(leads), encoding="utf-8")
    print(f"SUCCESS: Rendered {len(leads)} EN pages + {len(leads)} RU pages + directory into {OUT_PAGES}")


if __name__ == "__main__":
    main()
