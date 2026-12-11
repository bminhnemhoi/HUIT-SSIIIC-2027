// Bộ icon kiểu motion graphics: hình phẳng, viền mực, bóng lệch cứng, tia "pop".
// Mở bằng trình duyệt thì chuyển động; khi in PDF thì đứng yên ở tư thế gốc.
(() => {
  const K = '#1F1C17', CR = '#FBF5E6', PU = '#3F3A8F', LA = '#C9C5FF', YE = '#F2C84B',
    OR = '#E8893A', RE = '#D2453F', GR = '#1F9E7A', SK = '#8FC1E8', BL = '#4C7BD9', GY = '#9A9CC4';
  const s = `stroke="${K}" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"`;
  const cloud = (fill, dx = 0, dy = 0) =>
    `<path transform="translate(${dx} ${dy})" ${s} fill="${fill}" d="M48 128C22 128 20 92 46 88C46 60 80 46 100 64C112 40 152 44 154 76C180 78 182 128 152 128Z"/>`;
  const drops = (y = 144, c = BL) => [62, 92, 122, 150].map((x, i) =>
    `<path class="mg-rain" style="animation-delay:${i * -0.27}s" stroke="${c}" stroke-width="8" stroke-linecap="round" d="M${x} ${y}l-6 20"/>`).join('');
  const I = {
    storm: () => `${cloud(GY)}<path ${s} fill="#fff" fill-opacity=".35" stroke="none" d="M60 92c4-14 18-22 32-18"/>
      <path class="mg-bolt" ${s} fill="${YE}" d="M108 112L86 152h20l-12 38 40-50h-21l13-28z"/>${drops(146, SK)}`,
    rain: () => `${cloud(CR)}<path fill="none" stroke="${K}" stroke-width="5" stroke-linecap="round" d="M62 96c4-12 16-20 30-17"/>${drops(146, BL)}`,
    sun: () => `<g class="mg-spin">${[0, 45, 90, 135, 180, 225, 270, 315].map(a =>
      `<path transform="rotate(${a} 100 100)" ${s} fill="${YE}" d="M100 18l10 26h-20z"/>`).join('')}</g>
      <circle ${s} fill="${YE}" cx="100" cy="100" r="40"/><circle fill="#fff" fill-opacity=".45" cx="86" cy="86" r="10"/>`,
    sunCloud: () => `<g class="mg-spin" style="transform-origin:128px 64px!important">${[0, 45, 90, 135, 180, 225, 270, 315].map(a =>
      `<path transform="rotate(${a} 128 64)" ${s} fill="${YE}" d="M128 4l8 20h-16z"/>`).join('')}</g>
      <circle ${s} fill="${YE}" cx="128" cy="64" r="32"/>${cloud(CR, -8, 24)}`,
    wind: () => `<g fill="none" stroke="${K}" stroke-width="9" stroke-linecap="round">
      <path class="mg-dash" d="M26 76h96a22 22 0 1 0-22-22"/>
      <path class="mg-dash" style="animation-delay:-.6s" d="M26 108h128a20 20 0 1 1-20 20"/>
      <path class="mg-dash" style="animation-delay:-1.2s" d="M26 140h70"/></g>
      <g fill="none" stroke="${SK}" stroke-width="4" stroke-linecap="round" opacity=".9">
      <path d="M26 76h96a22 22 0 1 0-22-22"/><path d="M26 108h128a20 20 0 1 1-20 20"/><path d="M26 140h70"/></g>`,
    wave: () => `<path class="mg-bob" ${s} fill="${BL}" d="M14 150c18 0 18-60 56-60 30 0 40 30 20 44 26 4 30-34 58-34 22 0 34 20 38 50z"/>
      <path ${s} fill="${SK}" d="M14 150c30-14 40 10 62 0s38-14 62 0 40 10 50 0v34H14z"/>
      <circle class="mg-tw" fill="#fff" cx="60" cy="110" r="5"/><circle class="mg-tw" style="animation-delay:-.7s" fill="#fff" cx="150" cy="112" r="4"/>`,
    umbrella: () => `<g class="mg-sway"><path ${s} fill="${RE}" d="M24 104a76 76 0 0 1 152 0c-12-10-26-10-38 0-12-10-26-10-38 0-12-10-26-10-38 0-12-10-26-10-38 0z"/>
      <path ${s} fill="${YE}" d="M100 28c-20 20-24 50-24 76 12-10 26-10 24 0 0-10 12-10 24 0 0-26-4-56-24-76z"/>
      <path fill="none" ${s} d="M100 104v62a14 14 0 0 1-28 0"/></g>${drops(14, SK).replace(/M(\d+) 14/g, (_m, x) => `M${+x * 1.25 - 20} 0`)}`,
    lens: () => `<g class="mg-wig"><path ${s} fill="${PU}" d="M128 128l44 44"/><path stroke="${PU}" stroke-width="22" stroke-linecap="round" d="M132 132l38 38"/>
      <path fill="none" stroke="${K}" stroke-width="6" d="M132 132l38 38"/>
      <circle ${s} fill="${SK}" cx="88" cy="88" r="54"/><path fill="none" stroke="${CR}" stroke-width="10" stroke-linecap="round" d="M56 76a36 36 0 0 1 22-22"/></g>`,
    shield: () => `<g class="mg-pulse"><path ${s} fill="${GR}" d="M100 18l66 24v50c0 44-28 74-66 90-38-16-66-46-66-90V42z"/>
      <path fill="none" stroke="${CR}" stroke-width="14" stroke-linecap="round" stroke-linejoin="round" d="M68 98l22 22 44-46"/></g>`,
    coins: () => `<g class="mg-bob">${[150, 128, 106].map(y => `<path ${s} fill="${YE}" d="M40 ${y}v-14h96v14c0 9-22 16-48 16s-48-7-48-16z"/><ellipse ${s} fill="${YE}" cx="88" cy="${y - 14}" rx="48" ry="15"/>`).join('')}</g>
      <g class="mg-spinY"><circle ${s} fill="${OR}" cx="148" cy="64" r="34"/><text x="148" y="78" text-anchor="middle" font-family="Bricolage Grotesque,sans-serif" font-weight="800" font-size="40" fill="${CR}">₫</text></g>`,
    heart: () => `<path class="mg-beat" ${s} fill="${RE}" d="M100 172C40 128 20 98 34 66c12-28 50-30 66-4 16-26 54-24 66 4 14 32-6 62-66 106z"/>
      <path fill="#fff" fill-opacity=".45" d="M52 72c6-10 18-14 28-10-12 2-20 10-24 20z"/>`,
    phone: () => `<g class="mg-wig"><rect ${s} fill="${PU}" x="54" y="20" width="92" height="164" rx="18"/><rect ${s} fill="${CR}" x="66" y="40" width="68" height="114" rx="6"/>
      <path stroke="${K}" stroke-width="5" stroke-linecap="round" d="M80 66h40M80 84h28M80 102h36"/><circle fill="${K}" cx="100" cy="170" r="5"/></g>
      <g class="mg-pop2"><circle ${s} fill="${RE}" cx="146" cy="44" r="28"/><path stroke="${CR}" stroke-width="9" stroke-linecap="round" d="M146 30v16M146 58v1"/></g>`,
    pin: () => `<ellipse class="mg-shadowpulse" fill="${K}" opacity=".2" cx="100" cy="182" rx="34" ry="9"/>
      <g class="mg-hop"><path ${s} fill="${RE}" d="M100 172C62 124 46 98 46 74a54 54 0 0 1 108 0c0 24-16 50-54 98z"/><circle ${s} fill="${CR}" cx="100" cy="74" r="20"/></g>`,
    bot: () => `<g class="mg-bob"><path fill="none" ${s} d="M100 50V28"/><circle class="mg-blink" ${s} fill="${OR}" cx="100" cy="22" r="11"/>
      <rect ${s} fill="${LA}" x="36" y="50" width="128" height="104" rx="30"/><rect ${s} fill="${CR}" x="56" y="74" width="88" height="50" rx="18"/>
      <g class="mg-eyes"><circle fill="${K}" cx="82" cy="98" r="8"/><circle fill="${K}" cx="118" cy="98" r="8"/></g>
      <path fill="none" stroke="${K}" stroke-width="5" stroke-linecap="round" d="M88 140q12 8 24 0"/><rect ${s} fill="${PU}" x="22" y="88" width="16" height="32" rx="6"/><rect ${s} fill="${PU}" x="162" y="88" width="16" height="32" rx="6"/></g>`,
    doc: () => `<g class="mg-sway"><path ${s} fill="${CR}" d="M46 20h80l32 32v128H46z"/><path ${s} fill="${LA}" d="M126 20v32h32z"/>
      <path stroke="${K}" stroke-width="6" stroke-linecap="round" d="M66 76h56M66 100h72M66 124h48"/></g>
      <g transform="rotate(-12 140 150)"><rect ${s} fill="${GR}" x="104" y="134" width="74" height="40" rx="8"/><path fill="none" stroke="${CR}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" d="M124 154l10 9 20-20"/></g>`,
    people: () => `<g class="mg-bob"><circle ${s} fill="${OR}" cx="132" cy="70" r="24"/><path ${s} fill="${OR}" d="M92 164c0-30 18-50 40-50s40 20 40 50z"/></g>
      <g class="mg-bob" style="animation-delay:-1s"><circle ${s} fill="${LA}" cx="72" cy="78" r="26"/><path ${s} fill="${PU}" d="M28 176c0-32 20-54 44-54s44 22 44 54z"/></g>`,
    watch: () => `<rect ${s} fill="${PU}" x="88" y="14" width="24" height="18" rx="4"/><path fill="none" ${s} d="M150 48l12-12"/>
      <circle ${s} fill="${CR}" cx="100" cy="112" r="70"/><path fill="${YE}" d="M100 112V50a62 62 0 0 1 59 43z" opacity=".85"/>
      <path class="mg-hand" stroke="${K}" stroke-width="8" stroke-linecap="round" d="M100 112V62"/><circle fill="${K}" cx="100" cy="112" r="9"/>`,
    target: () => `<circle ${s} fill="${RE}" cx="92" cy="108" r="74"/><circle ${s} fill="${CR}" cx="92" cy="108" r="50"/><circle ${s} fill="${RE}" cx="92" cy="108" r="26"/>
      <g class="mg-thunk"><path fill="none" ${s} d="M92 108l78-78"/><path ${s} fill="${YE}" d="M170 30l-4 26 22-4 10-22-24 4z"/></g>`,
    rocket: () => `<g class="mg-bob"><path class="mg-flame" ${s} fill="${OR}" d="M86 150c0 18 6 30 14 40 8-10 14-22 14-40z"/>
      <path ${s} fill="${RE}" d="M70 120l-22 30 26-6zM130 120l22 30-26-6z"/>
      <path ${s} fill="${CR}" d="M100 14c26 22 34 60 30 114H70c-4-54 4-92 30-114z"/><circle ${s} fill="${SK}" cx="100" cy="72" r="16"/></g>`,
    rainbow: () => `${[[RE, 80], [OR, 66], [YE, 52], [GR, 38], [BL, 24]].map(([c, r]) =>
      `<path fill="none" stroke="${K}" stroke-width="20" d="M${100 - r} 150a${r} ${r} 0 0 1 ${2 * r} 0"/><path fill="none" stroke="${c}" stroke-width="12" d="M${100 - r} 150a${r} ${r} 0 0 1 ${2 * r} 0"/>`).join('')}
      ${cloud(CR, -70, 66).replace('<path', '<path class="mg-drift"')}`,
    spark: () => `<path class="mg-tw" ${s} fill="${YE}" d="M100 20c6 46 20 60 66 80-46 20-60 34-66 80-6-46-20-60-66-80 46-20 60-34 66-80z"/>`,
    qr: () => `<rect ${s} fill="${CR}" x="30" y="30" width="140" height="140" rx="14"/>${[[48, 48], [114, 48], [48, 114]].map(([x, y]) =>
      `<rect fill="${K}" x="${x}" y="${y}" width="38" height="38" rx="6"/><rect fill="${CR}" x="${x + 9}" y="${y + 9}" width="20" height="20" rx="3"/><rect fill="${K}" x="${x + 14}" y="${y + 14}" width="10" height="10"/>`).join('')}
      <rect fill="${K}" x="120" y="120" width="12" height="12"/><rect fill="${K}" x="140" y="134" width="12" height="12"/><rect fill="${K}" x="122" y="144" width="10" height="10"/>
      <rect class="mg-scan" fill="${GR}" x="36" y="60" width="128" height="6" rx="3" opacity=".9"/>`,
  };
  const pop = `<g class="mg-popl" fill="none" stroke="${K}" stroke-width="6" stroke-linecap="round"><path d="M-2 40l-14-10M6 18l-8-16M30 6l-2-16"/></g>`;
  window.mgIcons = () => document.querySelectorAll('[data-mg]').forEach(el => {
    const f = I[el.dataset.mg]; if (!f) return;
    const body = f();
    el.innerHTML = `<svg viewBox="-24 -24 248 248" aria-hidden="true"><g class="mg-sh" transform="translate(9 9)">${body}</g><g>${body}</g>${el.hasAttribute('data-pop') ? pop : ''}</svg>`;
  });
})();
