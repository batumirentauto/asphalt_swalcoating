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