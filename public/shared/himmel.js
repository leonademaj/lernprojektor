// Sternenhimmel: jeder verdiente Stern leuchtet an einem festen Platz im Nachthimmel. Plätze sind aus der Nummer berechnet,
// damit bereits verdiente Sterne nie wandern und der neueste Stern groß aufleuchtet.
window.sternenhimmel = (() => {
  const platz = (i) => {
    // Goldener-Schnitt-Streuung: gleichmäßig verteilt, ohne Zufall
    const x = ((i * 0.618034 + 0.07) % 1) * 94 + 3;
    const y = ((i * 0.381966 * 3.7 + 0.13) % 1) * 70 + 8;
    return [x, y];
  };
  const zeichne = (el, anzahl) => {
    if (!el) return;
    el.replaceChildren();
    el.classList.add("sternenhimmel");
    const n = Math.min(Math.max(anzahl | 0, 0), 120);
    const titel = document.createElement("p");
    titel.className = "himmel-titel";
    titel.textContent = `Dein Sternenhimmel · ${anzahl} ${anzahl === 1 ? "Stern" : "Sterne"}`;
    const feld = document.createElement("div");
    feld.className = "himmel-feld";
    feld.setAttribute("aria-hidden", "true");
    for (let i = 0; i < n; i++) {
      const [x, y] = platz(i);
      const s = document.createElement("span");
      s.textContent = i % 5 === 4 ? "✦" : "★";
      s.style.cssText = `left:${x}%;top:${y}%;--g:${(1.2 + (i % 7) * 0.22).toFixed(2)}rem;--d:${((i * 0.37) % 3).toFixed(2)}s`;
      if (i === n - 1) s.className = "neu";
      feld.append(s);
    }
    el.append(titel, feld);
  };
  return { zeichne };
})();
