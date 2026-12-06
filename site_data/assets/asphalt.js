(function () {
  // Mobile menu toggle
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
  const calc = document.getElementById('asphaltCalc');
  if (calc) {
    const state = { service: 'sealcoat', area: 'std', cond: 'good' };
    const labels = { service: '', area: '', cond: '' };
    const priceTable = {
      sealcoat:       { small: [260, 420],   std: [450, 780],    large: [820, 1450],   comm: [1600, 3800] },
      sealcoat_2coat: { small: [360, 560],   std: [620, 1050],   large: [1150, 2050],  comm: [2300, 5200] },
      crackseal:      { small: [380, 590],   std: [620, 1050],   large: [1100, 1950],  comm: [2200, 4900] },
      crack_only:     { small: [180, 320],   std: [300, 540],    large: [550, 980],    comm: [1100, 2400] },
      paving:         { small: [2400, 4200], std: [4500, 8200],  large: [8500, 15500], comm: [16000, 38000] },
      patching:       { small: [650, 1250],  std: [1200, 2400],  large: [2500, 4800],  comm: [4800, 9500] },
      lot_paving:     { small: [3200, 6200], std: [6500, 12500], large: [13000, 26000],comm: [26000, 58000] },
      lot_seal:       { small: [1100, 2100], std: [2200, 4200],  large: [4500, 8800],  comm: [9000, 21000] },
      striping:       { small: [450, 850],   std: [850, 1650],   large: [1700, 3400],  comm: [3500, 7500] },
      striping_new:   { small: [650, 1200],  std: [1250, 2400],  large: [2500, 4900],  comm: [5000, 10500] },
      grading:        { small: [1200, 2400], std: [2500, 4900],  large: [5000, 9500],  comm: [9500, 21000] },
      road:           { small: [4500, 8500], std: [8800, 16500], large: [17000, 34000],comm: [34000, 75000] },
      lot:            { small: [1400, 2600], std: [2800, 5400],  large: [5800, 11500], comm: [12000, 28000] },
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

  // Interactive Topic Chips (highlight matching reviews & auto-open extra reviews if matched there)
  const topicPills = Array.from(document.querySelectorAll('.topic-pill[data-topic]'));
  if (topicPills.length > 0) {
    const revCards = Array.from(document.querySelectorAll('#reviews .rev-spotlight, #reviews .rev-card'));
    const moreDisc = document.querySelector('#reviews details.gm1-disclosure');
    let activeTopic = '';
    topicPills.forEach((pill) => {
      pill.addEventListener('click', () => {
        const topic = (pill.getAttribute('data-topic') || '').toLowerCase();
        activeTopic = activeTopic === topic ? '' : topic;
        topicPills.forEach((p) => {
          const isAct = activeTopic !== '' && (p.getAttribute('data-topic') || '').toLowerCase() === activeTopic;
          p.classList.toggle('active', isAct);
          p.setAttribute('aria-pressed', String(isAct));
        });
        let matchedInMore = false;
        const words = activeTopic ? activeTopic.split(/\s+/).filter((w) => w.length >= 3) : [];
        revCards.forEach((card) => {
          if (!activeTopic) {
            card.classList.remove('topic-match');
            return;
          }
          const txt = (card.textContent || '').toLowerCase();
          const hit = txt.includes(activeTopic) || (words.length > 0 && words.every((w) => txt.includes(w)));
          card.classList.toggle('topic-match', hit);
          if (hit && moreDisc && moreDisc.contains(card)) matchedInMore = true;
        });
        if (matchedInMore && moreDisc && !moreDisc.open) moreDisc.open = true;
      });
    });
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