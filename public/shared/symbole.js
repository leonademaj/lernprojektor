// Eigene Zeichnungen statt Emojis: Der Pi hat keine Emoji-Schrift. Alles als Inline-SVG (64 x 64), Farben über currentColor und feste Töne.
window.symbole = (() => {
  const R = (inhalt) => `<svg viewBox="0 0 64 64" width="1em" height="1em" aria-hidden="true" focusable="false">${inhalt}</svg>`;
  const S = 'fill="none" stroke="#2b3a67" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"';
  const bilder = {
    // Zählen und Zahlenfolgen: drei Punkte auf dem Zahlenstrahl mit Sprungbogen
    zahlen: R(`<path d="M8 44h48" ${S}/><circle cx="16" cy="44" r="5" fill="#f3b81f"/><circle cx="32" cy="44" r="5" fill="#f3b81f"/><circle cx="48" cy="44" r="5" fill="#f3b81f"/><path d="M16 36q8-16 16 0M32 36q8-16 16 0" ${S}/>`),
    plusminus: R(`<circle cx="32" cy="32" r="26" fill="#ffe9a6"/><path d="M32 16v20M22 26h20M20 46h24" ${S}/>`),
    einmaleins: R(`<circle cx="32" cy="32" r="26" fill="#ffd1c4"/><path d="M21 21l22 22M43 21L21 43" ${S}/>`),
    groessen: R(`<rect x="6" y="22" width="52" height="20" rx="4" fill="#ffe08a" stroke="#2b3a67" stroke-width="3"/><path d="M16 22v8M24 22v12M32 22v8M40 22v12M48 22v8" ${S} stroke-width="3"/>`),
    form: R(`<path d="M20 8l14 24H6z" fill="#7fd1ff" stroke="#2b3a67" stroke-width="3" stroke-linejoin="round"/><rect x="34" y="32" width="22" height="22" rx="2" fill="#ffb199" stroke="#2b3a67" stroke-width="3"/><circle cx="20" cy="46" r="10" fill="#9be58f" stroke="#2b3a67" stroke-width="3"/>`),
    daten: R(`<rect x="8" y="36" width="12" height="20" fill="#7fd1ff" stroke="#2b3a67" stroke-width="3"/><rect x="26" y="20" width="12" height="36" fill="#f3b81f" stroke="#2b3a67" stroke-width="3"/><rect x="44" y="8" width="12" height="48" fill="#ff8fb1" stroke="#2b3a67" stroke-width="3"/>`),
    // Deutsch
    sprechen: R(`<path d="M10 14h44a4 4 0 0 1 4 4v22a4 4 0 0 1-4 4H30L18 56V44h-8a4 4 0 0 1-4-4V18a4 4 0 0 1 4-4z" fill="#fff" stroke="#2b3a67" stroke-width="3" stroke-linejoin="round"/><circle cx="22" cy="29" r="3" fill="#2b3a67"/><circle cx="32" cy="29" r="3" fill="#2b3a67"/><circle cx="42" cy="29" r="3" fill="#2b3a67"/>`),
    lesen: R(`<path d="M32 16q-12-6-24-2v36q12-4 24 2z" fill="#ffe9a6" stroke="#2b3a67" stroke-width="3" stroke-linejoin="round"/><path d="M32 16q12-6 24-2v36q-12-4-24 2z" fill="#fff" stroke="#2b3a67" stroke-width="3" stroke-linejoin="round"/><path d="M16 26q6-1 10 1M16 34q6-1 10 1M38 27q6-2 10-1M38 35q6-2 10-1" ${S} stroke-width="2.5"/>`),
    schreiben: R(`<path d="M44 8l12 12-28 28-16 4 4-16z" fill="#f3b81f" stroke="#2b3a67" stroke-width="3" stroke-linejoin="round"/><path d="M38 14l12 12" ${S} stroke-width="3"/><path d="M8 58h48" ${S} stroke-width="3"/>`),
    sprache: R(`<rect x="6" y="10" width="52" height="44" rx="8" fill="#fff" stroke="#2b3a67" stroke-width="3"/><path d="M16 42l8-22 8 22M19 35h10" ${S} stroke-width="3.5"/><path d="M38 20h12M38 28h12M38 36h8" ${S} stroke-width="3"/>`),
    // Bedienung
    mikro: R(`<rect x="24" y="6" width="16" height="30" rx="8" fill="#ff8fb1" stroke="#2b3a67" stroke-width="3"/><path d="M14 30q0 18 18 18t18-18M32 48v10M22 58h20" ${S} stroke-width="3"/>`),
    ton: R(`<path d="M8 24h12l16-12v40L20 40H8z" fill="#7fd1ff" stroke="#2b3a67" stroke-width="3" stroke-linejoin="round"/><path d="M44 22q8 10 0 20M50 14q14 18 0 36" ${S} stroke-width="3"/>`),
    stumm: R(`<path d="M8 24h12l16-12v40L20 40H8z" fill="#d6dde6" stroke="#2b3a67" stroke-width="3" stroke-linejoin="round"/><path d="M44 24l14 16M58 24L44 40" ${S} stroke-width="3"/>`),
    anker: R(`<circle cx="32" cy="12" r="6" ${S} stroke-width="3.5"/><path d="M32 18v36M22 28h20M10 40q4 14 22 14t22-14" ${S} stroke-width="3.5"/>`),
    insel: R(`<path d="M6 52q26-10 52 0" fill="#f3d58a" stroke="#2b3a67" stroke-width="3"/><path d="M32 46V18" ${S} stroke-width="3"/><path d="M32 18q-14-2-18 8M32 18q14-2 18 8M32 22q-8-6-16 0M32 22q8-6 16 0" fill="#7fd18f" stroke="#2b3a67" stroke-width="3" stroke-linejoin="round"/>`),
  };
  const svg = (id) => bilder[id] || "";
  const einsetzen = (el, id) => { el.innerHTML = svg(id); return el; };
  return { svg, einsetzen };
})();
