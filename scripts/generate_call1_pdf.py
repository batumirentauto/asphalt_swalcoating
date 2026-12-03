#!/usr/bin/env python3
"""
Generates the updated 2-page A4 Zonus Call #1 Flowchart Playbook PDF
including the visual conversation flowchart (Step 1 Openers -> Step 2 Branches -> Step 3 Closings)
on Page 1 and all 7 Call #1 Objections on Page 2.

Outputs:
  - Call1_Script_Playbook_Zonus.pdf (project root)
  - site_data/assets/Call1_Script_Playbook_Zonus.pdf (downloadable from dialers)
  - /Users/workpc/Documents/Ремонт септиков/Call1_Script_Playbook_Zonus.pdf (sync original)
"""

from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT_ROOT_PDF = ROOT / "Call1_Script_Playbook_Zonus.pdf"
OUT_ASSET_PDF = ROOT / "site_data" / "assets" / "Call1_Script_Playbook_Zonus.pdf"
SEPTIC_PDF = Path("/Users/workpc/Documents/Ремонт септиков/Call1_Script_Playbook_Zonus.pdf")
PREVIEW_DIR = Path("/Users/workpc/.gemini/antigravity/brain/4a382739-7fc7-4025-85bc-81ee9bd11ec4/scratch")

HTML_CONTENT = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<title>Zonus — Блок-схема первого звонка (Call #1)</title>
<style>
  @page { size: A4; margin: 0; }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif;
    color: #0f172a;
    background: #ffffff;
    font-size: 8.6pt;
    line-height: 1.4;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }
  .page {
    width: 210mm;
    height: 297mm;
    padding: 9.5mm 11mm 9mm 11mm;
    display: flex;
    flex-direction: column;
    page-break-after: always;
    position: relative;
    overflow: hidden;
  }
  .page:last-child { page-break-after: avoid; }

  /* Header */
  .header {
    background: linear-gradient(135deg, #062419 0%, #064e3b 55%, #042f2e 100%);
    color: #ffffff;
    padding: 12px 16px;
    border-radius: 10px;
    margin-bottom: 8px;
    border: 1px solid #059669;
  }
  .header-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 5px;
  }
  .logo { font-size: 11pt; font-weight: 900; letter-spacing: 2.6px; color: #ffffff; }
  .logo span { color: #34d399; }
  .badges { display: flex; gap: 6px; align-items: center; }
  .badge {
    background: rgba(16, 185, 129, 0.22);
    border: 1px solid #34d399;
    color: #a7f3d0;
    font-size: 6.5pt;
    font-weight: 800;
    padding: 2px 7px;
    border-radius: 999px;
    letter-spacing: 0.4px;
    text-transform: uppercase;
  }
  .badge-light {
    background: rgba(255, 255, 255, 0.12);
    border: 1px solid rgba(255, 255, 255, 0.3);
    color: #f1f5f9;
  }
  .header h1 { font-size: 13.8pt; font-weight: 900; line-height: 1.18; margin-bottom: 3px; color: #f8fafc; }
  .header p { font-size: 7.9pt; color: #cbd5e1; font-weight: 500; }

  /* Taboo strip */
  .taboo-bar {
    background: #fef2f2;
    border: 1px solid #fca5a5;
    border-left: 4px solid #dc2626;
    border-radius: 7px;
    padding: 5.5px 10px;
    margin-bottom: 8px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    font-size: 7.6pt;
    color: #7f1d1d;
  }
  .taboo-bar strong { color: #991b1b; }
  .taboo-code {
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    background: #fee2e2;
    color: #991b1b;
    padding: 1px 5px;
    border-radius: 4px;
    font-weight: 700;
  }

  /* Flowchart Step Container */
  .step-wrap {
    border-radius: 10px;
    border: 1.4px solid #cbd5e1;
    background: #f8fafc;
    padding: 8.5px 11px;
  }
  .step-wrap.step-open { border-color: #10b981; background: #f0fdf9; }
  .step-wrap.step-branch { border-color: #f59e0b; background: #fffbeb; }
  .step-wrap.step-close { border-color: #0284c7; background: #f0f9ff; }

  .step-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 6px;
  }
  .step-title {
    display: flex;
    align-items: center;
    gap: 7px;
    font-size: 8.6pt;
    font-weight: 900;
    letter-spacing: 0.3px;
    text-transform: uppercase;
    color: #0f172a;
  }
  .step-num {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 19px;
    height: 19px;
    border-radius: 999px;
    font-size: 7.8pt;
    font-weight: 900;
    color: #ffffff;
    background: #059669;
  }
  .step-branch .step-num { background: #d97706; }
  .step-close .step-num { background: #0284c7; }
  .step-hint { font-size: 7.4pt; color: #475569; font-weight: 600; }

  .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
  .grid-3 { display: grid; grid-template-columns: 0.85fr 1.35fr 0.85fr; gap: 7px; }

  .box {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 7.5px 9.5px;
  }
  .box-tag {
    display: inline-block;
    font-size: 6.7pt;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.4px;
    padding: 1.5px 6px;
    border-radius: 4px;
    margin-bottom: 4px;
  }
  .tag-green { background: #d1fae5; color: #065f46; }
  .tag-blue  { background: #e0f2fe; color: #075985; }
  .tag-amber { background: #fef3c7; color: #92400e; }
  .tag-slate { background: #e2e8f0; color: #334155; }

  .quote {
    font-size: 8.2pt;
    font-weight: 600;
    color: #0f172a;
    line-height: 1.38;
  }
  .quote-lead { font-size: 8.6pt; font-weight: 800; color: #064e3b; }
  .var {
    background: #ecfdf5;
    color: #047857;
    border: 1px solid #a7f3d0;
    border-radius: 3px;
    padding: 0 3.5px;
    font-weight: 800;
    font-size: 7.8pt;
  }
  .var-blue {
    background: #e0f2fe;
    color: #0369a1;
    border: 1px solid #bae6fd;
  }
  .pause {
    display: inline-block;
    margin: 3.5px 0;
    padding: 1.5px 7px;
    border-radius: 5px;
    background: #fef3c7;
    border: 1px dashed #d97706;
    color: #92400e;
    font-size: 7pt;
    font-weight: 800;
  }
  .sub-note {
    margin-top: 6px;
    background: #ffffff;
    border: 1px solid #a7f3d0;
    border-left: 3px solid #10b981;
    border-radius: 7px;
    padding: 5.5px 9px;
    font-size: 7.7pt;
    color: #1e293b;
  }
  .sub-note strong { color: #065f46; }

  /* Flow connectors */
  .flow-arrow {
    display: flex;
    justify-content: center;
    align-items: center;
    height: 16px;
    position: relative;
  }
  .flow-pill {
    font-size: 6.9pt;
    font-weight: 800;
    color: #475569;
    background: #f1f5f9;
    border: 1px solid #cbd5e1;
    border-radius: 999px;
    padding: 0.5px 9px;
    display: inline-flex;
    align-items: center;
    gap: 5px;
  }

  .branch-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 7px 8.5px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 4px;
  }
  .branch-card.b-yes { border-top: 3px solid #10b981; }
  .branch-card.b-wary { border-top: 3px solid #f59e0b; }
  .branch-card.b-alt { border-top: 3px solid #0284c7; }
  .branch-dest {
    font-size: 7pt;
    font-weight: 800;
    color: #065f46;
    background: #ecfdf5;
    border-radius: 4px;
    padding: 2px 6px;
    text-align: center;
    margin-top: 2px;
  }
  .b-wary .branch-dest { color: #92400e; background: #fef3c7; }
  .b-alt .branch-dest { color: #075985; background: #e0f2fe; }

  /* Page 2 styling */
  .page2-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-bottom: 7px;
    margin-bottom: 10px;
    border-bottom: 2px solid #064e3b;
  }
  .page2-title { font-size: 11.5pt; font-weight: 900; color: #064e3b; letter-spacing: 0.2px; }
  .page2-sub { font-size: 7.8pt; color: #64748b; font-weight: 700; }

  .obj-card {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-left: 3.5px solid #059669;
    border-radius: 8px;
    padding: 7.5px 10.5px;
    margin-bottom: 7.5px;
  }
  .obj-head {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 8px;
    margin-bottom: 4px;
  }
  .obj-q { font-size: 8.4pt; font-weight: 800; color: #0f172a; }
  .obj-num {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 17px;
    height: 17px;
    border-radius: 4px;
    background: #064e3b;
    color: #fff;
    font-size: 7.5pt;
    font-weight: 900;
    margin-right: 5px;
  }
  .obj-en-q { font-size: 7.6pt; color: #64748b; font-style: italic; font-weight: 600; }
  .obj-split { display: grid; grid-template-columns: 1fr 1fr; gap: 7px; margin-top: 4px; }
  .obj-subbox { background: #ffffff; border: 1px solid #e2e8f0; border-radius: 6px; padding: 6px 8px; }
  .obj-followup {
    margin-top: 5px;
    background: #ecfdf5;
    border: 1px solid #a7f3d0;
    border-radius: 6px;
    padding: 5px 8px;
    font-size: 7.9pt;
    font-weight: 600;
    color: #064e3b;
  }
  .obj-followup-tag {
    display: inline-block;
    font-size: 6.5pt;
    font-weight: 900;
    text-transform: uppercase;
    color: #047857;
    margin-bottom: 2px;
  }

  .summary-box {
    margin-top: auto;
    background: #062419;
    color: #e2e8f0;
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 7.7pt;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
  }
  .summary-box strong { color: #34d399; }

  .footer {
    margin-top: auto;
    padding-top: 6px;
    border-top: 1px solid #e2e8f0;
    display: flex;
    justify-content: space-between;
    font-size: 7pt;
    color: #64748b;
    font-weight: 600;
  }
</style>
</head>
<body>

<!-- ==================== PAGE 1: VISUAL FLOWCHART ==================== -->
<div class="page">
  <div class="header">
    <div class="header-top">
      <div class="logo">ZON<span>U</span>S</div>
      <div class="badges">
        <span class="badge">Модуль 1 · Call #1</span>
        <span class="badge badge-light">Блок-схема сценария</span>
      </div>
    </div>
    <h1>Скрипт первого звонка (Cold Call #1) — Блок-схема</h1>
    <p>Единственная цель звонка — получить согласие отправить ссылку на готовый образец страницы (SMS или Email) и спокойно договориться о коротком созвоне завтра.</p>
  </div>

  <div class="taboo-bar">
    <div><strong>🚫 ТАБУ:</strong> Никогда не говорить <span class="taboo-code">Who I’m talking with?</span> / <span class="taboo-code">Who am I talking to?</span> и не произносить <span class="taboo-code">LLC / Inc.</span> в названии компании.</div>
    <div><strong>Спокойный тон · Без продаж в лоб</strong></div>
  </div>

  <!-- STEP 1: OPENERS -->
  <div class="step-wrap step-open">
    <div class="step-head">
      <div class="step-title"><span class="step-num">1</span> Начало разговора (Opener)</div>
      <div class="step-hint">Короткая пауза после 1-го вопроса</div>
    </div>

    <div class="grid-2">
      <div class="box">
        <span class="box-tag tag-green">Вариант A · Известно имя</span>
        <div class="quote quote-lead">“Hey <span class="var">[Имя]</span>?”</div>
        <div class="pause">⏸ пауза до ‘Yeah’</div>
        <div class="quote">
          “It’s <span class="var">[Имя менеджера]</span> — I’m calling about <span class="var">[Company]</span>. I came across you guys on Google and put together a sample page built specifically to help you stand out online.”
          <br><br>
          “Can I shoot the link over to this cell so you can take a look?”
        </div>
      </div>

      <div class="box">
        <span class="box-tag tag-blue">Вариант B · Только компания</span>
        <div class="quote quote-lead">“Hey, is this <span class="var">[Company]</span>?”</div>
        <div class="pause">⏸ пауза до ‘Yeah’</div>
        <div class="quote">
          “Hi, it’s <span class="var">[Имя менеджера]</span>. I came across you guys on Google and put together a sample page built specifically to help you stand out online.”
          <br><br>
          “Can I shoot the link over to this number so you can take a look?”
        </div>
      </div>
    </div>

    <div class="sub-note">
      <strong>⚡ Если собеседник сам назвал имя или компанию в приветствии</strong> (например, <em>“This is Mike”</em>) — первый вопрос пропускаем, начинаем сразу со 2-й реплики:
      <em>“Hi <span class="var">Mike</span>, it’s <span class="var">[Имя менеджера]</span> — I’m calling about <span class="var">[Company]</span>. I came across you guys on Google and put together a sample page built specifically to help you stand out online. Can I shoot the link over to this cell so you can take a look?”</em>
    </div>
  </div>

  <div class="flow-arrow"><span class="flow-pill">▼ Как ответил собеседник? (3 ветки сценария) ▼</span></div>

  <!-- STEP 2: 3 REACTION BRANCHES -->
  <div class="step-wrap step-branch">
    <div class="step-head">
      <div class="step-title"><span class="step-num">2</span> Развилка по реакции собеседника</div>
      <div class="step-hint">Любой ответ мягко ведёт к каналу SMS или Email</div>
    </div>

    <div class="grid-3">
      <div class="branch-card b-yes">
        <div>
          <span class="box-tag tag-green">🟢 Ветка А · Согласен</span>
          <div class="quote" style="font-size:7.8pt;">Сказал <em>“Yeah, sure” / “Go ahead” / “Send it here”</em> — подтвердил этот же номер.</div>
        </div>
        <div class="branch-dest">⬇ Переход к Шагу 3А</div>
      </div>

      <div class="branch-card b-wary">
        <div>
          <span class="box-tag tag-amber">🟡 Ветка Б · Насторожился / Вопрос</span>
          <div class="quote" style="font-size:7.6pt;color:#475569;margin-bottom:3px;"><em>“Wait, who are you with?” / “What’s this for?”</em></div>
          <div class="quote" style="font-size:7.9pt;">“I build custom project pages for contractors — just wanted to show you what I put together for you guys, no pressure.”</div>
        </div>
        <div class="branch-dest">➜ Другие 7 возражений на стр. 2 → Шаг 3</div>
      </div>

      <div class="branch-card b-alt">
        <div>
          <span class="box-tag tag-blue">🔵 Ветка В · Другой контакт</span>
          <div class="quote" style="font-size:7.8pt;">Продиктовал <strong>другой номер</strong> или <strong>Email</strong> (либо секретарь дал почту).</div>
        </div>
        <div class="branch-dest">⬇ Переход к Шагу 3Б</div>
      </div>
    </div>
  </div>

  <div class="flow-arrow"><span class="flow-pill">▼ Согласие получено → Финальное закрытие звонка ▼</span></div>

  <!-- STEP 3: CLOSINGS (EXACTLY FROM USER SCREENSHOT) -->
  <div class="step-wrap step-close">
    <div class="step-head">
      <div class="step-title"><span class="step-num">3</span> Финальное закрытие первого звонка (Closing)</div>
      <div class="step-hint">Фиксируем отправку + короткий созвон завтра</div>
    </div>

    <div class="grid-2">
      <div class="box" style="border-left: 3px solid #10b981;">
        <span class="box-tag tag-green">3А · На этот же номер (Same Number)</span>
        <div class="quote">
          “Got it, sending that right now — it’ll come from this same number.<br>
          Take a look whenever you have a minute, and I'll give you a quick ring tomorrow to see what you think. Works for you?”
        </div>
        <div class="pause">⏸ пауза до “Yeah” / “Sure”</div>
        <div class="quote quote-lead">
          “Appreciate it, <span class="var">[Имя]</span>. Have a great rest of your day.”
        </div>
      </div>

      <div class="box" style="border-left: 3px solid #0284c7;">
        <span class="box-tag tag-blue">3Б · Другой номер или почта (Other / Email)</span>
        <div class="quote">
          “Got it, sending it over to <span class="var var-blue">[that number / your email]</span> right now — it'll come from <span class="var var-blue">[Имя менеджера]</span>.<br>
          Take a look whenever you get a chance, and I'll give you a quick ring tomorrow to get your thoughts. Works for you?”
        </div>
        <div class="pause">⏸ пауза до “Yeah” / “Sure”</div>
        <div class="quote quote-lead">
          “Appreciate it, <span class="var">[Имя]</span>. Have a great rest of your day.”
        </div>
      </div>
    </div>
  </div>

  <div class="footer">
    <span>ZONUS · Playbook первого звонка (Call #1) · Блок-схема</span>
    <span>После звонка: отправь ссылку и зафиксируй статус в звонилке · Страница 1 из 2</span>
  </div>
</div>

<!-- ==================== PAGE 2: ALL 7 OBJECTIONS ==================== -->
<div class="page">
  <div class="page2-header">
    <div class="page2-title">ОТРАБОТКА ВОПРОСОВ И ВОЗРАЖЕНИЙ (1–7 ИЗ 7)</div>
    <div class="page2-sub">Каждый ответ мягко возвращает к выбору канала: Email или SMS → Шаг 3</div>
  </div>

  <div class="obj-card">
    <div class="obj-head">
      <div class="obj-q"><span class="obj-num">1</span> «Вы мне что-то продаёте?»</div>
      <div class="obj-en-q">“Are you trying to sell me something?”</div>
    </div>
    <div class="quote">“No, I’m not calling to sell you anything. I already put together a sample page for <span class="var">[Company]</span> and just wanted to send it over for you to check out. Should I email it, or is this number good for texts?”</div>
  </div>

  <div class="obj-card">
    <div class="obj-head">
      <div class="obj-q"><span class="obj-num">2</span> Нет на месте / Занят / Офисный номер</div>
      <div class="obj-en-q">Gatekeeper or Busy Owner</div>
    </div>
    <div class="obj-split">
      <div class="obj-subbox">
        <span class="box-tag tag-amber">Если секретарь (Gatekeeper)</span>
        <div class="quote">“Got it, thanks for letting me know. What’s a good email to send it to so <span class="var">[Имя владельца / you guys]</span> can take a look?”</div>
      </div>
      <div class="obj-subbox">
        <span class="box-tag tag-green">Если владелец (Owner)</span>
        <div class="quote">“Got it, no problem. Should I email it over instead, or is texting easier for you?”</div>
      </div>
    </div>
  </div>

  <div class="obj-card">
    <div class="obj-head">
      <div class="obj-q"><span class="obj-num">3</span> «Продиктуйте сайт / Что за ссылка?»</div>
      <div class="obj-en-q">“What’s the website / link?”</div>
    </div>
    <div class="quote">“It’s <span class="var">zonus.co/[slug]</span> — spelled <span class="var">Z-O-N-U-S dot C-O</span> (Zebra, Ocean, November, Uniform, Sierra). I’m calling right from this number, so if it’s easier, I can just text it over to you. Is this a good number for texts?”</div>
  </div>

  <div class="obj-card">
    <div class="obj-head">
      <div class="obj-q"><span class="obj-num">4</span> «Откуда мой номер?» / «Вы местные?»</div>
      <div class="obj-en-q">“Where did you get my number? / Are you local?”</div>
    </div>
    <div class="quote">“I found your number right on your public Google listing. To be upfront, I’m not local to <span class="var">[City]</span> — I work remotely with contractors across the country. I already put together a quick sample page for <span class="var">[Company]</span> — should I send the link to your email, or is this number good for texts?”</div>
  </div>

  <div class="obj-card">
    <div class="obj-head">
      <div class="obj-q"><span class="obj-num">5</span> «В чём подвох?» / «Сколько это стоит?»</div>
      <div class="obj-en-q">“What’s the catch? / How much is it?”</div>
    </div>
    <div class="quote">“No catch at all — it’s just way easier for me to show you an actual sample than to pitch you over the phone. Checking it out doesn’t cost you anything. If you like it and want it live, it’s just a flat one-time fee of <strong>$2,500</strong> with no monthly contracts. Should I email the link over, or is this number good for texts?”</div>
  </div>

  <div class="obj-card">
    <div class="obj-head">
      <div class="obj-q"><span class="obj-num">6</span> «Нам хватает работы / Только сарафанное радио»</div>
      <div class="obj-en-q">“We’re busy / Word of mouth only”</div>
    </div>
    <div class="quote">“Fair enough, word of mouth is always the best kind of business. I had a quick idea for a simple one-page site so people searching your name after a referral have somewhere solid to land. Mind if I send over a quick visual for you to glance at?”</div>
  </div>

  <div class="obj-card">
    <div class="obj-head">
      <div class="obj-q"><span class="obj-num">7</span> «Нужно посоветоваться с партнёром»</div>
      <div class="obj-en-q">“I need to talk to my partner”</div>
    </div>
    <div class="quote">“Of course — what’s the best email to send it to? Or if you’re on a cell and texting is easier, let me know.”</div>
    <div class="obj-followup">
      <div class="obj-followup-tag">➜ После того как продиктует контакт:</div><br>
      “Got it, sending it over now. I’ll give you guys a couple of days to look it over with your partner and check back in later this week to see what you think.”
    </div>
  </div>

  <div class="summary-box">
    <div><strong>Правило блок-схемы:</strong> Как только клиент дал согласие на SMS или продиктовал Email/номер — сразу завершаем разговор по <strong>Шагу 3А</strong> или <strong>Шагу 3Б</strong> (стр. 1) и нажимаем итоговую кнопку в звонилке.</div>
    <div style="white-space:nowrap;font-weight:800;color:#fcd34d;">+1 (585) 438-0111</div>
  </div>

  <div class="footer">
    <span>ZONUS · Playbook первого звонка (Call #1) · Возражения 1–7</span>
    <span>Модуль 1: Call #1 · Модуль 2: SMS / Email · Модуль 3: Call #2 · Страница 2 из 2</span>
  </div>
</div>

</body>
</html>
"""


def main():
    OUT_ASSET_PDF.parent.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 794, "height": 1123})
        page.set_content(HTML_CONTENT, wait_until="networkidle")
        pdf_bytes = page.pdf(format="A4", print_background=True, margin={"top": "0", "right": "0", "bottom": "0", "left": "0"})

        OUT_ROOT_PDF.write_bytes(pdf_bytes)
        OUT_ASSET_PDF.write_bytes(pdf_bytes)
        if SEPTIC_PDF.parent.is_dir():
            SEPTIC_PDF.write_bytes(pdf_bytes)

        # Render PNG previews of both pages for visual QA
        pages = page.locator(".page")
        for idx in range(pages.count()):
            pages.nth(idx).screenshot(path=str(PREVIEW_DIR / f"call1_pdf_p{idx + 1}.png"))

        browser.close()

    print(f"SUCCESS: Generated {OUT_ROOT_PDF} ({len(pdf_bytes)} bytes) + synced to assets & septic folder!")


if __name__ == "__main__":
    main()
