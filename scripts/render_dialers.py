#!/usr/bin/env python3
"""
Generates standalone bilingual (EN/RU) Zadarma Cold-Calling Dialers for:
  - Anna    (50 leads) -> site_data/dialers/anna.html
  - Ainura  (50 leads) -> site_data/dialers/ainura.html
  - Natalia (50 leads) -> site_data/dialers/natalia.html
  - Index              -> site_data/dialers/index.html

Features:
- Outgoing Zadarma number prominently displayed & copyable: +1 (585) 438-0111
- 1-click Copy Number for Zadarma (Async Clipboard API + command/commandfor + fallback)
- Live US local time & calling-window indicator per lead
- Full Asphalt Sealcoating & Paving scripts adapted from the Zonus Playbook PDF
- Prominent RED TABOO alert: NEVER say "Who I'm talking with?" / "Who am I talking to?"
- 7 Outcome buttons wired to POST /api/calls -> Telegram Bot notifications
- Full EN / RU language switcher
- Native <dialog closedby="any"> Call History modal with Safari fallback
"""

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIALER_LEADS_PATH = ROOT / "site_data" / "dialer_leads.json"
OUT_DIR = ROOT / "site_data" / "dialers"

OUTGOING_PHONE_PRETTY = "+1 (585) 438-0111"
OUTGOING_PHONE_RAW = "+15854380111"

MANAGERS = [
    {
        "id": "anna",
        "nameEn": "Anna",
        "nameRu": "Анна",
        "tzIana": "Europe/Madrid",
        "tzFlag": "🇪🇸",
        "tzLabelRu": "По Испании (Мадрид)",
        "tzLabelEn": "Spain Time (Madrid)",
    },
    {
        "id": "ainura",
        "nameEn": "Ainura",
        "nameRu": "Айнура",
        "tzIana": "Asia/Bishkek",
        "tzFlag": "🇰🇬",
        "tzLabelRu": "По Кыргызстану (Бишкек)",
        "tzLabelEn": "Kyrgyzstan Time (Bishkek)",
    },
    {
        "id": "natalia",
        "nameEn": "Natalia",
        "nameRu": "Наталья",
        "tzIana": "Europe/Moscow",
        "tzFlag": "🇷🇺",
        "tzLabelRu": "По Москве (MSK)",
        "tzLabelEn": "Moscow Time (MSK)",
    },
]


def esc(v: str) -> str:
    return html.escape(v or "", quote=True)


def render_dialer_html(mgr: dict, leads: list) -> str:
    leads_json = json.dumps(leads, ensure_ascii=False).replace("</", "<\\/")
    mgr_json = json.dumps(mgr, ensure_ascii=False)

    return f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Zonus Dialer — {esc(mgr['nameRu'])} ({len(leads)} Asphalt Leads)</title>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; }}
    html {{ overflow-x: clip; -webkit-text-size-adjust: 100%; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif;
      background: #090d16;
      color: #e2e8f0;
      line-height: 1.5;
      overflow-x: clip;
      padding-bottom: 40px;
    }}
    a {{ color: inherit; text-decoration: none; }}
    button {{ font-family: inherit; }}
    h1, h2, h3 {{ margin: 0; text-wrap: balance; }}
    p {{ text-wrap: pretty; }}

    .topbar {{
      position: sticky;
      top: 0;
      z-index: 40;
      background: rgba(12, 18, 30, 0.95);
      backdrop-filter: blur(12px);
      border-bottom: 1px solid #1e293b;
    }}
    .wrap {{
      width: 100%;
      max-width: 1180px;
      margin: 0 auto;
      padding: 0 14px;
    }}
    .topbar-row {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      flex-wrap: wrap;
      padding: 10px 0;
    }}
    .mgr-pill {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      background: #0f172a;
      border: 1px solid rgba(245, 158, 11, 0.4);
      padding: 6px 12px;
      border-radius: 10px;
      font-size: 13px;
      font-weight: 800;
      color: #fff;
    }}
    .dot-live {{
      width: 8px; height: 8px; border-radius: 999px; background: #22c55e;
      box-shadow: 0 0 8px rgba(34, 197, 94, 0.8);
    }}
    .outbound-pill {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      background: rgba(16, 185, 129, 0.12);
      border: 1px solid rgba(16, 185, 129, 0.38);
      padding: 5px 10px;
      border-radius: 10px;
      font-size: 12px;
      color: #a7f3d0;
    }}
    .outbound-num {{
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-weight: 800;
      color: #ffffff;
      font-size: 13px;
    }}
    .mini-copy-btn {{
      background: #065f46;
      border: 1px solid #10b981;
      color: #ecfdf5;
      border-radius: 7px;
      padding: 3px 8px;
      font-size: 11px;
      font-weight: 700;
      cursor: pointer;
      min-inline-size: 24px;
      min-block-size: 24px;
    }}
    .mini-copy-btn:hover {{ background: #047857; }}
    .topbar-right {{
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }}
    .lang-toggle {{
      display: inline-flex;
      background: #0f172a;
      border: 1px solid #334155;
      border-radius: 9px;
      padding: 2px;
    }}
    .lang-btn {{
      border: 0;
      background: transparent;
      color: #94a3b8;
      font-weight: 800;
      font-size: 12px;
      padding: 5px 10px;
      border-radius: 7px;
      cursor: pointer;
    }}
    .lang-btn.active {{
      background: #f59e0b;
      color: #090d16;
    }}
    .btn-ghost {{
      background: #1e293b;
      border: 1px solid #334155;
      color: #e2e8f0;
      font-size: 12px;
      font-weight: 700;
      padding: 7px 11px;
      border-radius: 9px;
      cursor: pointer;
    }}
    .btn-ghost:hover {{ background: #334155; }}

    /* Progress bar strip */
    .progress-strip {{
      margin-top: 14px;
      background: #111827;
      border: 1px solid #1f2937;
      border-radius: 14px;
      padding: 12px 14px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
    }}
    .prog-left {{
      display: flex;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
      font-size: 12.5px;
    }}
    .prog-track {{
      width: 140px;
      height: 8px;
      background: #090d16;
      border-radius: 999px;
      border: 1px solid #1f2937;
      overflow: hidden;
    }}
    .prog-fill {{
      height: 100%;
      background: linear-gradient(90deg, #f59e0b, #22c55e);
      transition: width 0.25s;
    }}
    .lead-select {{
      background: #090d16;
      border: 1px solid #334155;
      color: #f8fafc;
      border-radius: 8px;
      padding: 5px 9px;
      font-size: 12px;
      max-width: 240px;
    }}
    .stats-pills {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      font-size: 11.5px;
      font-weight: 700;
    }}
    .sp {{ padding: 4px 8px; border-radius: 7px; border: 1px solid #263348; background: #0b111e; }}
    .sp-green {{ color: #6ee7b7; border-color: rgba(16,185,129,0.4); }}
    .sp-blue {{ color: #7dd3fc; border-color: rgba(56,189,248,0.4); }}
    .sp-amber {{ color: #fcd34d; border-color: rgba(245,158,11,0.4); }}

    /* STRICT TABOO ALERT BANNER */
    .taboo-banner {{
      margin-top: 12px;
      background: linear-gradient(90deg, rgba(153, 27, 27, 0.34), rgba(127, 29, 29, 0.18));
      border: 1px solid rgba(248, 113, 113, 0.55);
      border-radius: 14px;
      padding: 11px 14px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 8px 16px;
      font-size: 12.5px;
    }}
    .taboo-main {{
      color: #fecaca;
      font-weight: 800;
    }}
    .taboo-main code {{
      background: rgba(239, 68, 68, 0.25);
      color: #ffffff;
      padding: 2px 6px;
      border-radius: 5px;
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    }}
    .taboo-alt {{
      color: #cbd5e1;
      font-size: 12px;
    }}

    /* MAIN 2-COLUMN WORKSPACE */
    .grid-main {{
      margin-top: 14px;
      display: grid;
      grid-template-columns: minmax(0, 1fr);
      gap: 14px;
      align-items: start;
    }}
    @media (min-width: 980px) {{
      .grid-main {{ grid-template-columns: minmax(0, 1.18fr) minmax(0, 0.82fr); }}
    }}
    .col {{ display: flex; flex-direction: column; gap: 14px; min-width: 0; }}

    .panel {{
      background: #111827;
      border: 1px solid #1f2937;
      border-radius: 16px;
      padding: 16px;
      min-width: 0;
    }}
    .card-badges {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 7px;
      margin-bottom: 10px;
    }}
    .badge {{
      display: inline-flex;
      align-items: center;
      gap: 5px;
      font-size: 11.5px;
      font-weight: 700;
      padding: 4px 9px;
      border-radius: 7px;
      background: #1e293b;
      color: #cbd5e1;
      border: 1px solid #334155;
    }}
    .badge-tz {{ background: rgba(56,189,248,0.14); color: #7dd3fc; border-color: rgba(56,189,248,0.35); }}
    .badge-rating {{ background: rgba(245,158,11,0.14); color: #fcd34d; border-color: rgba(245,158,11,0.35); }}
    .badge-owner {{ background: rgba(16,185,129,0.14); color: #6ee7b7; border-color: rgba(16,185,129,0.35); }}
    .badge-web {{ background: rgba(251,113,133,0.14); color: #fda4af; border-color: rgba(251,113,133,0.35); }}

    .company-name {{
      font-size: clamp(1.2rem, 2vw, 1.55rem);
      font-weight: 900;
      color: #ffffff;
      line-height: 1.2;
      margin-bottom: 6px;
      overflow-wrap: anywhere;
    }}
    .company-meta {{
      font-size: 12.5px;
      color: #94a3b8;
      display: flex;
      flex-direction: column;
      gap: 4px;
      margin-bottom: 12px;
    }}
    .tz-box {{
      background: #0b111e;
      border: 1px solid #263348;
      border-radius: 12px;
      padding: 11px 12px;
      display: flex;
      flex-direction: column;
      gap: 9px;
      font-size: 12px;
      margin-bottom: 12px;
    }}
    .tz-head {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 6px 12px;
      padding-bottom: 8px;
      border-bottom: 1px solid #1e293b;
    }}
    .tz-windows-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 8px;
    }}
    @media (max-width: 520px) {{
      .tz-windows-grid {{ grid-template-columns: minmax(0, 1fr); }}
    }}
    .tz-win-card {{
      background: #111827;
      border: 1px solid #1f2937;
      border-radius: 9px;
      padding: 8px 10px;
      min-width: 0;
    }}
    .tz-win-card.primary {{
      background: rgba(245, 158, 11, 0.08);
      border-color: rgba(245, 158, 11, 0.36);
    }}
    .tz-win-label {{
      font-size: 11px;
      font-weight: 700;
      color: #94a3b8;
      margin-bottom: 3px;
    }}
    .tz-win-card.primary .tz-win-label {{ color: #fcd34d; }}
    .tz-win-main {{
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 13px;
      font-weight: 900;
      color: #ffffff;
    }}
    .tz-win-alt {{
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 11px;
      color: #cbd5e1;
      margin-top: 2px;
    }}

    /* PRIMARY ZADARMA COPY BUTTON */
    .copy-wrap {{
      position: relative;
      display: flex;
      flex-direction: column;
      gap: 6px;
    }}
    .btn-zadarma-copy {{
      width: 100%;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      flex-wrap: wrap;
      background: linear-gradient(135deg, #22c55e, #10b981);
      color: #052e16;
      border: 0;
      border-radius: 13px;
      padding: 14px 16px;
      font-size: 15px;
      font-weight: 900;
      cursor: pointer;
      box-shadow: 0 10px 24px rgba(16, 185, 129, 0.28);
      transition: transform 0.12s, filter 0.12s;
    }}
    .btn-zadarma-copy:hover {{ filter: brightness(1.06); transform: translateY(-1px); }}
    .btn-zadarma-copy:active {{ transform: scale(0.99); }}
    .btn-zadarma-num {{
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 15px;
      font-weight: 900;
      background: rgba(5, 46, 22, 0.16);
      padding: 4px 10px;
      border-radius: 8px;
    }}
    .copy-status-bubble {{
      font-size: 12px;
      font-weight: 700;
      color: #6ee7b7;
      min-height: 18px;
      opacity: 0;
      transition: opacity 0.15s;
    }}
    .copy-status-bubble.visible {{ opacity: 1; }}

    .quick-links-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 8px;
    }}
    .qlink {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 7px 11px;
      border-radius: 9px;
      font-size: 12px;
      font-weight: 700;
      background: #172033;
      border: 1px solid #2b3a54;
      color: #e2e8f0;
      cursor: pointer;
    }}
    .qlink:hover {{ background: #22304a; }}
    .qlink-accent {{
      background: rgba(245, 158, 11, 0.15);
      border-color: rgba(245, 158, 11, 0.42);
      color: #fcd34d;
    }}

    .lead-intel {{
      margin-top: 12px;
      padding-top: 12px;
      border-top: 1px solid #1e293b;
      font-size: 12px;
      color: #cbd5e1;
      display: flex;
      flex-direction: column;
      gap: 6px;
    }}
    .quote-chip {{
      background: #0b111e;
      border-left: 3px solid #f59e0b;
      padding: 8px 10px;
      border-radius: 0 8px 8px 0;
      font-style: italic;
      color: #cbd5e1;
      font-size: 12px;
    }}

    /* SCRIPT TABS */
    .tabs {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 6px;
      background: #0b111e;
      padding: 4px;
      border-radius: 11px;
      border: 1px solid #1e293b;
      margin-bottom: 12px;
    }}
    @media (max-width: 560px) {{ .tabs {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
    .tab-btn {{
      border: 0;
      background: transparent;
      color: #94a3b8;
      font-size: 12px;
      font-weight: 800;
      padding: 8px 6px;
      border-radius: 8px;
      cursor: pointer;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }}
    .tab-btn.active {{
      background: #f59e0b;
      color: #090d16;
    }}
    .script-block {{
      background: #0b111e;
      border: 1px solid #1e293b;
      border-radius: 12px;
      padding: 12px;
      margin-bottom: 10px;
    }}
    .script-block:last-child {{ margin-bottom: 0; }}
    .script-block-head {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 7px;
      font-size: 11.5px;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: #fcd34d;
    }}
    .script-en {{
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 13px;
      color: #f8fafc;
      white-space: pre-line;
      line-height: 1.55;
    }}
    .script-ru {{
      margin-top: 8px;
      padding-top: 8px;
      border-top: 1px dashed #263348;
      font-size: 12.5px;
      color: #94a3b8;
      white-space: pre-line;
    }}
    .secrets-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 7px;
      margin-bottom: 10px;
    }}
    @media (max-width: 520px) {{ .secrets-grid {{ grid-template-columns: minmax(0, 1fr); }} }}
    .secret-item {{
      background: rgba(245, 158, 11, 0.08);
      border: 1px solid rgba(245, 158, 11, 0.25);
      border-radius: 9px;
      padding: 8px 10px;
      font-size: 11.5px;
      color: #fde68a;
    }}

    /* OUTCOME BUTTONS (7 REQUIRED STATUSES -> TELEGRAM) */
    .outcome-title {{
      font-size: 12px;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: #94a3b8;
      margin-bottom: 10px;
    }}
    .outcomes-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 8px;
    }}
    @media (max-width: 440px) {{ .outcomes-grid {{ grid-template-columns: minmax(0, 1fr); }} }}
    .outcome-btn {{
      display: flex;
      align-items: center;
      gap: 9px;
      padding: 11px 12px;
      border-radius: 12px;
      background: #0b111e;
      border: 1px solid #263348;
      color: #e2e8f0;
      text-align: left;
      cursor: pointer;
      transition: border-color 0.15s, background 0.15s, transform 0.1s;
    }}
    .outcome-btn:hover {{ border-color: #475569; background: #131d31; }}
    .outcome-btn.selected {{ border-width: 2px; transform: scale(1.01); }}
    .outcome-btn[data-status="AGREED_SMS"].selected      {{ background: rgba(16,185,129,0.22); border-color: #10b981; color: #fff; }}
    .outcome-btn[data-status="REQUESTED_EMAIL"].selected {{ background: rgba(56,189,248,0.22); border-color: #38bdf8; color: #fff; }}
    .outcome-btn[data-status="CALLBACK"].selected        {{ background: rgba(245,158,11,0.22); border-color: #f59e0b; color: #fff; }}
    .outcome-btn[data-status="GATEKEEPER"].selected      {{ background: rgba(168,85,247,0.22); border-color: #a855f7; color: #fff; }}
    .outcome-btn[data-status="VOICEMAIL"].selected       {{ background: rgba(251,146,60,0.22); border-color: #fb923c; color: #fff; }}
    .outcome-btn[data-status="NO_ANSWER"].selected       {{ background: rgba(100,116,139,0.28); border-color: #94a3b8; color: #fff; }}
    .outcome-btn[data-status="DECLINED"].selected        {{ background: rgba(239,68,68,0.22); border-color: #ef4444; color: #fff; }}
    .outcome-btn.span-full {{ grid-column: 1 / -1; }}
    .ob-emoji {{ font-size: 18px; flex-shrink: 0; }}
    .ob-label {{ font-size: 12.5px; font-weight: 800; line-height: 1.25; }}
    .ob-sub {{ font-size: 11px; color: #94a3b8; }}

    .note-input {{
      width: 100%;
      margin-top: 10px;
      background: #0b111e;
      border: 1px solid #334155;
      color: #ffffff;
      border-radius: 11px;
      padding: 11px 12px;
      font-size: 13px;
    }}
    .note-input:focus {{ outline: none; border-color: #f59e0b; }}

    .btn-save {{
      width: 100%;
      margin-top: 10px;
      padding: 13px 16px;
      border-radius: 12px;
      border: 0;
      font-size: 14px;
      font-weight: 900;
      cursor: pointer;
      background: #f59e0b;
      color: #090d16;
      transition: filter 0.15s;
    }}
    .btn-save:hover:not(:disabled) {{ filter: brightness(1.08); }}
    .btn-save:disabled {{ background: #1e293b; color: #64748b; cursor: not-allowed; }}

    .nav-row {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-top: 10px;
      font-size: 12.5px;
      color: #94a3b8;
    }}
    .nav-btn {{
      background: #172033;
      border: 1px solid #2b3a54;
      color: #e2e8f0;
      border-radius: 9px;
      padding: 7px 12px;
      font-size: 12px;
      font-weight: 700;
      cursor: pointer;
    }}
    .nav-btn:disabled {{ opacity: 0.35; cursor: not-allowed; }}

    .tg-status-msg {{
      margin-top: 8px;
      font-size: 12px;
      font-weight: 700;
      min-height: 18px;
      color: #6ee7b7;
    }}

    /* Objections accordion */
    .obj-btn {{
      width: 100%;
      text-align: left;
      padding: 10px 12px;
      border-radius: 10px;
      border: 1px solid #263348;
      background: #0b111e;
      color: #f8fafc;
      font-size: 12.5px;
      font-weight: 800;
      cursor: pointer;
      margin-bottom: 6px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
    }}
    .obj-btn.open {{ border-color: #f59e0b; color: #fcd34d; }}
    .obj-body {{
      background: #0d1526;
      border: 1px solid #263348;
      border-radius: 10px;
      padding: 11px 12px;
      margin: -2px 0 10px;
      font-size: 12.5px;
    }}

    /* Native <dialog> History Modal */
    dialog.hist-dialog {{
      padding: 0;
      border: 1px solid #334155;
      border-radius: 16px;
      background: #111827;
      color: #f8fafc;
      width: min(94vw, 600px);
      max-height: 86vh;
      overflow: auto;
    }}
    dialog.hist-dialog:modal {{ overscroll-behavior: contain; }}
    dialog.hist-dialog::backdrop {{
      background: rgba(2, 6, 23, 0.8);
      backdrop-filter: blur(4px);
      overflow: hidden;
      overscroll-behavior: contain;
    }}
    .hist-head {{
      display: flex; align-items: center; justify-content: space-between;
      padding: 14px 16px; border-bottom: 1px solid #1e293b;
    }}
    .hist-list {{ padding: 14px 16px; display: flex; flex-direction: column; gap: 8px; }}
    .hist-item {{
      background: #0b111e; border: 1px solid #1f2937; border-radius: 10px;
      padding: 10px 12px; display: flex; justify-content: space-between; gap: 10px; font-size: 12px;
      cursor: pointer;
    }}
    .hist-item:hover {{ border-color: #475569; }}

    /* Hidden span used as commandfor clipboard source */
    .sr-copy-src {{
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip-path: inset(50%);
      white-space: nowrap;
    }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="wrap topbar-row">
      <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
        <div class="mgr-pill">
          <span class="dot-live"></span>
          <span id="mgrDisplayName">👩‍💼 {esc(mgr['nameRu'])}</span>
          <span style="color:#fcd34d;font-size:11.5px;">({len(leads)})</span>
        </div>

        <div class="outbound-pill">
          <span id="lblOutbound">Исходящий Zadarma:</span>
          <span id="outboundPhoneValue" class="outbound-num">{OUTGOING_PHONE_PRETTY}</span>
          <button type="button" class="mini-copy-btn" command="--copy" commandfor="outboundPhoneRaw" aria-label="Copy outgoing phone number">Copy</button>
          <span class="copy-status-bubble" role="status" style="min-height:auto;"></span>
          <span id="outboundPhoneRaw" class="sr-copy-src">{OUTGOING_PHONE_RAW}</span>
        </div>
      </div>

      <div class="topbar-right">
        <button id="openHistoryBtn" type="button" class="btn-ghost">📜 <span id="lblHistoryBtn">Журнал</span> (<span id="histCount">0</span>)</button>
        <div class="lang-toggle" role="group" aria-label="Language switch">
          <button type="button" class="lang-btn active" data-lang="RU">RU</button>
          <button type="button" class="lang-btn" data-lang="EN">EN</button>
        </div>
      </div>
    </div>
  </header>

  <main class="wrap">
    <!-- PROGRESS & LIVE COUNTERS -->
    <div class="progress-strip">
      <div class="prog-left">
        <strong id="progressText">Лид 1 из {len(leads)}</strong>
        <div class="prog-track"><div id="progressBar" class="prog-fill" style="width:2%"></div></div>
        <select id="leadQuickSelect" class="lead-select" aria-label="Jump to lead"></select>
      </div>
      <div class="stats-pills">
        <span class="sp sp-green">🟢 SMS: <b id="stSms">0</b></span>
        <span class="sp sp-blue">📧 Email: <b id="stEmail">0</b></span>
        <span class="sp sp-amber">📞 Callback: <b id="stCb">0</b></span>
        <span class="sp">📋 Sec: <b id="stGk">0</b></span>
        <span class="sp">🎙️ VM: <b id="stVm">0</b></span>
        <span class="sp">📵 NoAns: <b id="stNa">0</b></span>
        <span class="sp">❌ Dec: <b id="stDec">0</b></span>
      </div>
    </div>

    <!-- STRICT TABOO REMINDER (EXPLICITLY REQUESTED BY USER) -->
    <div class="taboo-banner" role="note">
      <div class="taboo-main" id="tabooMainText">
        🚫 ЗАПРЕЩЕНО говорить: <code>Who I’m talking with?</code> / <code>Who am I talking to?</code> / <code>quick call</code> / <code>Awesome!</code>
      </div>
      <div class="taboo-alt" id="tabooAltText">
        ✅ Вместо этого: «Hi! Is [Owner / the owner] around, or is he out on a job site right now?» · На «Is this a solicitation?» НИКОГДА не отвечать «Yes»!
      </div>
    </div>

    <div class="grid-main">
      <!-- LEFT COLUMN: CLIENT CONTACTS + SCRIPTS -->
      <div class="col">
        <section class="panel">
          <div class="card-badges">
            <span id="bTz" class="badge badge-tz">ET</span>
            <span id="bState" class="badge">FL</span>
            <span id="bRating" class="badge badge-rating">★ 5.0 (20)</span>
            <span id="bOwner" class="badge badge-owner" style="display:none;">👤 Owner</span>
            <span id="bWeb" class="badge badge-web">Broken site</span>
          </div>

          <h1 id="cName" class="company-name">Company Name</h1>
          <div class="company-meta">
            <div>📍 <span id="cAddr">Address</span></div>
            <div>🛠 <span id="cServices">Services</span></div>
          </div>

          <div id="tzBox" class="tz-box">
            <div class="tz-head">
              <div><strong id="tzStatus">🟢 Хорошее окно для звонка</strong></div>
              <div>
                <span id="lblLocalTime">Сейчас у компании:</span>
                <strong id="cLocalTime" style="color:#fcd34d;">--:--</strong>
                <span style="color:#64748b;"> · </span>
                <span id="lblMgrNow">У вас:</span>
                <strong id="mgrLocalTime" style="color:#7dd3fc;">--:--</strong>
              </div>
            </div>
            <div class="tz-windows-grid">
              <div class="tz-win-card primary">
                <div id="lblMgrWin" class="tz-win-label">Рекомендованное окно</div>
                <div id="mgrWinMorning" class="tz-win-main">--:-- – --:--</div>
                <div id="mgrWinEvening" class="tz-win-alt">или --:-- – --:--</div>
              </div>
              <div class="tz-win-card">
                <div id="lblUsWin" class="tz-win-label">🇺🇸 По времени США (ET)</div>
                <div id="usWinMorning" class="tz-win-main">9:00 AM – 11:30 AM</div>
                <div id="usWinEvening" class="tz-win-alt">&amp; 4:30 PM – 6:30 PM</div>
              </div>
            </div>
          </div>

          <!-- PRIMARY ACTION: 1-CLICK COPY NUMBER FOR ZADARMA -->
          <div class="copy-wrap">
            <span id="clientPhoneRaw" class="sr-copy-src">+10000000000</span>
            <button id="btnCopyZadarma" type="button" class="btn-zadarma-copy" command="--copy" commandfor="clientPhoneRaw">
              <span id="lblCopyZadarma">📋 Скопировать номер для Zadarma</span>
              <span id="cPhonePretty" class="btn-zadarma-num">+1 (000) 000-0000</span>
            </button>
            <span class="copy-status-bubble" role="status"></span>
          </div>

          <div class="quick-links-row">
            <a id="linkZonusEn" href="#" target="_blank" rel="noopener noreferrer" class="qlink qlink-accent">🌐 <span id="lblOpenEn">Витрина EN (zonus.co)</span> ↗</a>
            <a id="linkZonusRu" href="#" target="_blank" rel="noopener noreferrer" class="qlink">🇷🇺 <span id="lblOpenRu">Версия RU</span> ↗</a>
            <a id="linkMaps" href="#" target="_blank" rel="noopener noreferrer" class="qlink">📍 Google Maps ↗</a>
            <span id="zonusLinkSrc" class="sr-copy-src"></span>
            <button type="button" class="qlink" command="--copy" commandfor="zonusLinkSrc">🔗 <span id="lblCopyLink">Копировать ссылку</span></button>
            <span class="copy-status-bubble" role="status" style="align-self:center;"></span>
          </div>

          <div id="leadIntel" class="lead-intel">
            <div class="quote-chip" id="cTopQuote"></div>
          </div>
        </section>

        <!-- SCRIPTS PANEL -->
        <section class="panel">
          <div class="tabs" role="tablist">
            <button type="button" class="tab-btn active" data-tab="CALL1" id="tabCall1">⚡ Call #1</button>
            <button type="button" class="tab-btn" data-tab="SMS" id="tabSms">💬 SMS / Email</button>
            <button type="button" class="tab-btn" data-tab="CALL2" id="tabCall2">🎯 Call #2 ($2.5k)</button>
            <button type="button" class="tab-btn" data-tab="OBJ" id="tabObj">🛡️ Objections (7)</button>
          </div>
          <div id="tabBody"></div>
        </section>
      </div>

      <!-- RIGHT COLUMN: 7 OUTCOME BUTTONS -> TELEGRAM + NAVIGATION -->
      <div class="col">
        <section class="panel" style="position:sticky;top:76px;">
          <div class="outcome-title" id="lblOutcomeHead">Зафиксировать итог звонка (уходит в Telegram)</div>

          <div class="outcomes-grid" id="outcomesGrid">
            <button type="button" class="outcome-btn" data-status="AGREED_SMS">
              <span class="ob-emoji">🟢</span>
              <div>
                <div class="ob-label" data-ru="Согласились на SMS" data-en="Agreed to SMS">Согласились на SMS</div>
                <div class="ob-sub" data-ru="Дали сотовый, ждём 9:30" data-en="Cell confirmed, 9:30 callback">Дали сотовый, ждём 9:30</div>
              </div>
            </button>

            <button type="button" class="outcome-btn" data-status="REQUESTED_EMAIL">
              <span class="ob-emoji">📧</span>
              <div>
                <div class="ob-label" data-ru="Попросили на Email" data-en="Requested Email">Попросили на Email</div>
                <div class="ob-sub" data-ru="Записать почту в заметку" data-en="Write email in note below">Записать почту в заметку</div>
              </div>
            </button>

            <button type="button" class="outcome-btn" data-status="CALLBACK">
              <span class="ob-emoji">📞</span>
              <div>
                <div class="ob-label" data-ru="Попросили перезвонить" data-en="Callback Requested">Попросили перезвонить</div>
                <div class="ob-sub" data-ru="На объекте / за рулём" data-en="On job site / driving">На объекте / за рулём</div>
              </div>
            </button>

            <button type="button" class="outcome-btn" data-status="GATEKEEPER">
              <span class="ob-emoji">📋</span>
              <div>
                <div class="ob-label" data-ru="Секретарь (не дал контакт)" data-en="Gatekeeper (No Contact)">Секретарь (не дал контакт)</div>
                <div class="ob-sub" data-ru="Ответил офис / не соединил" data-en="Front desk blocked direct cell">Ответил офис / не соединил</div>
              </div>
            </button>

            <button type="button" class="outcome-btn" data-status="VOICEMAIL">
              <span class="ob-emoji">🎙️</span>
              <div>
                <div class="ob-label" data-ru="Автоответчик" data-en="Voicemail">Автоответчик</div>
                <div class="ob-sub" data-ru="Оставили 15-сек сообщение" data-en="Left 15-sec voicemail">Оставили 15-сек сообщение</div>
              </div>
            </button>

            <button type="button" class="outcome-btn" data-status="NO_ANSWER">
              <span class="ob-emoji">📵</span>
              <div>
                <div class="ob-label" data-ru="Не дозвонился" data-en="No Answer">Не дозвонился</div>
                <div class="ob-sub" data-ru="Гудки / занято / сброс" data-en="No pickup / busy line">Гудки / занято / сброс</div>
              </div>
            </button>

            <button type="button" class="outcome-btn span-full" data-status="DECLINED">
              <span class="ob-emoji">❌</span>
              <div>
                <div class="ob-label" data-ru="Отказ" data-en="Declined">Отказ</div>
                <div class="ob-sub" data-ru="Не интересно / неактуально / неверный номер" data-en="Not interested / closed / wrong number">Не интересно / неактуально / неверный номер</div>
              </div>
            </button>
          </div>

          <input id="noteInput" class="note-input" type="text" placeholder="Заметка: прямой сотовый, email, имя владельца, время перезвона...">

          <button id="btnSaveOutcome" type="button" class="btn-save" disabled>
            💾 Сохранить итог в Telegram и далее →
          </button>

          <div id="tgStatusMsg" class="tg-status-msg" role="status"></div>

          <div class="nav-row">
            <button id="btnPrev" type="button" class="nav-btn">← Назад</button>
            <span id="navCounter">1 / {len(leads)}</span>
            <button id="btnNext" type="button" class="nav-btn">Пропустить →</button>
          </div>
        </section>
      </div>
    </div>
  </main>

  <!-- Native <dialog closedby="any"> History Modal -->
  <dialog id="historyDialog" class="hist-dialog" closedby="any" aria-labelledby="histDialogTitle">
    <div class="hist-head">
      <h1 id="histDialogTitle" style="font-size:15px;font-weight:800;">📜 Журнал звонков</h1>
      <form method="dialog">
        <button type="submit" class="btn-ghost">✕</button>
      </form>
    </div>
    <div id="histList" class="hist-list"></div>
  </dialog>

  <script>
    const MANAGER = {mgr_json};
    const LEADS = {leads_json};
    const OUTGOING_PRETTY = "{OUTGOING_PHONE_PRETTY}";
    const OUTGOING_RAW = "{OUTGOING_PHONE_RAW}";
    const STORAGE_KEY = "zonus_asphalt_dialer_" + MANAGER.id + "_v1";

    let lang = "RU";
    let currentIdx = 0;
    let activeTab = "CALL1";
    let openObjIdx = 0;
    let selectedStatus = null;
    let loggedCalls = {{}};

    // Modern Web Guidance: Unified Copy Button (Invoker Commands + Fallback + Async Clipboard + legacyCopy)
    const copyTimers = new WeakMap();
    let lastAnnouncement = "";

    function legacyCopy(text) {{
      const previousFocus = document.activeElement;
      const field = Object.assign(document.createElement("textarea"), {{ value: text }});
      field.setAttribute("readonly", "");
      field.style.cssText = "position:fixed;inset-block-start:0;opacity:0";
      document.body.append(field);
      field.select();
      try {{
        return document.execCommand("copy");
      }} finally {{
        field.remove();
        previousFocus && previousFocus.focus && previousFocus.focus({{ preventScroll: true }});
      }}
    }}

    function reportCopy(button, ok) {{
      const tip = button.nextElementSibling && button.nextElementSibling.getAttribute("role") === "status"
        ? button.nextElementSibling
        : null;
      clearTimeout(copyTimers.get(button));
      button.removeAttribute("data-copied");
      button.removeAttribute("data-failed");
      let msg = ok
        ? (lang === "EN" ? "✓ Copied!" : "✓ Скопировано!")
        : (lang === "EN" ? "Copy failed" : "Ошибка копирования");
      if (msg === lastAnnouncement) msg += "\\u00A0";
      lastAnnouncement = msg;
      button.setAttribute(ok ? "data-copied" : "data-failed", "");
      if (tip) {{
        tip.textContent = "";
        tip.classList.add("visible");
        requestAnimationFrame(() => (tip.textContent = msg));
      }}
      copyTimers.set(button, setTimeout(() => {{
        button.removeAttribute("data-copied");
        button.removeAttribute("data-failed");
        if (tip) {{
          tip.classList.remove("visible");
          tip.textContent = "";
        }}
      }}, 2200));
    }}

    async function doCopy(button, target) {{
      const text = target.matches("input, textarea") ? target.value : (target.textContent || "").trim();
      if (!text) return;
      try {{
        await navigator.clipboard.writeText(text);
        reportCopy(button, true);
      }} catch {{
        if (legacyCopy(text)) reportCopy(button, true);
        else reportCopy(button, false);
      }}
    }}

    document.addEventListener("command", (event) => {{
      if (event.command && event.command.startsWith("--copy")) {{
        doCopy(event.source, event.target);
      }}
    }}, true);

    if (!("CommandEvent" in window)) {{
      document.addEventListener("click", (event) => {{
        if (event.defaultPrevented) return;
        const btn = event.target.closest('button[command^="--copy"]');
        if (!btn) return;
        const target = document.getElementById(btn.getAttribute("commandfor"));
        if (target) doCopy(btn, target);
      }});
    }}

    function loadLocalLogs() {{
      try {{
        const raw = localStorage.getItem(STORAGE_KEY);
        if (raw) loggedCalls = JSON.parse(raw);
      }} catch {{}}
    }}

    function saveLocalLogs() {{
      try {{ localStorage.setItem(STORAGE_KEY, JSON.stringify(loggedCalls)); }} catch {{}}
    }}

    async function syncServerLogs() {{
      try {{
        const res = await fetch("/api/calls?manager=" + encodeURIComponent(MANAGER.id));
        if (!res.ok) return;
        const data = await res.json();
        if (data && data.calls) {{
          loggedCalls = Object.assign({{}}, data.calls, loggedCalls);
          saveLocalLogs();
        }}
      }} catch {{}}
      const firstUncalled = LEADS.findIndex((l) => !loggedCalls[l.phoneE164]);
      if (firstUncalled !== -1) currentIdx = firstUncalled;
      renderAll();
    }}

    function getTzOffsetMinutes(date, timeZone) {{
      const parts = new Intl.DateTimeFormat("en-US", {{
        timeZone,
        year: "numeric",
        month: "2-digit",
        day: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
        hourCycle: "h23",
      }}).formatToParts(date);
      const map = {{}};
      for (const p of parts) map[p.type] = Number(p.value);
      const asUtc = Date.UTC(map.year, map.month - 1, map.day, map.hour, map.minute, map.second);
      return Math.round((asUtc - date.getTime()) / 60000);
    }}

    function fmt24(totalMinutes) {{
      const m = ((totalMinutes % 1440) + 1440) % 1440;
      const hh = String(Math.floor(m / 60)).padStart(2, "0");
      const mm = String(m % 60).padStart(2, "0");
      return `${{hh}}:${{mm}}`;
    }}

    function getCallingWindow(leadIana) {{
      try {{
        const now = new Date();
        const timeStr = new Intl.DateTimeFormat("en-US", {{
          timeZone: leadIana, hour: "numeric", minute: "2-digit", hour12: true
        }}).format(now);
        const mgrTimeStr = new Intl.DateTimeFormat("en-GB", {{
          timeZone: MANAGER.tzIana, hour: "2-digit", minute: "2-digit", hour12: false
        }}).format(now);
        const hr = Number(new Intl.DateTimeFormat("en-US", {{
          timeZone: leadIana, hour: "numeric", hourCycle: "h23"
        }}).format(now));
        const min = Number(new Intl.DateTimeFormat("en-US", {{
          timeZone: leadIana, minute: "numeric"
        }}).format(now));
        const dec = hr + min / 60;
        let state = "red";
        if ((dec >= 8.5 && dec <= 12) || (dec >= 16 && dec <= 19)) state = "green";
        else if (dec > 12 && dec < 16) state = "yellow";

        // Exact DST-aware difference between candidate's timezone and lead's US timezone
        const diffMin = getTzOffsetMinutes(now, MANAGER.tzIana) - getTzOffsetMinutes(now, leadIana);
        // US prime windows: 9:00–11:30 AM (540..690) and 4:30–6:30 PM (990..1110)
        const mgrMorning = `${{fmt24(540 + diffMin)}} – ${{fmt24(690 + diffMin)}}`;
        const mgrEvening = `${{fmt24(990 + diffMin)}} – ${{fmt24(1110 + diffMin)}}`;
        const crossesMidnight = (990 + diffMin) >= 1440 || (1110 + diffMin) >= 1440;

        return {{ timeStr, mgrTimeStr, state, mgrMorning, mgrEvening, crossesMidnight }};
      }} catch {{
        return {{ timeStr: "--:--", mgrTimeStr: "--:--", state: "yellow", mgrMorning: "--:--", mgrEvening: "--:--", crossesMidnight: false }};
      }}
    }}

    function buildScripts(lead) {{
      const caller = MANAGER.nameEn;
      const ownerOrComp = lead.owner || lead.company;
      const ownerOrTheOwner = lead.owner || "the owner";
      const biz = lead.company;
      const city = lead.city || lead.state;
      const url = lead.zonusUrl;

      return {{
        call1HookEn:
`“Hey ${{ownerOrComp}}, this is ${{caller}} with Zonus. I was looking at your ${{lead.rating}}-star Google reviews for ${{biz}} — we put together a fast mobile showcase for your asphalt and sealcoating business so local homeowners and property managers can tap and call your crew in one second.

The preview is 100% free to check out with zero strings attached — I just wanted to text it over to your cell so you can double check if we got all your services and phone number right, and see if you have any photos of your sealcoat rigs, pavers, or finished driveways you want added in. Is this cell good to text?”`,

        call1HookRu:
`«Здравствуйте, ${{ownerOrComp}}, это ${{caller}} из Zonus. Смотрю ваши отзывы ${{lead.rating}}★ в Google по ${{biz}} — мы собрали быстрое мобильное превью для вашей асфальтовой компании, чтобы клиенты могли вызвать вашу бригаду в один клик.
Посмотреть превью — 100% бесплатно и без обязательств. Скину ссылку на сотовый, чтобы вы проверили, правильно ли указаны телефон и услуги, и если есть фото вашей техники или готовых заездов — мы их тоже добавим. Сюда можно отправить СМС?»`,

        gatekeeperEn:
`“Hi! Is ${{ownerOrTheOwner}} around, or is he out on a paving job right now?

[IF OUT / WHAT IS THIS REGARDING]: Got it! We build fast mobile showcases specifically for local asphalt paving and sealcoating contractors. We put together a clean mobile preview for ${{biz}} featuring your ${{lead.rating}}-star Google reviews. The preview is completely free to check out — what's the best cell number I can text the link to so he can tap it when he comes off the job site tonight?”`,

        gatekeeperRu:
`«Здравствуйте! ${{lead.owner || 'Руководитель'}} на месте или сейчас на объекте?
[ЕСЛИ НА ОБЪЕКТЕ / ПО КАКОМУ ВОПРОСУ]: Поняла! Мы делаем мобильные витрины для компаний по асфальтированию и силкоатингу. Собрали превью для ${{biz}} с вашими отзывами ${{lead.rating}}★. Просмотр полностью бесплатный — на какой сотовый номер лучше отправить ссылку, чтобы он глянул вечером после смены?»`,

        landlineEn:
`“Understood on the office landline! The preview is mobile-interactive so ${{ownerOrTheOwner}} can tap and scroll right from his truck or on the road. What's his direct cell number so I can text it over for him to view tonight?”`,

        landlineRu:
`«Поняла, что это городской офисный номер! Превью сделано специально для смартфона, чтобы ${{lead.owner || 'владелец'}} мог открыть его прямо из машины. Подскажите его прямой сотовый номер?»`,

        notIntEn:
`“Totally understand! We're definitely not asking to buy or implement anything right now. I'm just making sure you're not missing high-dollar driveway paving and commercial parking lot calls in ${{city}}. It has zero obligation and takes literally 15 seconds to scroll on your phone. What do you think?”`,

        notIntRu:
`«Прекрасно понимаю! Мы точно не просим ничего покупать прямо сейчас. Просто хочу убедиться, что вы не упускаете крупные заказы на заезды и парковки в ${{city}}. Без обязательств, просмотр занимает 15 секунд на телефоне. Что скажете?»`,

        exitVmEn:
`[LOCKING 9:30 AM]: “Got it, sending it over right now! Take a quick scroll tonight whenever you're off the road, and I'll give you a short buzz tomorrow morning around 9:30 to see what you think. Sound good? ... Appreciate it, ${{lead.owner || 'sir'}}. Talk to you tomorrow morning!” [HANG UP]

[VOICEMAIL (15 sec)]: “Hey ${{ownerOrComp}}, this is ${{caller}} with Zonus. We put together a free mobile showcase for ${{biz}} featuring your ${{lead.rating}}-star Google reviews. Texting you the preview link right now from ${{OUTGOING_PRETTY}}. Take a quick 15-second scroll tonight, zero obligation. Have a great day!”`,

        sms1: `Hey ${{lead.owner || 'there'}}, ${{caller}} here with Zonus! Here's the free mobile preview we put together for ${{biz}}:`,
        sms2: url,
        sms3: `Take a quick 15-second scroll tonight to make sure we got your services and phone right. If you have any photos of your sealcoat rigs, pavers, or finished driveways, just text them right back to this number (${{OUTGOING_PRETTY}}) and we'll plug them in! I'll give you a short buzz tomorrow around 9:30 AM.`,

        emailSubject: `Mobile preview for ${{biz}} (${{lead.rating}}★ Google Reviews)`,
        emailBody:
`Hi ${{lead.owner || biz + ' Team'}},

It was great speaking with you today! Here is the free mobile showcase preview we put together for ${{biz}} based on your ${{lead.rating}}-star Google reviews in ${{city}}:

${{url}}

Zero obligation — take a quick look on your phone to check if we got all your asphalt / sealcoating services and contact info right. If you'd like to add photos of your rigs, pavers, or finished driveways/parking lots, just reply here or text them to ${{OUTGOING_PRETTY}}.

Best regards,
${{caller}} | Zonus
${{OUTGOING_PRETTY}}`,

        call2En:
`1) [9:30 AM VERIFICATION]:
“Morning ${{ownerOrComp}}, ${{caller}} checking back as promised. Did you get a chance to open that text link last night? Did we get all your asphalt & sealcoating services and phone number right, or is there anything we should tweak?”

2) [EQUIPMENT & CREW PHOTOS HOOK]:
“By the way, you can just text over photos of your sealcoat trucks, crack-fillers, pavers, rollers, or finished driveways directly to ${{OUTGOING_PRETTY}}. We’ll plug them right onto your site so homeowners and commercial property managers see your real rigs and crew instead of generic stock pictures.”

3) [TURNKEY $2,500 OFFER]:
“We do the full turnkey setup for a flat $2,500 — we connect your official dot-com domain, set up Google indexing, fast mobile hosting, and zero monthly fees. In asphalt paving and commercial sealcoating, literally one single driveway paving or parking lot job brings in $3,500 to $15,000+, so the site pays for itself on the very first big call. If you text me your truck photos today, we can have your official site live within 24 hours. Want us to lock this in for you?”

4) [50/50 SPLIT DOWNSELL]:
“Understood. If $2,500 all at once is tight, we can split it: $1,250 today to launch under your official domain within 24 hours with your real equipment photos, and the second $1,250 in 30 days after you start taking calls through it. Fair enough?”`,

        call2Ru:
`1) Проверка: спросить, открыл ли ссылку вчера вечером, всё ли точно по услугам и телефону.
2) Крючок фото: предложить скинуть фото их техники (установки силкоатинга, укладчики, катки, готовые объекты) прямо на ${{OUTGOING_PRETTY}}.
3) Оффер $2,500 под ключ: свой .com домен, индексация в Google, быстрый хостинг, $0 ежемесячно. Один заказ на асфальтирование заезда или парковки ($3,500–$15,000+) окупает сайт с запасом.
4) Даунселл 50/50: $1,250 сейчас (запуск за 24 часа) + $1,250 через 30 дней.`,

        objections: [
          {{
            q: "1. «Is this a solicitation? / Are you selling something?»",
            en: `“No, zero sales pitch and zero cost. We already built a custom mobile showcase for ${{biz}} featuring your ${{lead.rating}}-star Google reviews. The preview is 100% free to check out — what's the best cell to text the link for ${{ownerOrTheOwner}} so he can see it after work tonight?”`,
            ru: "Категорически запрещено отвечать «Yes»! Чётко говорим: никакого спама, просмотр превью на 100% бесплатный."
          }},
          {{
            q: "2. «This is a landline / We don't receive text messages»",
            en: `“Understood on the office landline! The preview is mobile-interactive so ${{ownerOrTheOwner}} can tap and scroll right from his truck. What's his direct cell number so I can text it over for him to view tonight?”`,
            ru: "Не сдаёмся на общий info@ — объясняем, что витрина мобильная, и берём прямой сотовый владельца."
          }},
          {{
            q: "3. «What website? How do you spell it? What number is this?»",
            en: `“Our platform is Zonus: Z - Zebra, O - Ocean, N - November, U - Uniform, S - Sierra — website is zonus.co (dot-co, not dot-com). And you can text or call me back anytime directly at ${{OUTGOING_PRETTY}}.”`,
            ru: "Диктовать по буквам: Zebra-Ocean-November-Uniform-Sierra. Домен именно .co. Наш номер: " + OUTGOING_PRETTY
          }},
          {{
            q: "4. «Where did you get my number / data? Are you local?»",
            en: `“Right from your public Google Maps listing! We saw your ${{lead.rating}}-star rating in ${{city}} and noticed how much local homeowners praise your paving crew. We specialize in building fast mobile showcases specifically for top-rated local asphalt contractors.”`,
            ru: "Не оправдываемся — источник их открытая карточка Google Maps и высокие оценки в их городе."
          }},
          {{
            q: "5. «What’s the catch? How much is this going to cost?»",
            en: `“Zero catch, the preview is 100% free with zero obligation. If you love it and want us to point your official domain, set up hosting, and launch it live with your real rigs, it’s a flat one-time $2,500 with zero monthly fees. If not, you pay nothing. Fair enough?”`,
            ru: "Честно и твёрдо: превью бесплатно. Запуск под ключ на своём домене — разово $2,500 без абонплаты."
          }},
          {{
            q: "6. «We have plenty of work / Word of mouth only / Have a site»",
            en: `“Word of mouth is the absolute best reputation, 100%! But when new homeowners or commercial property managers in ${{city}} search Google on their phones for driveway paving or parking lot sealcoating, a dead link sends them to the next contractor. This isn't for tiny patch jobs — it positions you for the big $4,000 to $15,000 driveways and commercial lots.”`,
            ru: "Хвалим сарафан и переводим фокус на крупные чеки ($4k–$15k) от новых клиентов и коммерческих парковок из Google."
          }},
          {{
            q: "7. «Need to talk to my partner / Just send an email»",
            en: `“Happy to send an email! What's your best email address? I'll send the details over right now. And feel free to text over photos of your sealcoat rigs, pavers, or crew right to ${{OUTGOING_PRETTY}} — we'll plug them into your live preview today so your partner can see your actual equipment before you decide!”`,
            ru: "Берём email (фиксируем статус REQUESTED_EMAIL + заметку) и вовлекаем через отправку реальных фото техники."
          }},
        ]
      }};
    }}

    function updateStatsUI() {{
      const c = {{ AGREED_SMS: 0, REQUESTED_EMAIL: 0, CALLBACK: 0, GATEKEEPER: 0, VOICEMAIL: 0, NO_ANSWER: 0, DECLINED: 0 }};
      let total = 0;
      for (const l of LEADS) {{
        const rec = loggedCalls[l.phoneE164];
        if (rec && c[rec.status] !== undefined) {{
          c[rec.status]++;
          total++;
        }}
      }}
      document.getElementById("stSms").textContent = c.AGREED_SMS;
      document.getElementById("stEmail").textContent = c.REQUESTED_EMAIL;
      document.getElementById("stCb").textContent = c.CALLBACK;
      document.getElementById("stGk").textContent = c.GATEKEEPER;
      document.getElementById("stVm").textContent = c.VOICEMAIL;
      document.getElementById("stNa").textContent = c.NO_ANSWER;
      document.getElementById("stDec").textContent = c.DECLINED;
      document.getElementById("histCount").textContent = total;
      const pct = Math.max(2, Math.round((total / LEADS.length) * 100));
      document.getElementById("progressBar").style.width = pct + "%";
    }}

    function renderQuickSelect() {{
      const sel = document.getElementById("leadQuickSelect");
      const icons = {{
        AGREED_SMS: "🟢", REQUESTED_EMAIL: "📧", CALLBACK: "📞",
        GATEKEEPER: "📋", VOICEMAIL: "🎙️", NO_ANSWER: "📵", DECLINED: "❌"
      }};
      sel.innerHTML = LEADS.map((l, idx) => {{
        const rec = loggedCalls[l.phoneE164];
        const mark = rec ? (icons[rec.status] || "•") + " " : "";
        return `<option value="${{idx}}" ${{idx === currentIdx ? "selected" : ""}}>${{mark}}#${{idx + 1}} ${{l.company}} (${{l.state}} · ${{l.timezone}})</option>`;
      }}).join("");
    }}

    function renderTabBody(lead) {{
      const sc = buildScripts(lead);
      const body = document.getElementById("tabBody");
      const copyLbl = lang === "EN" ? "Copy" : "Копировать";

      if (activeTab === "CALL1") {{
        body.innerHTML = `
          <div class="secrets-grid">
            <div class="secret-item">1. ${{lang === "EN" ? "Verify their own phone & services" : "Контроль своих данных (проверить телефон и услуги)"}}</div>
            <div class="secret-item">2. ${{lang === "EN" ? "Ask for real rig & driveway photos" : "Фото их техники и готовых заездов"}}</div>
            <div class="secret-item">3. ${{lang === "EN" ? "100% free preview, zero pressure" : "Превью бесплатно — снятие давления продажи"}}</div>
            <div class="secret-item">4. ${{lang === "EN" ? "Hard anchor: 9:30 AM tomorrow callback" : "Жёсткий якорь: короткий созвон завтра в 9:30"}}</div>
          </div>

          <div class="script-block">
            <div class="script-block-head">
              <span>👑 ${{lang === "EN" ? "1. Direct to Owner Hook (No 'quick call')" : "1. Прямой разговор с владельцем (без 'quick call')"}}</span>
              <button type="button" class="mini-copy-btn" command="--copy" commandfor="scHookEn">${{copyLbl}}</button>
              <span class="copy-status-bubble" role="status" style="min-height:auto;"></span>
            </div>
            <div id="scHookEn" class="script-en">${{sc.call1HookEn}}</div>
            ${{lang === "RU" ? `<div class="script-ru">${{sc.call1HookRu}}</div>` : ""}}
          </div>

          <div class="script-block">
            <div class="script-block-head">
              <span>🏢 ${{lang === "EN" ? "2. Front Desk / Gatekeeper" : "2. Проход секретаря / офиса"}}</span>
              <button type="button" class="mini-copy-btn" command="--copy" commandfor="scGkEn">${{copyLbl}}</button>
              <span class="copy-status-bubble" role="status" style="min-height:auto;"></span>
            </div>
            <div id="scGkEn" class="script-en">${{sc.gatekeeperEn}}</div>
            ${{lang === "RU" ? `<div class="script-ru">${{sc.gatekeeperRu}}</div>` : ""}}
          </div>

          <div class="script-block">
            <div class="script-block-head">
              <span>📱 ${{lang === "EN" ? "3. Landline-to-Mobile Bridge" : "3. Мост со стационарного на сотовый"}}</span>
            </div>
            <div class="script-en">${{sc.landlineEn}}</div>
            ${{lang === "RU" ? `<div class="script-ru">${{sc.landlineRu}}</div>` : ""}}
          </div>

          <div class="script-block">
            <div class="script-block-head">
              <span>🛡️ ${{lang === "EN" ? "4. 'Not Interested' Recovery" : "4. Перелом «Not Interested»"}}</span>
            </div>
            <div class="script-en">${{sc.notIntEn}}</div>
            ${{lang === "RU" ? `<div class="script-ru">${{sc.notIntRu}}</div>` : ""}}
          </div>

          <div class="script-block">
            <div class="script-block-head">
              <span>⏰ ${{lang === "EN" ? "5. Locking 9:30 AM & 15-Sec Voicemail" : "5. Фиксация 9:30 AM и автоответчик (15 сек)"}}</span>
            </div>
            <div class="script-en">${{sc.exitVmEn}}</div>
          </div>
        `;
      }} else if (activeTab === "SMS") {{
        body.innerHTML = `
          <div class="script-block">
            <div class="script-block-head">
              <span>SMS Step 1: Intro</span>
              <button type="button" class="mini-copy-btn" command="--copy" commandfor="smsStep1">${{copyLbl}}</button>
              <span class="copy-status-bubble" role="status" style="min-height:auto;"></span>
            </div>
            <div id="smsStep1" class="script-en">${{sc.sms1}}</div>
          </div>

          <div class="script-block" style="border-color:rgba(16,185,129,0.45);">
            <div class="script-block-head" style="color:#6ee7b7;">
              <span>SMS Step 2: ${{lang === "EN" ? "Bare Link (Triggers Rich Preview)" : "Чистая ссылка (генерирует превью-карточку)"}}</span>
              <button type="button" class="mini-copy-btn" command="--copy" commandfor="smsStep2">${{copyLbl}}</button>
              <span class="copy-status-bubble" role="status" style="min-height:auto;"></span>
            </div>
            <div id="smsStep2" class="script-en" style="color:#6ee7b7;font-weight:800;">${{sc.sms2}}</div>
          </div>

          <div class="script-block">
            <div class="script-block-head">
              <span>SMS Step 3: ${{lang === "EN" ? "Photos & 9:30 AM Callback Note" : "Фото техники и созвон в 9:30"}}</span>
              <button type="button" class="mini-copy-btn" command="--copy" commandfor="smsStep3">${{copyLbl}}</button>
              <span class="copy-status-bubble" role="status" style="min-height:auto;"></span>
            </div>
            <div id="smsStep3" class="script-en">${{sc.sms3}}</div>
          </div>

          <div class="script-block">
            <div class="script-block-head">
              <span>📧 ${{lang === "EN" ? "Email Template (If Requested Email)" : "Шаблон Email (если попросили на почту)"}}</span>
              <button type="button" class="mini-copy-btn" command="--copy" commandfor="emailBodySrc">${{copyLbl}}</button>
              <span class="copy-status-bubble" role="status" style="min-height:auto;"></span>
            </div>
            <div style="font-size:11.5px;color:#fcd34d;margin-bottom:6px;">Subject: ${{sc.emailSubject}}</div>
            <div id="emailBodySrc" class="script-en">${{sc.emailBody}}</div>
          </div>
        `;
      }} else if (activeTab === "CALL2") {{
        body.innerHTML = `
          <div class="script-block">
            <div class="script-block-head">
              <span>🎯 ${{lang === "EN" ? "Call #2: 45-Second Closing ($2,500 / $1,250 Split)" : "Звонок №2: Дожим на $2,500, сбор фото и сплит 50/50"}}</span>
              <button type="button" class="mini-copy-btn" command="--copy" commandfor="call2Src">${{copyLbl}}</button>
              <span class="copy-status-bubble" role="status" style="min-height:auto;"></span>
            </div>
            <div id="call2Src" class="script-en">${{sc.call2En}}</div>
            ${{lang === "RU" ? `<div class="script-ru">${{sc.call2Ru}}</div>` : ""}}
          </div>
        `;
      }} else {{
        body.innerHTML = sc.objections.map((o, i) => `
          <button type="button" class="obj-btn ${{openObjIdx === i ? 'open' : ''}}" data-obj="${{i}}">
            <span>${{o.q}}</span>
            <span>${{openObjIdx === i ? '−' : '+'}}</span>
          </button>
          ${{openObjIdx === i ? `
            <div class="obj-body">
              <div class="script-en">${{o.en}}</div>
              ${{lang === "RU" ? `<div class="script-ru">${{o.ru}}</div>` : ""}}
            </div>
          ` : ""}}
        `).join("");
        body.querySelectorAll(".obj-btn").forEach((b) => {{
          b.addEventListener("click", () => {{
            const i = Number(b.dataset.obj);
            openObjIdx = openObjIdx === i ? -1 : i;
            renderTabBody(lead);
          }});
        }});
      }}
    }}

    function renderLanguageChrome() {{
      const isEn = lang === "EN";
      document.documentElement.lang = isEn ? "en" : "ru";
      document.getElementById("mgrDisplayName").textContent = "👩‍💼 " + (isEn ? MANAGER.nameEn : MANAGER.nameRu);
      document.getElementById("lblOutbound").textContent = isEn ? "Our Zadarma Number:" : "Исходящий Zadarma:";
      document.getElementById("lblHistoryBtn").textContent = isEn ? "Log" : "Журнал";
      document.getElementById("lblLocalTime").textContent = isEn ? "Company US Time:" : "Сейчас в США:";
      document.getElementById("lblMgrNow").textContent = isEn ? "Your Time:" : "У вас:";
      document.getElementById("lblCopyZadarma").textContent = isEn ? "📋 Copy Number for Zadarma" : "📋 Скопировать номер для Zadarma";
      document.getElementById("lblOpenEn").textContent = isEn ? "Live Site EN (zonus.co)" : "Витрина EN (zonus.co)";
      document.getElementById("lblOpenRu").textContent = isEn ? "RU Version" : "Версия RU";
      document.getElementById("lblCopyLink").textContent = isEn ? "Copy Link" : "Копировать ссылку";
      document.getElementById("lblOutcomeHead").textContent = isEn
        ? "Record Call Outcome (Sends to Telegram Bot)"
        : "Зафиксировать итог звонка (уходит в Telegram)";
      document.getElementById("noteInput").placeholder = isEn
        ? "Note: direct cell, email, owner name, callback time..."
        : "Заметка: прямой сотовый, email, имя владельца, время перезвона...";
      document.getElementById("btnPrev").textContent = isEn ? "← Prev" : "← Назад";
      document.getElementById("btnNext").textContent = isEn ? "Skip →" : "Пропустить →";
      document.getElementById("histDialogTitle").textContent = isEn ? "📜 Call Log" : "📜 Журнал звонков";
      document.getElementById("tabooMainText").innerHTML = isEn
        ? '🚫 NEVER say: <code>Who I’m talking with?</code> / <code>Who am I talking to?</code> / <code>quick call</code> / <code>Awesome!</code>'
        : '🚫 ЗАПРЕЩЕНО говорить: <code>Who I’m talking with?</code> / <code>Who am I talking to?</code> / <code>quick call</code> / <code>Awesome!</code>';
      document.getElementById("tabooAltText").textContent = isEn
        ? '✅ Say instead: “Hi! Is [Owner / the owner] around, or is he out on a paving job right now?” · Never answer “Yes” to “Is this a solicitation?”'
        : '✅ Вместо этого: «Hi! Is [Owner / the owner] around, or is he out on a paving job right now?» · На «Is this a solicitation?» НИКОГДА не отвечать «Yes»!';

      document.querySelectorAll(".outcome-btn .ob-label, .outcome-btn .ob-sub").forEach((el) => {{
        el.textContent = isEn ? el.dataset.en : el.dataset.ru;
      }});
      document.querySelectorAll(".lang-btn").forEach((b) => {{
        b.classList.toggle("active", b.dataset.lang === lang);
      }});
      updateSaveBtnLabel();
    }}

    function updateSaveBtnLabel(saving = false) {{
      const btn = document.getElementById("btnSaveOutcome");
      if (saving) {{
        btn.textContent = lang === "EN" ? "⏳ Sending to Telegram..." : "⏳ Отправка в Telegram...";
      }} else {{
        btn.textContent = lang === "EN" ? "💾 Save Outcome to Telegram & Next →" : "💾 Сохранить итог в Telegram и далее →";
      }}
    }}

    function renderAll() {{
      const lead = LEADS[currentIdx];
      if (!lead) return;
      const isEn = lang === "EN";

      renderLanguageChrome();
      updateStatsUI();
      renderQuickSelect();

      document.getElementById("progressText").textContent = isEn
        ? `Lead #${{currentIdx + 1}} of ${{LEADS.length}}`
        : `Лид ${{currentIdx + 1}} из ${{LEADS.length}}`;
      document.getElementById("navCounter").textContent = `${{currentIdx + 1}} / ${{LEADS.length}}`;
      document.getElementById("btnPrev").disabled = currentIdx === 0;
      document.getElementById("btnNext").disabled = currentIdx === LEADS.length - 1;

      document.getElementById("bTz").textContent = `${{lead.timezone}} · ${{lead.tzOffset}}`;
      document.getElementById("bState").textContent = `${{lead.city}}, ${{lead.state}}`;
      document.getElementById("bRating").textContent = `★ ${{lead.rating.toFixed(1)}} (${{lead.reviewCount}})`;
      document.getElementById("bWeb").textContent = isEn ? lead.websiteIssueEn : lead.websiteIssueRu;

      const ownerEl = document.getElementById("bOwner");
      if (lead.owner) {{
        ownerEl.style.display = "inline-flex";
        ownerEl.textContent = "👤 " + lead.owner;
      }} else {{
        ownerEl.style.display = "none";
      }}

      document.getElementById("cName").textContent = lead.company;
      document.getElementById("cAddr").textContent = lead.address;
      document.getElementById("cServices").textContent = (isEn ? lead.servicesEn : lead.servicesRu).join(" • ");

      const cw = getCallingWindow(lead.tzIana);
      document.getElementById("cLocalTime").textContent = cw.timeStr + " (" + lead.timezone + ")";
      document.getElementById("mgrLocalTime").textContent = cw.mgrTimeStr;
      document.getElementById("lblMgrWin").textContent = `${{MANAGER.tzFlag}} ${{isEn ? "Best Call Window — " + MANAGER.tzLabelEn : "Рекомендовано — " + MANAGER.tzLabelRu}}`;
      document.getElementById("mgrWinMorning").textContent = cw.mgrMorning;
      document.getElementById("mgrWinEvening").textContent = (isEn ? "or " : "или ") + cw.mgrEvening;
      document.getElementById("lblUsWin").textContent = isEn
        ? `🇺🇸 Alternative — US Local (${{lead.timezone}})`
        : `🇺🇸 Альтернатива — время США (${{lead.timezone}})`;
      document.getElementById("usWinMorning").textContent = "9:00 AM – 11:30 AM";
      document.getElementById("usWinEvening").textContent = (isEn ? "or " : "или ") + "4:30 PM – 6:30 PM";
      const tzStatus = document.getElementById("tzStatus");
      if (cw.state === "green") {{
        tzStatus.textContent = isEn ? "🟢 Prime Calling Window" : "🟢 Отличное время для звонка";
        tzStatus.style.color = "#6ee7b7";
      }} else if (cw.state === "yellow") {{
        tzStatus.textContent = isEn ? "🟡 Midday (Likely on Job Site)" : "🟡 День (возможно на объекте)";
        tzStatus.style.color = "#fcd34d";
      }} else {{
        tzStatus.textContent = isEn ? "🔴 Off-Hours (Check US Time)" : "🔴 Нерабочие часы в США";
        tzStatus.style.color = "#fda4af";
      }}

      document.getElementById("clientPhoneRaw").textContent = lead.phoneE164;
      document.getElementById("cPhonePretty").textContent = lead.phone;
      document.getElementById("zonusLinkSrc").textContent = lead.zonusUrl;
      document.getElementById("linkZonusEn").href = lead.zonusUrl;
      document.getElementById("linkZonusRu").href = lead.zonusRuUrl;
      document.getElementById("linkMaps").href = lead.mapsUrl || "#";

      const quoteEl = document.getElementById("cTopQuote");
      if (lead.topReviewText) {{
        quoteEl.style.display = "block";
        quoteEl.textContent = `“${{lead.topReviewText}}” — ${{lead.topReviewAuthor}}`;
      }} else {{
        quoteEl.style.display = "none";
      }}

      // Restore existing outcome if already logged
      const existing = loggedCalls[lead.phoneE164];
      selectedStatus = existing ? existing.status : null;
      document.getElementById("noteInput").value = existing ? (existing.note || "") : "";
      document.querySelectorAll(".outcome-btn").forEach((b) => {{
        b.classList.toggle("selected", b.dataset.status === selectedStatus);
      }});
      document.getElementById("btnSaveOutcome").disabled = !selectedStatus;

      renderTabBody(lead);
    }}

    // Event bindings
    document.querySelectorAll(".lang-btn").forEach((b) => {{
      b.addEventListener("click", () => {{
        lang = b.dataset.lang;
        renderAll();
      }});
    }});

    document.querySelectorAll(".tab-btn").forEach((b) => {{
      b.addEventListener("click", () => {{
        activeTab = b.dataset.tab;
        document.querySelectorAll(".tab-btn").forEach((x) => x.classList.toggle("active", x === b));
        renderTabBody(LEADS[currentIdx]);
      }});
    }});

    document.getElementById("leadQuickSelect").addEventListener("change", (e) => {{
      currentIdx = Number(e.target.value) || 0;
      document.getElementById("tgStatusMsg").textContent = "";
      renderAll();
    }});

    document.getElementById("btnPrev").addEventListener("click", () => {{
      if (currentIdx > 0) {{ currentIdx--; document.getElementById("tgStatusMsg").textContent = ""; renderAll(); }}
    }});
    document.getElementById("btnNext").addEventListener("click", () => {{
      if (currentIdx < LEADS.length - 1) {{ currentIdx++; document.getElementById("tgStatusMsg").textContent = ""; renderAll(); }}
    }});

    document.querySelectorAll(".outcome-btn").forEach((b) => {{
      b.addEventListener("click", () => {{
        selectedStatus = b.dataset.status;
        document.querySelectorAll(".outcome-btn").forEach((x) => x.classList.toggle("selected", x === b));
        document.getElementById("btnSaveOutcome").disabled = false;
      }});
    }});

    document.getElementById("btnSaveOutcome").addEventListener("click", async () => {{
      if (!selectedStatus) return;
      const lead = LEADS[currentIdx];
      const note = document.getElementById("noteInput").value.trim();
      const saveBtn = document.getElementById("btnSaveOutcome");
      const statusMsg = document.getElementById("tgStatusMsg");

      saveBtn.disabled = true;
      updateSaveBtnLabel(true);

      loggedCalls[lead.phoneE164] = {{
        status: selectedStatus,
        note,
        slug: lead.slug,
        company: lead.company,
        manager: MANAGER.id,
        updatedAt: new Date().toISOString()
      }};
      saveLocalLogs();
      updateStatsUI();
      renderQuickSelect();

      try {{
        const res = await fetch("/api/calls", {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{
            manager: MANAGER.id,
            managerName: MANAGER.nameRu,
            phone: lead.phone,
            phoneE164: lead.phoneE164,
            company: lead.company,
            owner: lead.owner,
            city: lead.city,
            state: lead.state,
            timezone: lead.timezone,
            slug: lead.slug,
            zonusUrl: lead.zonusUrl,
            status: selectedStatus,
            note,
            outgoingNumber: OUTGOING_PRETTY
          }})
        }});
        const data = await res.json();
        if (data && data.ok) {{
          statusMsg.style.color = "#6ee7b7";
          statusMsg.textContent = lang === "EN"
            ? "✓ Saved & sent to Telegram bot!"
            : "✓ Сохранено и отправлено в Telegram-бот!";
        }} else {{
          statusMsg.style.color = "#fcd34d";
          statusMsg.textContent = lang === "EN"
            ? "Saved locally (Telegram retry pending)"
            : "Сохранено локально (ошибка сети Telegram)";
        }}
      }} catch {{
        statusMsg.style.color = "#fcd34d";
        statusMsg.textContent = lang === "EN"
          ? "Saved locally (offline)"
          : "Сохранено локально (нет связи с сервером)";
      }} finally {{
        updateSaveBtnLabel(false);
        saveBtn.disabled = false;
        if (currentIdx < LEADS.length - 1) {{
          setTimeout(() => {{
            currentIdx++;
            renderAll();
          }}, 550);
        }}
      }}
    }});

    // Native <dialog> Call History + Safari fallback
    const histDialog = document.getElementById("historyDialog");
    document.getElementById("openHistoryBtn").addEventListener("click", () => {{
      const list = document.getElementById("histList");
      const items = LEADS.map((l, idx) => ({{ l, idx, rec: loggedCalls[l.phoneE164] }})).filter((x) => x.rec);
      if (items.length === 0) {{
        list.innerHTML = `<div style="color:#94a3b8;text-align:center;padding:24px;">${{lang === "EN" ? "No logged calls yet." : "Пока нет зафиксированных звонков."}}</div>`;
      }} else {{
        list.innerHTML = items.map(({{ l, idx, rec }}) => `
          <div class="hist-item" data-jump="${{idx}}">
            <div>
              <div style="font-weight:800;color:#fff;">#${{idx + 1}} ${{l.company}}</div>
              <div style="color:#94a3b8;">${{l.phone}} · ${{l.city}}, ${{l.state}}</div>
              ${{rec.note ? `<div style="color:#fcd34d;margin-top:3px;">📝 ${{rec.note}}</div>` : ""}}
            </div>
            <div style="font-weight:800;color:#6ee7b7;white-space:nowrap;">${{rec.status}}</div>
          </div>
        `).join("");
        list.querySelectorAll(".hist-item").forEach((el) => {{
          el.addEventListener("click", () => {{
            currentIdx = Number(el.dataset.jump);
            histDialog.close();
            renderAll();
          }});
        }});
      }}
      histDialog.showModal();
    }});

    if (!("closedBy" in HTMLDialogElement.prototype)) {{
      const outside = (e) => {{
        const r = histDialog.getBoundingClientRect();
        return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
      }};
      let pressedOutside = false;
      histDialog.addEventListener("pointerdown", (e) => {{ pressedOutside = outside(e); }});
      histDialog.addEventListener("pointerup", (e) => {{ if (pressedOutside && outside(e)) histDialog.close(); }});
    }}

    // Periodic clock refresh
    setInterval(() => {{
      const lead = LEADS[currentIdx];
      if (lead) {{
        const cw = getCallingWindow(lead.tzIana);
        document.getElementById("cLocalTime").textContent = cw.timeStr + " (" + lead.timezone + ")";
        document.getElementById("mgrLocalTime").textContent = cw.mgrTimeStr;
      }}
    }}, 30000);

    loadLocalLogs();
    renderAll();
    syncServerLogs();
  </script>
</body>
</html>
"""


def render_dialer_index(data: dict) -> str:
    cards = []
    for mgr in MANAGERS:
        cnt = len(data.get(mgr["id"], []))
        cards.append(f"""
        <a class="mcard" href="/{mgr['id']}">
          <div class="mtop">
            <span class="mname">👩‍💼 {esc(mgr['nameRu'])} / {esc(mgr['nameEn'])}</span>
            <span class="mcnt">{cnt} контактов</span>
          </div>
          <div class="murl">https://zonus.co/{mgr['id']}</div>
        </a>
        """)
    return f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Zonus Asphalt Dialers — Анна, Айнура, Наталья</title>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif; background: #090d16; color: #e2e8f0; min-height: 100vh; display: flex; align-items: center; justify-content: center; padding: 24px 16px; }}
    .box {{ width: 100%; max-width: 620px; background: #111827; border: 1px solid #1f2937; border-radius: 20px; padding: 24px; }}
    h1 {{ margin: 0 0 6px; font-size: 22px; color: #fff; }}
    p {{ margin: 0 0 18px; font-size: 13.5px; color: #94a3b8; }}
    .list {{ display: flex; flex-direction: column; gap: 12px; }}
    .mcard {{ display: block; padding: 16px; border-radius: 14px; background: #0b111e; border: 1px solid rgba(245,158,11,0.35); color: #fff; text-decoration: none; }}
    .mcard:hover {{ background: #142038; }}
    .mtop {{ display: flex; align-items: center; justify-content: space-between; gap: 10px; }}
    .mname {{ font-size: 16px; font-weight: 800; }}
    .mcnt {{ font-size: 12px; font-weight: 800; color: #fcd34d; background: rgba(245,158,11,0.15); padding: 3px 9px; border-radius: 999px; }}
    .murl {{ margin-top: 6px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; color: #6ee7b7; }}
  </style>
</head>
<body>
  <div class="box">
    <h1>Zonus Asphalt — Звонилки (150 контактов)</h1>
    <p>Исходящий номер Zadarma: <strong style="color:#fff;">{OUTGOING_PHONE_PRETTY}</strong> · Итоги звонков уходят в Telegram-бот.</p>
    <div class="list">{''.join(cards)}</div>
  </div>
</body>
</html>
"""


def main():
    data = json.loads(DIALER_LEADS_PATH.read_text(encoding="utf-8"))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for mgr in MANAGERS:
        leads = data.get(mgr["id"], [])
        out_file = OUT_DIR / f"{mgr['id']}.html"
        out_file.write_text(render_dialer_html(mgr, leads), encoding="utf-8")
    (OUT_DIR / "index.html").write_text(render_dialer_index(data), encoding="utf-8")
    print(f"SUCCESS: Rendered bilingual dialers for Anna, Ainura, Natalia in {OUT_DIR}")


if __name__ == "__main__":
    main()
