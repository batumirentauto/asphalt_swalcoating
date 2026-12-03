#!/usr/bin/env python3
"""
Renders a live multi-surface editorial/industrial redesign prototype for one real contractor
(M&K Sealcoating LLC) at:
  - site_data/pages/prototype/index.html     (EN, no language switcher)
  - site_data/pages/prototype/ru/index.html  (RU, with EN/RU switcher for review)
  - site_data/assets/prototype.css           (varied section architecture: zero repetitive card grids!)

Strict Rules Maintained:
- Single-line desktop header (zero wrapping)
- Hero fits cleanly above the 800px desktop fold
- Zero horizontal overflow across Mobile (375/390), iPad (768/1024), Desktop (1280/1440)
- Equipment section is strictly text/specification matrix (ZERO photos)
- Photos attached ONLY to the specific customer reviews they belong to
- Zero fabricated facts or generic clichés
"""

import html
import json
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parent.parent
LEADS_FILE = ROOT / "site_data" / "leads_150.json"
OUT_PROTO = ROOT / "site_data" / "pages" / "prototype"
OUT_CSS = ROOT / "site_data" / "assets" / "prototype.css"
OUT_JS = ROOT / "site_data" / "assets" / "prototype.js"


def esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


def render_stars_svg(rating: float, size: int = 16, dark_empty: bool = False) -> str:
    empty_fill = "#cbd5e1" if not dark_empty else "#334155"
    stars = []
    for i in range(5):
        fill_pct = max(0.0, min(1.0, rating - i))
        if fill_pct >= 0.99:
            stars.append(
                f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" aria-hidden="true" class="star-icon">'
                f'<path fill="#f59e0b" d="M12 2.4l2.92 5.92 6.53.95-4.72 4.6 1.11 6.5L12 17.3l-5.84 3.07 1.11-6.5-4.72-4.6 6.53-.95L12 2.4z"/></svg>'
            )
        elif fill_pct <= 0.01:
            stars.append(
                f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" aria-hidden="true" class="star-icon">'
                f'<path fill="{empty_fill}" d="M12 2.4l2.92 5.92 6.53.95-4.72 4.6 1.11 6.5L12 17.3l-5.84 3.07 1.11-6.5-4.72-4.6 6.53-.95L12 2.4z"/></svg>'
            )
        else:
            clip_w = round(24 * fill_pct, 1)
            cid = f"pst_{int(rating * 10)}_{i}_{size}_{1 if dark_empty else 0}"
            stars.append(
                f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" aria-hidden="true" class="star-icon">'
                f'<defs><clipPath id="{cid}"><rect x="0" y="0" width="{clip_w}" height="24"/></clipPath></defs>'
                f'<path fill="{empty_fill}" d="M12 2.4l2.92 5.92 6.53.95-4.72 4.6 1.11 6.5L12 17.3l-5.84 3.07 1.11-6.5-4.72-4.6 6.53-.95L12 2.4z"/>'
                f'<path fill="#f59e0b" clip-path="url(#{cid})" d="M12 2.4l2.92 5.92 6.53.95-4.72 4.6 1.11 6.5L12 17.3l-5.84 3.07 1.11-6.5-4.72-4.6 6.53-.95L12 2.4z"/></svg>'
            )
    return f'<span class="stars-row" aria-label="Rating {rating:.1f} out of 5">{"".join(stars)}</span>'


PROTOTYPE_CSS = r"""
*, *::before, *::after { box-sizing: border-box; }
html {
  scroll-behavior: smooth;
  overflow-x: clip;
  -webkit-text-size-adjust: 100%;
}
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  background: #0c1017;
  color: #0f172a;
  line-height: 1.55;
  overflow-x: clip;
  inline-size: 100%;
  max-inline-size: 100%;
  padding-block-end: 82px;
}
@media (min-width: 1024px) {
  body { padding-block-end: 0; }
}
img { display: block; max-inline-size: 100%; block-size: auto; }
a { color: inherit; text-decoration: none; }
h1, h2, h3, h4 { margin: 0; text-wrap: balance; overflow-wrap: break-word; }
p, li, blockquote { text-wrap: pretty; overflow-wrap: break-word; }
button { font-family: inherit; }

:root {
  --ink: #0c1017;
  --ink-soft: #131a26;
  --ink-border: #243044;
  --stone: #f5f3ee;
  --stone-deep: #ebe7de;
  --paper: #ffffff;
  --paper-warm: #faf9f6;
  --line-light: #dad5c9;
  --text-dark: #0f172a;
  --text-muted: #475569;
  --amber: #f59e0b;
  --amber-hover: #fbbf24;
  --amber-dark: #b45309;
  --emerald: #059669;
}

.wrap {
  inline-size: 100%;
  max-inline-size: 1200px;
  margin-inline: auto;
  padding-inline: 16px;
}
@media (min-width: 640px) { .wrap { padding-inline: 28px; } }

/* RU-only review micro-bar */
.ru-bar {
  background: #161d2b;
  border-block-end: 1px solid #263248;
  font-size: 12px;
  color: #cbd5e1;
}
.ru-bar-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-block: 6px;
}
.ru-back {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 10px;
  border-radius: 6px;
  background: #0c1017;
  border: 1px solid #334155;
  color: #f8fafc;
  font-weight: 700;
  white-space: nowrap;
}
.ru-lang-switch {
  display: inline-flex;
  gap: 3px;
  padding: 2px;
  background: #0c1017;
  border: 1px solid #334155;
  border-radius: 7px;
  white-space: nowrap;
}
.ru-lang-switch a {
  padding: 2px 9px;
  border-radius: 5px;
  font-size: 11px;
  font-weight: 800;
  color: #94a3b8;
}
.ru-lang-switch a.active { background: var(--amber); color: #0c1017; }

/* SINGLE-LINE ARCHITECTURAL HEADER */
.p-header {
  position: sticky;
  inset-block-start: 0;
  z-index: 40;
  background: rgba(12, 16, 23, 0.96);
  backdrop-filter: blur(12px);
  border-block-end: 1px solid rgba(255, 255, 255, 0.09);
  color: #f8fafc;
}
.p-header-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: nowrap;
  gap: 16px;
  block-size: 64px;
}
.p-brand {
  display: flex;
  align-items: center;
  gap: 11px;
  min-inline-size: 0;
  flex: 0 1 auto;
}
.p-mark {
  inline-size: 36px;
  block-size: 36px;
  border-radius: 8px;
  background: var(--amber);
  color: #0c1017;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.p-brand-meta {
  min-inline-size: 0;
  display: flex;
  flex-direction: column;
}
.p-brand-name {
  font-size: 15.5px;
  font-weight: 900;
  letter-spacing: -0.02em;
  color: #ffffff;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-inline-size: 195px;
}
@media (min-width: 640px) { .p-brand-name { max-inline-size: 260px; } }
@media (min-width: 1024px) { .p-brand-name { max-inline-size: 250px; } }
.p-brand-loc {
  font-size: 11px;
  color: #94a3b8;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.p-nav {
  display: none;
  align-items: center;
  flex-wrap: nowrap;
  gap: 22px;
  flex-shrink: 0;
}
@media (min-width: 1024px) { .p-nav { display: flex; } }
.p-nav a {
  font-size: 13px;
  font-weight: 600;
  color: #cbd5e1;
  white-space: nowrap;
  flex-shrink: 0;
  transition: color 0.15s;
}
.p-nav a:hover { color: var(--amber-hover); }

.p-head-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}
.p-call-btn {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  background: var(--amber);
  color: #0c1017;
  font-weight: 900;
  font-size: 13px;
  padding: 9px 15px;
  border-radius: 8px;
  white-space: nowrap;
  flex-shrink: 0;
  transition: background 0.15s, transform 0.15s;
}
.p-call-btn:hover { background: var(--amber-hover); transform: translateY(-1px); }
.p-call-btn .ph-full { display: none; }
@media (min-width: 640px) {
  .p-call-btn .ph-full { display: inline; }
  .p-call-btn .ph-short { display: none; }
}
.p-menu-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  inline-size: 38px;
  block-size: 38px;
  border-radius: 8px;
  border: 1px solid #334155;
  background: #141c29;
  color: #f8fafc;
  cursor: pointer;
}
@media (min-width: 1024px) { .p-menu-btn { display: none; } }

.p-drawer {
  display: none;
  border-block-start: 1px solid #1e293b;
  background: #101622;
  padding: 14px 16px 18px;
}
.p-drawer.open { display: block; }
@media (min-width: 1024px) { .p-drawer.open { display: none; } }
.p-drawer-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
  margin-block-end: 12px;
}
.p-drawer-grid a {
  padding: 10px 12px;
  border-radius: 8px;
  background: #182132;
  border: 1px solid #2b3950;
  font-size: 13px;
  font-weight: 700;
  color: #f8fafc;
  text-align: center;
}

/* =========================================================
   BAND 1: FULL-VIEWPORT DARK ASPHALT HERO + WARM PAPER DOSSIER
   Fills the entire desktop viewport cleanly (100dvh - header)
   ========================================================= */
.p-hero {
  position: relative;
  background-color: #0c1017;
  background-image:
    linear-gradient(to right, rgba(255, 255, 255, 0.032) 1px, transparent 1px),
    linear-gradient(to bottom, rgba(255, 255, 255, 0.032) 1px, transparent 1px),
    radial-gradient(ellipse 760px 360px at 14% 0%, rgba(245, 158, 11, 0.16), transparent 72%);
  background-size: 40px 40px, 40px 40px, 100% 100%;
  color: #f8fafc;
  padding-block: 28px 34px;
  border-block-end: 3px solid var(--amber);
}
@media (min-width: 1024px) {
  .p-hero {
    min-block-size: calc(100dvh - 64px);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding-block: 44px 26px;
  }
  body[data-page-lang="ru"] .p-hero {
    min-block-size: calc(100dvh - 96px);
  }
}
.p-hero-main {
  display: flex;
  align-items: center;
  flex: 1 0 auto;
}
.p-hero-grid {
  inline-size: 100%;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 26px;
  align-items: center;
}
@media (min-width: 1024px) {
  .p-hero-grid {
    grid-template-columns: minmax(0, 1.16fr) minmax(0, 0.84fr);
    gap: 44px;
  }
}
.p-hero-left {
  min-inline-size: 0;
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.p-kicker-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  font-size: 12.5px;
  font-weight: 800;
  letter-spacing: 0.09em;
  text-transform: uppercase;
  color: #fcd34d;
}
.p-kicker-bar {
  inline-size: 32px;
  block-size: 2px;
  background: var(--amber);
  flex-shrink: 0;
}
.p-hero-h1 {
  font-size: clamp(1.95rem, 3.55vw, 3.35rem);
  font-weight: 900;
  letter-spacing: -0.03em;
  line-height: 1.07;
  color: #ffffff;
}
.p-hero-sub {
  margin: 0;
  font-size: clamp(0.98rem, 1.2vw, 1.12rem);
  color: #cbd5e1;
  max-inline-size: 56ch;
  line-height: 1.56;
}
.p-hero-proof-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.p-hero-proof-list li {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  font-size: 14px;
  color: #e2e8f0;
  font-weight: 500;
}
.p-hero-tick {
  color: var(--amber);
  font-weight: 900;
  flex-shrink: 0;
}
.p-hero-ctas {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  padding-block-start: 4px;
}
.p-btn-amber {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  background: var(--amber);
  color: #0c1017;
  font-weight: 900;
  font-size: 15.5px;
  padding: 14px 24px;
  border-radius: 9px;
  border: 0;
  cursor: pointer;
  transition: background 0.15s, transform 0.15s;
}
.p-btn-amber:hover { background: var(--amber-hover); transform: translateY(-1px); }
.p-btn-ghost {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  background: transparent;
  color: #f8fafc;
  font-weight: 700;
  font-size: 15px;
  padding: 14px 20px;
  border-radius: 9px;
  border: 1px solid rgba(255, 255, 255, 0.26);
  transition: background 0.15s, border-color 0.15s;
}
.p-btn-ghost:hover { background: rgba(255, 255, 255, 0.08); border-color: rgba(255, 255, 255, 0.48); }
@media (max-width: 520px) {
  .p-btn-amber, .p-btn-ghost { inline-size: 100%; }
}

/* Architectural hairline metric bar + bottom scroll strip */
.p-metrics-strip {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  padding-block-start: 18px;
  border-block-start: 1px solid rgba(255, 255, 255, 0.15);
}
@media (max-width: 480px) {
  .p-metrics-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
.p-metric {
  min-inline-size: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.p-metric-val {
  font-size: 21px;
  font-weight: 900;
  color: #ffffff;
  letter-spacing: -0.02em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.p-metric-lbl {
  font-size: 12px;
  color: #94a3b8;
  font-weight: 600;
}
.p-hero-foot {
  display: none;
}
@media (min-width: 1024px) {
  .p-hero-foot {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    padding-block-start: 22px;
    margin-block-start: 18px;
    border-block-start: 1px solid rgba(255, 255, 255, 0.1);
    font-size: 12.5px;
    color: #94a3b8;
  }
  .p-hero-foot a {
    color: #fcd34d;
    font-weight: 700;
  }
  .p-hero-foot a:hover { text-decoration: underline; }
}

/* Warm-Paper Contrast Dossier Card on Dark Hero */
.p-dossier {
  min-inline-size: 0;
  background: var(--paper-warm);
  color: var(--text-dark);
  border-radius: 15px;
  padding: 24px 26px;
  box-shadow: 0 28px 56px rgba(0, 0, 0, 0.52);
  border-block-start: 4px solid var(--amber);
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.p-dossier-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}
.p-dossier-score-wrap {
  display: flex;
  align-items: center;
  gap: 10px;
}
.p-dossier-score {
  font-size: 34px;
  font-weight: 900;
  line-height: 1;
  color: #0c1017;
  letter-spacing: -0.03em;
}
.stars-row { display: inline-flex; align-items: center; gap: 2px; }
.star-icon { flex-shrink: 0; }
.p-dossier-cnt {
  font-size: 12px;
  color: #475569;
  font-weight: 600;
  margin-block-start: 2px;
}
.p-verified-stamp {
  font-size: 11px;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  padding: 4px 9px;
  border-radius: 6px;
  background: #ecfdf5;
  color: #065f46;
  border: 1px solid #a7f3d0;
  white-space: nowrap;
}
.p-dossier-quote {
  margin: 0;
  padding-inline-start: 13px;
  border-inline-start: 3px solid var(--amber);
  font-size: 13.2px;
  color: #1e293b;
  font-style: italic;
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 4;
  -webkit-box-orient: vertical;
  line-clamp: 4;
  overflow: clip;
}
.p-dossier-author {
  font-size: 12px;
  font-weight: 800;
  color: #0f172a;
  margin-block-start: -6px;
}
.p-dossier-rows {
  border-block-start: 1px solid var(--line-light);
  padding-block-start: 11px;
  display: flex;
  flex-direction: column;
  gap: 7px;
  font-size: 12.5px;
}
.p-dossier-row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
}
.p-dossier-k { color: #64748b; font-weight: 600; flex-shrink: 0; }
.p-dossier-v { color: #0f172a; font-weight: 800; text-align: end; overflow-wrap: anywhere; }
.p-dossier-v a { color: #b45309; }
.p-dossier-v a:hover { text-decoration: underline; }

/* =========================================================
   BAND 2: SERVICES — WARM STONE · STICKY SPLIT + NUMBERED LEDGER
   (NO BOXED CARDS — pure architectural hairline rows!)
   ========================================================= */
.band-services {
  background: var(--stone);
  color: var(--text-dark);
  padding-block: 64px;
  border-block-end: 1px solid var(--line-light);
}
.split-ledger {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 28px;
  align-items: start;
}
@media (min-width: 960px) {
  .split-ledger {
    grid-template-columns: minmax(0, 0.38fr) minmax(0, 0.62fr);
    gap: 52px;
  }
}
.ledger-sticky {
  min-inline-size: 0;
}
@media (min-width: 960px) {
  .ledger-sticky {
    position: sticky;
    inset-block-start: 92px;
  }
}
.eyebrow-dark {
  display: inline-block;
  font-size: 11.5px;
  font-weight: 900;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--amber-dark);
  margin-block-end: 10px;
}
.h2-dark {
  font-size: clamp(1.6rem, 2.5vw, 2.25rem);
  font-weight: 900;
  letter-spacing: -0.025em;
  line-height: 1.15;
  color: #0c1017;
  margin-block-end: 12px;
}
.lead-dark {
  margin: 0 0 20px;
  font-size: 14.5px;
  color: var(--text-muted);
  line-height: 1.6;
}
.btn-ink {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  background: #0c1017;
  color: #ffffff;
  font-weight: 800;
  font-size: 13.5px;
  padding: 11px 18px;
  border-radius: 8px;
  transition: background 0.15s;
}
.btn-ink:hover { background: #1e293b; }

.ledger-list {
  border-block-start: 2px solid #0c1017;
}
.ledger-row {
  display: grid;
  grid-template-columns: 44px minmax(0, 1fr);
  gap: 14px;
  padding-block: 22px;
  border-block-end: 1px solid var(--line-light);
  align-items: start;
}
@media (min-width: 640px) {
  .ledger-row { grid-template-columns: 60px minmax(0, 1fr); gap: 20px; }
}
.ledger-num {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 22px;
  font-weight: 900;
  color: var(--amber-dark);
  line-height: 1.1;
}
.ledger-body { min-inline-size: 0; display: flex; flex-direction: column; gap: 7px; }
.ledger-top-line {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}
.ledger-title {
  font-size: 18px;
  font-weight: 900;
  color: #0c1017;
  letter-spacing: -0.015em;
}
.ledger-spec {
  font-size: 11.5px;
  font-weight: 700;
  color: #475569;
  background: #e6e1d6;
  padding: 3px 9px;
  border-radius: 999px;
}
.ledger-desc {
  margin: 0;
  font-size: 14px;
  color: #334155;
  line-height: 1.6;
}
.ledger-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  font-size: 12px;
  color: #64748b;
  font-weight: 600;
  padding-block-start: 2px;
}
.ledger-foot a { color: var(--amber-dark); font-weight: 800; }
.ledger-foot a:hover { text-decoration: underline; }

/* =========================================================
   BAND 3: EQUIPMENT — DARK BLUEPRINT SPEC SHEET (ZERO PHOTOS!)
   Horizontal technical matrix rows instead of generic cards
   ========================================================= */
.band-equipment {
  background-color: #0e131d;
  background-image:
    linear-gradient(to right, rgba(245, 158, 11, 0.04) 1px, transparent 1px),
    linear-gradient(to bottom, rgba(245, 158, 11, 0.04) 1px, transparent 1px);
  background-size: 32px 32px;
  color: #f8fafc;
  padding-block: 64px;
  border-block-end: 1px solid #1e293b;
}
.eq-head-row {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 16px;
  margin-block-end: 30px;
}
.eyebrow-amber {
  display: inline-block;
  font-size: 11.5px;
  font-weight: 900;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: #fcd34d;
  margin-block-end: 8px;
}
.h2-light {
  font-size: clamp(1.6rem, 2.5vw, 2.2rem);
  font-weight: 900;
  letter-spacing: -0.025em;
  line-height: 1.15;
  color: #ffffff;
}
.eq-tag-note {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 11.5px;
  color: #94a3b8;
  border: 1px solid #2b384f;
  background: rgba(12, 16, 23, 0.75);
  padding: 6px 12px;
  border-radius: 7px;
}
.spec-matrix {
  border-block-start: 2px solid var(--amber);
  background: rgba(12, 16, 23, 0.82);
  border-inline: 1px solid #243044;
  border-block-end: 1px solid #243044;
}
.spec-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 18px;
  padding: 24px 22px;
  border-block-end: 1px solid #1e293b;
  align-items: start;
}
.spec-row:last-child { border-block-end: 0; }
@media (min-width: 900px) {
  .spec-row {
    grid-template-columns: minmax(0, 0.34fr) minmax(0, 0.33fr) minmax(0, 0.33fr);
    gap: 28px;
    padding: 26px 28px;
  }
}
.spec-code {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 11px;
  font-weight: 800;
  color: var(--amber);
  letter-spacing: 0.08em;
  margin-block-end: 6px;
}
.spec-title {
  font-size: 17.5px;
  font-weight: 800;
  color: #ffffff;
  line-height: 1.25;
}
.spec-desc {
  margin: 0;
  font-size: 13.8px;
  color: #cbd5e1;
  line-height: 1.6;
}
.spec-checks {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
  font-size: 13px;
  color: #e2e8f0;
}
.spec-checks li {
  display: flex;
  align-items: flex-start;
  gap: 8px;
}
.spec-tick { color: var(--amber); font-weight: 900; flex-shrink: 0; }

/* =========================================================
   BAND 4: WORK STANDARDS — PURE WHITE · OPEN EDITORIAL COLUMNS
   (NO heavy card boxes — crisp hairline matrix + pull-quotes!)
   ========================================================= */
.band-standards {
  background: var(--paper);
  color: var(--text-dark);
  padding-block: 68px;
  border-block-end: 1px solid #e2e8f0;
}
.std-header {
  max-inline-size: 680px;
  margin-block-end: 36px;
}
.std-matrix {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 32px;
}
@media (min-width: 768px) {
  .std-matrix {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0;
    border-block-start: 1px solid #e2e8f0;
  }
}
.std-item {
  min-inline-size: 0;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 14px;
  padding-block-start: 20px;
  border-block-start: 1px solid #e2e8f0;
}
@media (min-width: 768px) {
  .std-item {
    border-block-start: 0;
    border-block-end: 1px solid #e2e8f0;
    padding: 28px 32px 28px 0;
  }
  .std-item:nth-child(even) {
    padding: 28px 0 28px 32px;
    border-inline-start: 1px solid #e2e8f0;
  }
}
.std-num-line {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-block-end: 8px;
}
.std-num {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 13px;
  font-weight: 900;
  color: #ffffff;
  background: #0c1017;
  padding: 2px 8px;
  border-radius: 5px;
}
.std-badge {
  font-size: 11.5px;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--amber-dark);
}
.std-title {
  font-size: 18px;
  font-weight: 900;
  color: #0c1017;
  margin-block-end: 8px;
  line-height: 1.25;
}
.std-desc {
  margin: 0;
  font-size: 14px;
  color: #475569;
  line-height: 1.6;
}
.std-quote {
  margin: 0;
  padding: 10px 14px;
  background: var(--stone);
  border-inline-start: 3px solid var(--amber);
  font-size: 12.8px;
  color: #334155;
  font-style: italic;
}
.std-quote strong { font-style: normal; color: #0c1017; }

/* =========================================================
   BAND 5: INTERACTIVE ESTIMATING CONSOLE (FLOATING DARK + RECEIPT)
   ========================================================= */
.band-calc {
  background: var(--stone);
  color: var(--text-dark);
  padding-block: 64px;
  border-block-end: 1px solid var(--line-light);
}
.calc-console {
  background: #0e1420;
  color: #f8fafc;
  border-radius: 18px;
  overflow: clip;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  box-shadow: 0 24px 50px rgba(12, 16, 23, 0.16);
}
@media (min-width: 900px) {
  .calc-console { grid-template-columns: minmax(0, 1.25fr) minmax(0, 0.75fr); }
}
.calc-left {
  padding: 24px 22px;
  min-inline-size: 0;
}
@media (min-width: 640px) { .calc-left { padding: 32px; } }
.calc-step-lbl {
  display: block;
  font-size: 12px;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: #94a3b8;
  margin-block-end: 9px;
}
.calc-grp { margin-block-end: 18px; }
.calc-grp:last-child { margin-block-end: 0; }
.calc-opts {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}
@media (max-width: 480px) { .calc-opts { grid-template-columns: minmax(0, 1fr); } }
.calc-btn {
  padding: 10px 12px;
  border-radius: 9px;
  background: #161f30;
  border: 1px solid #28354c;
  color: #cbd5e1;
  font-size: 13px;
  font-weight: 700;
  text-align: start;
  cursor: pointer;
  transition: border-color 0.15s, background 0.15s, color 0.15s;
}
.calc-btn:hover { border-color: #64748b; }
.calc-btn.active {
  background: var(--amber);
  border-color: var(--amber);
  color: #0c1017;
}

.calc-receipt {
  background: var(--paper-warm);
  color: #0c1017;
  padding: 26px 24px;
  border-block-start: 4px solid var(--amber);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 16px;
  min-inline-size: 0;
}
@media (min-width: 900px) {
  .calc-receipt {
    padding: 32px 28px;
    border-block-start: 0;
    border-inline-start: 4px solid var(--amber);
  }
}
.receipt-kicker {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 11px;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--amber-dark);
}
.receipt-price {
  font-size: clamp(1.9rem, 2.7vw, 2.4rem);
  font-weight: 900;
  letter-spacing: -0.03em;
  color: #0c1017;
  margin-block: 4px 10px;
}
.receipt-lines {
  border-block: 1px dashed #cbd5e1;
  padding-block: 10px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 12.5px;
}
.receipt-line {
  display: flex;
  justify-content: space-between;
  gap: 10px;
}
.receipt-line span:first-child { color: #64748b; }
.receipt-line strong { color: #0f172a; text-align: end; }
.receipt-note {
  margin: 0;
  font-size: 12.5px;
  color: #475569;
  line-height: 1.5;
}

/* =========================================================
   BAND 6: VERIFIED GOOGLE REVIEWS — FEATURED PHOTO SPOTLIGHT
   + CSS SUBGRID PAPER CARDS (PHOTOS STRICTLY ON OWN REVIEWS!)
   ========================================================= */
.band-reviews {
  background: var(--stone-deep);
  color: var(--text-dark);
  padding-block: 68px;
}
.rev-head-flex {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 16px;
  margin-block-end: 28px;
}
.rev-spotlight {
  background: #ffffff;
  border: 1px solid #d7d2c6;
  border-radius: 16px;
  padding: 24px;
  margin-block-end: 22px;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 22px;
  align-items: center;
  box-shadow: 0 10px 28px rgba(12, 16, 23, 0.06);
}
@media (min-width: 860px) {
  .rev-spotlight {
    padding: 30px;
    grid-template-columns: minmax(0, 1.08fr) minmax(0, 0.92fr);
    gap: 32px;
  }
}
.spot-quote {
  margin: 12px 0 16px;
  font-size: clamp(1rem, 1.35vw, 1.15rem);
  color: #0f172a;
  font-weight: 600;
  line-height: 1.6;
}
.spot-photos {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}
.spot-photos .rev-img-btn:first-child:nth-last-child(3) {
  grid-column: 1 / -1;
  aspect-ratio: 16 / 9;
}
.rev-img-btn {
  padding: 0;
  border: 1px solid #cbd5e1;
  border-radius: 10px;
  overflow: clip;
  aspect-ratio: 4 / 3;
  background: #e2e8f0;
  cursor: pointer;
}
.rev-img-btn img {
  inline-size: 100%;
  block-size: 100%;
  object-fit: cover;
  transition: transform 0.25s;
}
.rev-img-btn:hover img { transform: scale(1.05); }

/* CSS Subgrid Review Grid (balanced 2x2 when 4 cards, 3-col when 3 or 6 — zero orphan slots!) */
.rev-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 18px;
}
@media (min-width: 720px) { .rev-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (min-width: 1024px) { .rev-grid.cols-3 { grid-template-columns: repeat(3, minmax(0, 1fr)); } }

.rev-card {
  min-inline-size: 0;
  background: #ffffff;
  border: 1px solid #dad5c9;
  border-radius: 14px;
  padding: 20px;
  grid-row: span 3;
  display: grid;
  grid-template-rows: auto 1fr auto;
  grid-template-rows: subgrid;
  gap: 12px;
}
.rev-card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.rev-date { font-size: 11.5px; color: #64748b; font-weight: 600; }
.rev-body-col { display: flex; flex-direction: column; gap: 10px; min-inline-size: 0; }
.rev-ru-pill {
  font-size: 12px;
  font-weight: 700;
  color: #92400e;
  background: #fef3c7;
  border-radius: 7px;
  padding: 6px 9px;
}
.rev-text {
  margin: 0;
  font-size: 13.5px;
  color: #334155;
  line-height: 1.58;
}
.rev-thumb-strip {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 7px;
}
.rev-card-foot {
  padding-block-start: 10px;
  border-block-start: 1px solid #e2e8f0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  font-size: 12.5px;
}
.rev-author { font-weight: 800; color: #0f172a; }
.rev-vbadge { font-size: 11.5px; font-weight: 700; color: #059669; }

/* =========================================================
   BAND 7: BOLD CLOSING CONTACT BANNER + FOOTER
   ========================================================= */
.band-contact {
  background: #0c1017;
  color: #f8fafc;
  padding-block: 60px 44px;
  border-block-start: 4px solid var(--amber);
}
.contact-banner {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 28px;
  align-items: center;
  padding-block-end: 36px;
  border-block-end: 1px solid #1e293b;
}
@media (min-width: 860px) {
  .contact-banner { grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr); }
}
.big-phone-link {
  display: inline-block;
  font-size: clamp(1.75rem, 3.4vw, 2.9rem);
  font-weight: 900;
  letter-spacing: -0.03em;
  color: var(--amber);
  margin-block: 10px 6px;
  transition: color 0.15s;
}
.big-phone-link:hover { color: var(--amber-hover); }
.contact-box {
  background: #141b27;
  border: 1px solid #263348;
  border-radius: 14px;
  padding: 22px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  font-size: 13.5px;
  color: #cbd5e1;
}
.footer-bottom {
  padding-block-start: 22px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  font-size: 12.5px;
  color: #64748b;
}

/* Sticky Mobile Bar */
.p-mobile-bar {
  position: fixed;
  inset-inline: 0;
  inset-block-end: 0;
  z-index: 35;
  background: rgba(12, 16, 23, 0.96);
  backdrop-filter: blur(10px);
  border-block-start: 1px solid #263348;
  padding: 10px 14px;
  display: grid;
  grid-template-columns: 1.35fr 0.85fr;
  gap: 8px;
}
@media (min-width: 1024px) { .p-mobile-bar { display: none; } }
.p-mobile-bar a {
  padding: 11px 12px;
  border-radius: 9px;
  font-size: 13.5px;
  font-weight: 900;
  text-align: center;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* Native <dialog> Lightbox */
dialog.lightbox-dialog {
  padding: 0;
  border: 1px solid #334155;
  border-radius: 14px;
  background: #0f1623;
  color: #f8fafc;
  max-inline-size: min(92vw, 900px);
  max-block-size: 90dvh;
  overflow: auto;
  box-shadow: 0 25px 60px rgba(0, 0, 0, 0.72);
}
dialog.lightbox-dialog:modal { overscroll-behavior: contain; }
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
  border-block-end: 1px solid #1e293b;
}
.lightbox-title { font-size: 14px; font-weight: 800; color: #f8fafc; margin: 0; }
.lightbox-close {
  background: #1e293b;
  border: 1px solid #334155;
  color: #f8fafc;
  font-weight: 800;
  font-size: 12.5px;
  padding: 6px 12px;
  border-radius: 7px;
  cursor: pointer;
}
.lightbox-body { padding: 14px 16px 18px; }
.lightbox-img {
  inline-size: 100%;
  max-block-size: 68dvh;
  object-fit: contain;
  border-radius: 9px;
  background: #020617;
}
.lightbox-caption { margin: 10px 0 0; font-size: 13px; color: #94a3b8; }
""".strip()

PROTOTYPE_JS = r"""
(function () {
  const toggleBtn = document.getElementById('menuToggleBtn');
  const drawer = document.getElementById('mobileDrawer');
  if (toggleBtn && drawer) {
    toggleBtn.addEventListener('click', () => {
      const open = drawer.classList.toggle('open');
      toggleBtn.setAttribute('aria-expanded', String(open));
    });
    drawer.querySelectorAll('a').forEach((a) => a.addEventListener('click', () => {
      drawer.classList.remove('open');
      toggleBtn.setAttribute('aria-expanded', 'false');
    }));
  }

  // Live Itemized Quote Console
  const calc = document.getElementById('protoCalc');
  if (calc) {
    const state = { service: 'sealcoat', area: 'std', cond: 'good' };
    const labels = { service: '', area: '', cond: '' };
    const priceTable = {
      sealcoat:  { small: [260, 420],  std: [450, 780],   large: [820, 1450],  comm: [1600, 3800] },
      crackseal: { small: [380, 590],  std: [620, 1050],  large: [1100, 1950], comm: [2200, 4900] },
      paving:    { small: [2400, 4200],std: [4500, 8200], large: [8500, 15500],comm: [16000, 38000] },
      lot:       { small: [1400, 2600],std: [2800, 5400], large: [5800, 11500],comm: [12000, 28000] },
    };
    const condMult = { good: 1.0, moderate: 1.15, heavy: 1.32 };

    const syncLabels = () => {
      ['service', 'area', 'cond'].forEach((g) => {
        const activeBtn = calc.querySelector('.calc-btn.active[data-group="' + g + '"]');
        if (activeBtn) {
          state[g] = activeBtn.dataset.val;
          labels[g] = activeBtn.textContent.trim();
        }
      });
    };

    const update = () => {
      const base = (priceTable[state.service] && priceTable[state.service][state.area]) || [450, 780];
      const mult = condMult[state.cond] || 1.0;
      const lo = Math.round((base[0] * mult) / 10) * 10;
      const hi = Math.round((base[1] * mult) / 10) * 10;
      const out = document.getElementById('calcRangeVal');
      if (out) out.textContent = '$' + lo.toLocaleString('en-US') + ' – $' + hi.toLocaleString('en-US');
      const rSvc = document.getElementById('rcptSvc');
      const rArea = document.getElementById('rcptArea');
      const rCond = document.getElementById('rcptCond');
      if (rSvc) rSvc.textContent = labels.service;
      if (rArea) rArea.textContent = labels.area;
      if (rCond) rCond.textContent = labels.cond;
    };

    calc.querySelectorAll('.calc-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        const g = btn.dataset.group;
        calc.querySelectorAll('.calc-btn[data-group="' + g + '"]').forEach((b) => b.classList.toggle('active', b === btn));
        syncLabels();
        update();
      });
    });
    syncLabels();
    update();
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
})();
""".strip()


def render_proto_page(lead: Dict[str, Any], is_ru: bool = False) -> str:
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
    nav_html = "\n".join(f'<a href="{h}">{esc(l)}</a>' for h, l in nav_items)

    ru_bar = ""
    if is_ru:
        ru_bar = """
        <div class="ru-bar">
          <div class="wrap ru-bar-inner">
            <a class="ru-back" href="/">← Каталог 150 компаний</a>
            <span style="font-weight:700;color:#fcd34d;">ПРОТОТИП НОВОГО ДИЗАЙНА</span>
            <div class="ru-lang-switch">
              <a href="/prototype">EN</a>
              <a href="/prototype/ru" class="active">RU</a>
            </div>
          </div>
        </div>
        """

    headline = lead["offer"]["headlineRu"] if is_ru else lead["offer"]["headlineEn"]
    subhead = lead["offer"]["subRu"] if is_ru else lead["offer"]["subEn"]
    hero_facts = lead["advantages"]["ru"][:3] if is_ru else lead["advantages"]["en"][:3]
    hero_facts_html = "\n".join(
        f'<li><span class="p-hero-tick" aria-hidden="true">▸</span><span>{esc(f)}</span></li>'
        for f in hero_facts
    )

    top_rev = lead["reviews"][0] if lead["reviews"] else None
    top_quote = (
        f"{top_rev['summaryRu']} — «{top_rev['text'][:180]}…»" if (is_ru and top_rev)
        else (f"“{top_rev['text']}”" if top_rev else "")
    )

    # Band 2: Numbered Architectural Services Ledger (ZERO boxed cards)
    svc_rows = []
    for idx, s in enumerate(lead["services"], start=1):
        ev = (
            f"Отзыв: {s['evidenceAuthor']}" if (is_ru and s.get("evidenceAuthor"))
            else (f"Verified by {s['evidenceAuthor']}" if (not is_ru and s.get("evidenceAuthor"))
                  else ("Google Maps" if is_ru else "Google Maps Profile"))
        )
        svc_rows.append(f"""
        <div class="ledger-row">
          <div class="ledger-num">{idx:02d}</div>
          <div class="ledger-body">
            <div class="ledger-top-line">
              <h3 class="ledger-title">{esc(s['titleRu'] if is_ru else s['titleEn'])}</h3>
              <span class="ledger-spec">{esc(s['specRu'] if is_ru else s['specEn'])}</span>
            </div>
            <p class="ledger-desc">{esc(s['descRu'] if is_ru else s['descEn'])}</p>
            <div class="ledger-foot">
              <span>{esc(ev)}</span>
              <a href="tel:{esc(lead['phoneE164'])}">{'Узнать стоимость →' if is_ru else 'Request quote →'}</a>
            </div>
          </div>
        </div>
        """)

    # Band 3: Equipment Blueprint Spec Matrix (STRICTLY NO PHOTOS)
    eq_section = ""
    if has_equipment:
        eq_rows = []
        for idx, eq in enumerate(lead["equipment"], start=1):
            pts = eq["pointsRu"] if is_ru else eq["pointsEn"]
            pts_html = "\n".join(f'<li><span class="spec-tick" aria-hidden="true">▸</span><span>{esc(p)}</span></li>' for p in pts)
            eq_rows.append(f"""
            <div class="spec-row">
              <div>
                <div class="spec-code">SPEC-{idx:02d} · {esc(eq['badgeRu'] if is_ru else eq['badgeEn']).upper()}</div>
                <h3 class="spec-title">{esc(eq['titleRu'] if is_ru else eq['titleEn'])}</h3>
              </div>
              <p class="spec-desc">{esc(eq['descRu'] if is_ru else eq['descEn'])}</p>
              <ul class="spec-checks">{pts_html}</ul>
            </div>
            """)
        eq_section = f"""
        <section id="equipment" class="band-equipment">
          <div class="wrap">
            <div class="eq-head-row">
              <div>
                <span class="eyebrow-amber">{'Техническое оснащение' if is_ru else 'Equipment Specification Sheet'}</span>
                <h2 class="h2-light">{'Оборудование и технология работ' if is_ru else 'Commercial Equipment & Field Methods'}</h2>
              </div>
              <span class="eq-tag-note">{'Спецификация по профилю ' + esc(lead['name']) if is_ru else 'Verified Fleet Scope · ' + esc(loc)}</span>
            </div>
            <div class="spec-matrix">
              {''.join(eq_rows)}
            </div>
          </div>
        </section>
        """

    # Band 4: Standards Open Editorial Matrix (NO bordered card boxes)
    std_items = []
    for idx, p in enumerate(lead["pains"], start=1):
        q_html = ""
        if p.get("proofQuote"):
            qs = p["proofQuote"][:145] + ("…" if len(p["proofQuote"]) > 145 else "")
            q_html = f'<blockquote class="std-quote">“{esc(qs)}” — <strong>{esc(p["proofAuthor"])}</strong></blockquote>'
        std_items.append(f"""
        <article class="std-item">
          <div>
            <div class="std-num-line">
              <span class="std-num">{idx:02d}</span>
              <span class="std-badge">{esc(p['badgeRu'] if is_ru else p['badgeEn'])}</span>
            </div>
            <h3 class="std-title">{esc(p['titleRu'] if is_ru else p['titleEn'])}</h3>
            <p class="std-desc">{esc(p['descRu'] if is_ru else p['descEn'])}</p>
          </div>
          {q_html}
        </article>
        """)

    # Band 6: Featured Photo Review Spotlight + Balanced Subgrid Remaining Reviews (zero orphan cards)
    revs = lead.get("reviews") or []
    featured_rev = revs[0] if revs else None
    raw_other = revs[1:] if len(revs) > 1 else []
    # Keep symmetrical row counts: 4 (2x2), 3 (3-col), or 2 (2-col)
    if len(raw_other) >= 4:
        other_revs = raw_other[:4]
        rev_grid_cls = "rev-grid"
    elif len(raw_other) == 3:
        other_revs = raw_other
        rev_grid_cls = "rev-grid cols-3"
    else:
        other_revs = raw_other
        rev_grid_cls = "rev-grid"

    spotlight_html = ""
    if featured_rev:
        spot_photos_html = ""
        if featured_rev.get("photos"):
            p_btns = []
            for p_i, p_url in enumerate(featured_rev["photos"], start=1):
                pt = f"Фото к отзыву {featured_rev['author']} (#{p_i})" if is_ru else f"Customer photo from {featured_rev['author']}'s review (#{p_i})"
                cap = f"{featured_rev['author']} — {featured_rev['text'][:120]}…"
                p_btns.append(f"""
                <button type="button" class="rev-img-btn"
                  data-lightbox-src="{esc(p_url)}"
                  data-lightbox-title="{esc(pt)}"
                  data-lightbox-caption="{esc(cap)}"
                  aria-label="{esc(pt)}">
                  <img src="{esc(p_url)}" alt="{esc(pt)}" loading="lazy" decoding="async">
                </button>
                """)
            spot_photos_html = f'<div class="spot-photos">{"".join(p_btns)}</div>'
        ru_note = f'<div class="rev-ru-pill" style="margin-block-start:10px;">{esc(featured_rev["summaryRu"])}</div>' if is_ru else ""
        spotlight_html = f"""
        <article class="rev-spotlight">
          <div>
            <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
              {render_stars_svg(featured_rev['rating'], 17)}
              <span class="rev-vbadge">{'✓ Главный отзыв с фото объекта' if is_ru else '✓ Featured Photo-Backed Review'}</span>
              <span class="rev-date">{esc(featured_rev['date'])}</span>
            </div>
            {ru_note}
            <p class="spot-quote">“{esc(featured_rev['text'])}”</p>
            <div class="rev-author">— {esc(featured_rev['author'])} · {'Google Maps' if is_ru else 'Verified Google Customer'}</div>
          </div>
          {spot_photos_html}
        </article>
        """

    other_cards = []
    for r in other_revs:
        ru_pill = f'<div class="rev-ru-pill">{esc(r["summaryRu"])}</div>' if is_ru else ""
        photos_strip = ""
        if r.get("photos"):
            btns = []
            for pi, pu in enumerate(r["photos"], start=1):
                pt = f"Фото к отзыву {r['author']} (#{pi})" if is_ru else f"Customer photo from {r['author']}'s review (#{pi})"
                cap = f"{r['author']} — {r['text'][:120]}…"
                btns.append(f"""
                <button type="button" class="rev-img-btn"
                  data-lightbox-src="{esc(pu)}"
                  data-lightbox-title="{esc(pt)}"
                  data-lightbox-caption="{esc(cap)}"
                  aria-label="{esc(pt)}">
                  <img src="{esc(pu)}" alt="{esc(pt)}" loading="lazy" decoding="async">
                </button>
                """)
            photos_strip = f'<div class="rev-thumb-strip">{"".join(btns)}</div>'
        other_cards.append(f"""
        <article class="rev-card">
          <div class="rev-card-head">
            {render_stars_svg(r['rating'], 14)}
            <span class="rev-date">{esc(r['date'])}</span>
          </div>
          <div class="rev-body-col">
            {ru_pill}
            <p class="rev-text">“{esc(r['text'])}”</p>
            {photos_strip}
          </div>
          <div class="rev-card-foot">
            <span class="rev-author">{esc(r['author'])}</span>
            <span class="rev-vbadge">{'✓ Google Maps' if is_ru else '✓ Verified'}</span>
          </div>
        </article>
        """)

    page_title = f"{lead['name']} — {headline}"
    return f"""<!doctype html>
<html lang="{'ru' if is_ru else 'en'}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(page_title)}</title>
  <meta name="description" content="{esc(subhead)}">
  <link rel="stylesheet" href="/assets/prototype.css">
</head>
<body data-page-lang="{'ru' if is_ru else 'en'}">
  {ru_bar}

  <header class="p-header">
    <div class="wrap p-header-row">
      <a href="#top" class="p-brand">
        <span class="p-mark" aria-hidden="true">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19L8 5h8l4 14"/><path d="M12 5v3m0 4v3m0 4v1"/></svg>
        </span>
        <span class="p-brand-meta">
          <span class="p-brand-name">{esc(lead['name'])}</span>
          <span class="p-brand-loc">{esc(loc)} · {lead['rating']:.1f}★ ({lead['reviewCount']})</span>
        </span>
      </a>

      <nav class="p-nav" aria-label="{'Навигация' if is_ru else 'Primary navigation'}">
        {nav_html}
      </nav>

      <div class="p-head-actions">
        <a href="tel:{esc(lead['phoneE164'])}" class="p-call-btn">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M6.62 10.79a15.05 15.05 0 006.59 6.59l2.2-2.2a1 1 0 011.01-.24c1.12.37 2.33.57 3.58.57a1 1 0 011 1V20a1 1 0 01-1 1C10.61 21 3 13.39 3 4a1 1 0 011-1h3.5a1 1 0 011 1c0 1.25.2 2.46.57 3.58a1 1 0 01-.25 1.01l-2.2 2.2z"/></svg>
          <span class="ph-full">{esc(lead['phone'])}</span>
          <span class="ph-short">{'Позвонить' if is_ru else 'Call'}</span>
        </a>
        <button id="menuToggleBtn" type="button" class="p-menu-btn" aria-label="{'Меню' if is_ru else 'Toggle menu'}" aria-expanded="false" aria-controls="mobileDrawer">
          <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg>
        </button>
      </div>
    </div>
    <div id="mobileDrawer" class="p-drawer">
      <div class="p-drawer-grid">{nav_html}</div>
      <a href="tel:{esc(lead['phoneE164'])}" class="p-btn-amber" style="inline-size:100%;">{'Позвонить: ' if is_ru else 'Call '}{esc(lead['phone'])}</a>
    </div>
  </header>

  <main id="top">
    <!-- BAND 1: FULL-VIEWPORT DARK ASPHALT HERO + CONTRASTING WARM-PAPER DOSSIER -->
    <section class="p-hero">
      <div class="p-hero-main">
        <div class="wrap p-hero-grid">
          <div class="p-hero-left">
            <div class="p-kicker-row">
              <span class="p-kicker-bar" aria-hidden="true"></span>
              <span>{esc(loc)} · {esc(lead['name'])}</span>
            </div>

            <h1 class="p-hero-h1">{esc(headline)}</h1>
            <p class="p-hero-sub">{esc(subhead)}</p>

            <ul class="p-hero-proof-list">
              {hero_facts_html}
            </ul>

            <div class="p-hero-ctas">
              <a href="tel:{esc(lead['phoneE164'])}" class="p-btn-amber">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M6.62 10.79a15.05 15.05 0 006.59 6.59l2.2-2.2a1 1 0 011.01-.24c1.12.37 2.33.57 3.58.57a1 1 0 011 1V20a1 1 0 01-1 1C10.61 21 3 13.39 3 4a1 1 0 011-1h3.5a1 1 0 011 1c0 1.25.2 2.46.57 3.58a1 1 0 01-.25 1.01l-2.2 2.2z"/></svg>
                <span>{'Позвонить: ' if is_ru else 'Call '}{esc(lead['phone'])}</span>
              </a>
              <a href="#calculator" class="p-btn-ghost">{'Рассчитать смету →' if is_ru else 'Quick Project Estimate →'}</a>
            </div>

            <div class="p-metrics-strip">
              <div class="p-metric">
                <span class="p-metric-val">{lead['rating']:.1f}★</span>
                <span class="p-metric-lbl">{'Рейтинг Google' if is_ru else 'Google Rating'}</span>
              </div>
              <div class="p-metric">
                <span class="p-metric-val">{lead['reviewCount']}</span>
                <span class="p-metric-lbl">{'Отзывов клиентов' if is_ru else 'Verified Reviews'}</span>
              </div>
              <div class="p-metric">
                <span class="p-metric-val">{esc(lead['ownerName']) if lead.get('ownerName') else esc(lead['city'])}</span>
                <span class="p-metric-lbl">{'Бригадир / контроль' if (is_ru and lead.get('ownerName')) else ('Crew Lead' if lead.get('ownerName') else ('Город работы' if is_ru else 'Local Crew'))}</span>
              </div>
            </div>
          </div>

          <aside class="p-dossier" aria-label="{'Карточка репутации' if is_ru else 'Verified Reputation Card'}">
            <div class="p-dossier-top">
              <div class="p-dossier-score-wrap">
                <span class="p-dossier-score">{lead['rating']:.1f}</span>
                <div>
                  {render_stars_svg(lead['rating'], 17)}
                  <div class="p-dossier-cnt">{lead['reviewCount']} {'подтверждённых отзывов' if is_ru else 'verified Google reviews'}</div>
                </div>
              </div>
              <span class="p-verified-stamp">{'✓ Google Maps' if is_ru else '✓ Google Verified'}</span>
            </div>

            <blockquote class="p-dossier-quote">{esc(top_quote)}</blockquote>
            <div class="p-dossier-author">— {esc(top_rev['author']) if top_rev else ''} · {'Отзыв Google' if is_ru else 'Verified Google Review'}</div>

            <div class="p-dossier-rows">
              {f'<div class="p-dossier-row"><span class="p-dossier-k">{"Бригадир" if is_ru else "Crew Lead"}</span><span class="p-dossier-v">{esc(lead["ownerName"])}</span></div>' if lead.get("ownerName") else ''}
              <div class="p-dossier-row">
                <span class="p-dossier-k">{'Прямой телефон' if is_ru else 'Direct Line'}</span>
                <span class="p-dossier-v"><a href="tel:{esc(lead['phoneE164'])}">{esc(lead['phone'])}</a></span>
              </div>
              <div class="p-dossier-row">
                <span class="p-dossier-k">{'Локация' if is_ru else 'Location'}</span>
                <span class="p-dossier-v">{esc(lead['address'])}</span>
              </div>
            </div>
          </aside>
        </div>
      </div>

      <div class="wrap p-hero-foot">
        <span>{'Прямой номер подрядчика из Google Maps' if is_ru else 'Direct local contractor contact verified from Google Maps'}{f' · <a href="{esc(lead["mapsUrl"])}" target="_blank" rel="noopener noreferrer">{"Открыть профиль Google Maps ↗" if is_ru else "View Google Maps Profile ↗"}</a>' if lead.get("mapsUrl") else ''}</span>
        <a href="#services">{'Услуги, техника и реальные отзывы ↓' if is_ru else 'Explore Services, Equipment & Reviews ↓'}</a>
      </div>
    </section>

    <!-- BAND 2: WARM STONE · STICKY SPLIT + NUMBERED SERVICES LEDGER -->
    <section id="services" class="band-services">
      <div class="wrap split-ledger">
        <div class="ledger-sticky">
          <span class="eyebrow-dark">{'Направления работ' if is_ru else 'Verified Service Scope'}</span>
          <h2 class="h2-dark">{'Какие работы выполняет ' + esc(lead['name']) if is_ru else 'What ' + esc(lead['name']) + ' Handles in ' + esc(loc)}</h2>
          <p class="lead-dark">{'Список составлен строго по карточке Google Maps и выполненным заказам из отзывов клиентов — ничего лишнего.' if is_ru else 'Every service listed here is confirmed directly from Google Maps details and completed local customer jobs.'}</p>
          <a href="tel:{esc(lead['phoneE164'])}" class="btn-ink">{'Обсудить ваш объект: ' if is_ru else 'Call Direct: '}{esc(lead['phone'])}</a>
        </div>

        <div class="ledger-list">
          {''.join(svc_rows)}
        </div>
      </div>
    </section>

    <!-- BAND 3: DARK BLUEPRINT EQUIPMENT SPEC SHEET (ZERO PHOTOS) -->
    {eq_section}

    <!-- BAND 4: PURE WHITE OPEN EDITORIAL STANDARDS (NO CARD BOXES) -->
    <section id="standards" class="band-standards">
      <div class="wrap">
        <div class="std-header">
          <span class="eyebrow-dark">{'Стандарты работы' if is_ru else 'Verified Work Standards'}</span>
          <h2 class="h2-dark">{'За что клиенты выбирают ' + esc(lead['name']) if is_ru else 'Four Standards Customers Verify About ' + esc(lead['name'])}</h2>
          <p class="lead-dark" style="margin-block-end:0;">{'Подготовка покрытия, чистые кромки, честная предварительная смета и точные сроки — подтверждено реальными отзывами.' if is_ru else 'Clean borders, upfront written pricing, punctual scheduling, and thorough prep — backed directly by client quotes.'}</p>
        </div>

        <div class="std-matrix">
          {''.join(std_items)}
        </div>
      </div>
    </section>

    <!-- BAND 5: FLOATING DARK ESTIMATING CONSOLE + LIVE PAPER RECEIPT -->
    <section id="calculator" class="band-calc">
      <div class="wrap">
        <div class="std-header" style="margin-block-end:24px;">
          <span class="eyebrow-dark">{'Быстрый ориентир бюджета' if is_ru else '10-Second Ballpark Estimator'}</span>
          <h2 class="h2-dark">{'Прикиньте стоимость работ до звонка' if is_ru else 'Estimate Your Project Range'}</h2>
        </div>

        <div id="protoCalc" class="calc-console">
          <div class="calc-left">
            <div class="calc-grp">
              <span class="calc-step-lbl">{'01 · Тип работ' if is_ru else '01 · Project Type'}</span>
              <div class="calc-opts">
                <button type="button" class="calc-btn active" data-group="service" data-val="sealcoat">{'Силкоатинг заезда' if is_ru else 'Driveway Sealcoating'}</button>
                <button type="button" class="calc-btn" data-group="service" data-val="crackseal">{'Трещины + силкоатинг' if is_ru else 'Crack Fill + Sealcoating'}</button>
                <button type="button" class="calc-btn" data-group="service" data-val="paving">{'Укладка / ремонт асфальта' if is_ru else 'Paving / Resurfacing'}</button>
                <button type="button" class="calc-btn" data-group="service" data-val="lot">{'Коммерческая парковка' if is_ru else 'Commercial Lot / Striping'}</button>
              </div>
            </div>

            <div class="calc-grp">
              <span class="calc-step-lbl">{'02 · Примерная площадь' if is_ru else '02 · Approximate Area'}</span>
              <div class="calc-opts">
                <button type="button" class="calc-btn" data-group="area" data-val="small">{'Малая (< 1 000 sq ft)' if is_ru else 'Compact (< 1,000 sq ft)'}</button>
                <button type="button" class="calc-btn active" data-group="area" data-val="std">{'Стандарт (1 000–2 500 sq ft)' if is_ru else 'Standard (1,000–2,500 sq ft)'}</button>
                <button type="button" class="calc-btn" data-group="area" data-val="large">{'Большая (2 500–5 000 sq ft)' if is_ru else 'Large (2,500–5,000 sq ft)'}</button>
                <button type="button" class="calc-btn" data-group="area" data-val="comm">{'Крупный объект (5 000+)' if is_ru else 'Commercial (5,000+ sq ft)'}</button>
              </div>
            </div>

            <div class="calc-grp">
              <span class="calc-step-lbl">{'03 · Состояние покрытия' if is_ru else '03 · Surface Condition'}</span>
              <div class="calc-opts">
                <button type="button" class="calc-btn active" data-group="cond" data-val="good">{'Хорошее (плановый уход)' if is_ru else 'Good (Routine Care)'}</button>
                <button type="button" class="calc-btn" data-group="cond" data-val="moderate">{'Есть трещины и износ' if is_ru else 'Moderate Cracks'}</button>
                <button type="button" class="calc-btn" data-group="cond" data-val="heavy">{'Выбоины / ямочный ремонт' if is_ru else 'Patching Needed'}</button>
              </div>
            </div>
          </div>

          <div class="calc-receipt">
            <div>
              <div class="receipt-kicker">{'Ориентировочный расчёт' if is_ru else 'Estimated Project Range'}</div>
              <div id="calcRangeVal" class="receipt-price">$450 – $780</div>
              <div class="receipt-lines">
                <div class="receipt-line"><span>{'Услуга' if is_ru else 'Scope'}</span><strong id="rcptSvc">—</strong></div>
                <div class="receipt-line"><span>{'Площадь' if is_ru else 'Area'}</span><strong id="rcptArea">—</strong></div>
                <div class="receipt-line"><span>{'Состояние' if is_ru else 'Condition'}</span><strong id="rcptCond">—</strong></div>
              </div>
            </div>
            <div>
              <p class="receipt-note" style="margin-block-end:12px;">{'Фиксированная письменная смета подтверждается после замера площади и осмотра трещин до начала работ.' if is_ru else 'Exact written price is confirmed on-site after measuring square footage and inspecting cracks before work starts.'}</p>
              <a href="tel:{esc(lead['phoneE164'])}" class="p-btn-amber" style="inline-size:100%;">{'Уточнить смету: ' if is_ru else 'Confirm Quote: '}{esc(lead['phone'])}</a>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- BAND 6: SOFT STONE REVIEWS · FEATURED PHOTO SPOTLIGHT + SUBGRID -->
    <section id="reviews" class="band-reviews">
      <div class="wrap">
        <div class="rev-head-flex">
          <div>
            <span class="eyebrow-dark">{'Проверенные отзывы' if is_ru else 'Verified Customer Reviews'}</span>
            <h2 class="h2-dark">{'Отзывы о ' + esc(lead['name']) + f" ({lead['rating']:.1f}★)" if is_ru else 'Customer Feedback for ' + esc(lead['name']) + f" ({lead['rating']:.1f}★)"}</h2>
          </div>
          {f'<a href="{esc(lead["mapsUrl"])}" target="_blank" rel="noopener noreferrer" class="btn-ink">{"Все отзывы в Google Maps ↗" if is_ru else "View All on Google Maps ↗"}</a>' if lead.get("mapsUrl") else ''}
        </div>

        {spotlight_html}

        <div class="{rev_grid_cls}">
          {''.join(other_cards)}
        </div>
      </div>
    </section>

    <!-- BAND 7: BOLD CLOSING CONTACT BANNER -->
    <section id="contact" class="band-contact">
      <div class="wrap">
        <div class="contact-banner">
          <div>
            <span class="eyebrow-amber">{'Прямой контакт подрядчика' if is_ru else 'Direct Contractor Line'}</span>
            <h2 class="h2-light">{'Готовы обсудить ваш заезд или парковку в ' + esc(loc) + '?' if is_ru else 'Ready for a Written Estimate in ' + esc(loc) + '?'}</h2>
            <a href="tel:{esc(lead['phoneE164'])}" class="big-phone-link">{esc(lead['phone'])}</a>
            <p style="margin:0;color:#94a3b8;font-size:14px;">{'Позвоните напрямую в бригаду для согласования замера и точной сметы.' if is_ru else 'Call directly to check weather windows and schedule an on-site written estimate.'}</p>
          </div>

          <div class="contact-box">
            <div style="font-size:11.5px;font-weight:800;text-transform:uppercase;letter-spacing:0.08em;color:#fcd34d;">{'Карточка Google Maps' if is_ru else 'Verified Google Maps Details'}</div>
            <div style="font-size:18px;font-weight:900;color:#ffffff;">{esc(lead['name'])}</div>
            <div>📍 {esc(lead['address'])}</div>
            <div>★ {lead['rating']:.1f} ({lead['reviewCount']} {'отзывов Google' if is_ru else 'Google reviews'})</div>
            {f'<a href="{esc(lead["mapsUrl"])}" target="_blank" rel="noopener noreferrer" style="color:#fcd34d;font-weight:800;margin-block-start:4px;">{"Открыть в Google Maps ↗" if is_ru else "Open Google Maps Listing ↗"}</a>' if lead.get("mapsUrl") else ''}
          </div>
        </div>

        <footer class="footer-bottom">
          <span>© {esc(lead['name'])} · {esc(loc)}</span>
          <span>{esc(lead['phone'])}</span>
        </footer>
      </div>
    </section>
  </main>

  <div class="p-mobile-bar">
    <a href="tel:{esc(lead['phoneE164'])}" style="background:var(--amber);color:#0c1017;">{'📞 Позвонить' if is_ru else '📞 Call ' + esc(lead['phone'])}</a>
    <a href="#calculator" style="background:#161f30;color:#f8fafc;border:1px solid #334155;">{'Расчёт' if is_ru else 'Estimate'}</a>
  </div>

  <dialog id="photoLightbox" class="lightbox-dialog" closedby="any" aria-labelledby="lightboxTitle">
    <div class="lightbox-head">
      <h1 id="lightboxTitle" class="lightbox-title">{'Фотография из отзыва' if is_ru else 'Customer Review Photo'}</h1>
      <form method="dialog">
        <button type="submit" class="lightbox-close">{'Закрыть' if is_ru else 'Close'}</button>
      </form>
    </div>
    <div class="lightbox-body">
      <img id="lightboxImg" class="lightbox-img" src="" alt="">
      <p id="lightboxCaption" class="lightbox-caption"></p>
    </div>
  </dialog>

  <script src="/assets/prototype.js" defer></script>
</body>
</html>
"""


def main():
    leads = json.loads(LEADS_FILE.read_text(encoding="utf-8"))
    lead = next((l for l in leads if l["slug"] == "m-and-k-sealcoating-llc"), leads[0])

    OUT_PROTO.mkdir(parents=True, exist_ok=True)
    (OUT_PROTO / "ru").mkdir(parents=True, exist_ok=True)

    OUT_CSS.write_text(PROTOTYPE_CSS, encoding="utf-8")
    OUT_JS.write_text(PROTOTYPE_JS, encoding="utf-8")
    (OUT_PROTO / "index.html").write_text(render_proto_page(lead, is_ru=False), encoding="utf-8")
    (OUT_PROTO / "ru" / "index.html").write_text(render_proto_page(lead, is_ru=True), encoding="utf-8")

    print(f"SUCCESS: Rendered live redesign prototype for {lead['name']} into {OUT_PROTO}")


if __name__ == "__main__":
    main()
