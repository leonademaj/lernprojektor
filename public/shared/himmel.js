// Sternenhimmel: Banner auf Start- und Themenseite, Vollbild nach Antippen (oder ★ Gelb auf der Startseite).
// Jede Geschichte, die ein Kind schafft, lässt Sterne eines Sternbilds aufleuchten. Noch fehlende Sterne zeigt der Himmel als
// blasse Umrisse, damit die Kinder sehen, was sie noch füllen können. Ist ein Sternbild voll, verbinden sich die Linien.
window.sternenhimmel = (() => {
  // Koordinaten je Sternbild in einem Kästchen (ca. 100 breit); pos = Platz im Himmel (Viewbox 160 x 90) und Maßstab.
  // praefix: Geschichten, deren Sterne zählen. Jeder gesammelte Stern (bis 3 je Folge) lässt einen Stern des Sternbilds leuchten.
  const STERNBILDER = [
    { id: "wagen", name: "Großer Wagen", praefix: "leuchtturm-s1", folgen: 3, thema: "Plus und Minus mit Fino und Mika",
      sterne: [[4, 38], [18, 28], [33, 24], [47, 22], [50, 44], [76, 48], [80, 24]], linien: [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 3]],
      pos: [6, 14, .38], wissen: "Der Große Wagen sieht aus wie ein Wagen mit Deichsel. Verlängere die hintere Wagenwand fünfmal nach oben, dann findest du den Polarstern." },
    { id: "kassiopeia", name: "Kassiopeia", praefix: "werkstattfest-s1", folgen: 3, thema: "Zahlenfolgen und Muster",
      sterne: [[5, 12], [27, 45], [50, 22], [73, 50], [95, 15]], linien: [[0, 1], [1, 2], [2, 3], [3, 4]],
      pos: [108, 10, .38], wissen: "Kassiopeia sieht aus wie ein großes W. Sie dreht sich mit dem ganzen Himmel um den Polarstern." },
    { id: "orion", name: "Orion", praefix: "waldmarkt-s1", folgen: 3, thema: "Geld und Größen",
      sterne: [[25, 8], [75, 10], [38, 36], [50, 38], [62, 40], [30, 70], [72, 68]], linien: [[0, 2], [1, 4], [2, 3], [3, 4], [2, 5], [4, 6]],
      pos: [62, 22, .36], wissen: "Im Orion stehen drei Sterne in einer Reihe, der Gürtel. Im Winter kannst du ihn abends gut sehen." },
    { id: "schwan", name: "Schwan", praefix: "flaschenpost-s1", folgen: 3, thema: "Deutsch mit Pip",
      sterne: [[50, 5], [50, 38], [50, 85], [15, 30], [85, 44]], linien: [[0, 1], [1, 2], [3, 1], [1, 4]],
      pos: [118, 38, .27], wissen: "Der Schwan fliegt mit ausgebreiteten Flügeln durch die Milchstraße. Man nennt ihn auch Kreuz des Nordens." },
    { id: "fuchs", name: "Fuchs", praefix: "fino", folgen: 2, thema: "Die Abenteuer von Fino",
      sterne: [[10, 44], [35, 26], [62, 36], [90, 18]], linien: [[0, 1], [1, 2], [2, 3]],
      pos: [12, 42, .38], wissen: "Den Fuchs gibt es wirklich am Himmel. Seine Sterne sind klein und schwach, genau wie bei Fino am Anfang." },
  ];
  const POLAR = { id: "polar", name: "Polarstern", wissen: "Der Polarstern zeigt immer nach Norden. Mit ihm finden Seefahrer den Weg, ganz wie das Licht von Mikas Leuchtturm." };

  const NS = "http://www.w3.org/2000/svg";
  const el = (tag, attrs = {}, eltern) => {
    const e = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    eltern?.append(e);
    return e;
  };
  const sternPfad = (r) => {
    const p = [];
    for (let i = 0; i < 10; i++) {
      const w = (Math.PI / 5) * i - Math.PI / 2, rr = i % 2 ? r * 0.45 : r;
      p.push(`${(Math.cos(w) * rr).toFixed(2)},${(Math.sin(w) * rr).toFixed(2)}`);
    }
    return `M${p.join("L")}Z`;
  };

  const lesen = (alle) => {
    const punkte = (praefix) => Object.entries(alle || {}).filter(([m]) => m === praefix || m.startsWith(praefix))
      .reduce((s, [, e]) => s + (window.sterneBuch?.stufe(e) ?? 0), 0);
    const gesamt = Object.values(alle || {}).reduce((s, e) => s + (window.sterneBuch?.stufe(e) ?? 0), 0);
    const bilder = STERNBILDER.map((b) => {
      // Ein gesammelter Stern lässt genau einen Stern des Sternbilds leuchten, Stern für Stern wächst die Figur.
      const n = b.sterne.length, p = punkte(b.praefix);
      return { ...b, punkte: p, max: n, leuchtet: Math.min(n, p) };
    });
    return { gesamt, polar: gesamt >= 1, bilder };
  };

  // ---------- Banner ----------
  const zeichne = (box, alle) => {
    if (!box) return;
    const { gesamt, polar, bilder } = lesen(alle);
    box.replaceChildren();
    box.classList.add("sternenhimmel");
    box.hidden = false;
    box.tabIndex = 0;
    box.setAttribute("role", "button");
    if (box._klick) box.removeEventListener("click", box._klick);
    box._klick = () => vollbild(alle);
    box.addEventListener("click", box._klick);
    const titel = document.createElement("p");
    titel.className = "himmel-titel";
    titel.textContent = gesamt ? `Dein Sternenhimmel · ${gesamt} ${gesamt === 1 ? "Stern" : "Sterne"}` : "Dein Sternenhimmel · noch dunkel";
    const hilfe = document.createElement("p");
    hilfe.className = "himmel-hilfe";
    hilfe.textContent = "Antippen oder ★ Gelb";
    const feld = document.createElement("div");
    feld.className = "himmel-feld";
    feld.setAttribute("aria-hidden", "true");
    // Banner zeigt die verdienten Sterne an den Plätzen ihrer Sternbilder, in klein
    const svg = el("svg", { viewBox: "0 0 160 18", preserveAspectRatio: "xMidYMid slice" }, feld);   // Himmel auf halbe Höhe gestaucht
    if (polar) { const p = el("path", { d: sternPfad(2.4), transform: "translate(80 3)", class: "an" }, svg); }
    for (const b of bilder) {
      const [x, y, s] = b.pos;
      b.sterne.forEach(([sx, sy], i) => {
        el("path", { d: sternPfad(i < b.leuchtet ? 2.1 : 1.5), transform: `translate(${x + sx * s} ${(y + sy * s) * 0.25 - 0.5})`, class: i < b.leuchtet ? "an" : "aus" }, svg);
      });
    }
    box.append(feld, titel, hilfe);
  };

  // ---------- Vollbild ----------
  let overlay = null, aktuell = null;
  const gesehen = () => { try { return JSON.parse(localStorage.getItem("lern:himmel-gesehen") || "{}"); } catch { return {}; } };
  const merken = (obj) => { try { localStorage.setItem("lern:himmel-gesehen", JSON.stringify(obj)); } catch {} };
  const klang = (n) => {
    try {
      const ctx = new (window.AudioContext || window.webkitAudioContext)();
      for (let i = 0; i < Math.min(n, 4); i++) {
        const o = ctx.createOscillator(), g = ctx.createGain();
        o.type = "sine"; o.frequency.value = [784, 988, 1175, 1568][i];
        g.gain.setValueAtTime(0.0001, ctx.currentTime + i * 0.25);
        g.gain.exponentialRampToValueAtTime(0.12, ctx.currentTime + i * 0.25 + 0.03);
        g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + i * 0.25 + 0.7);
        o.connect(g).connect(ctx.destination); o.start(ctx.currentTime + i * 0.25); o.stop(ctx.currentTime + i * 0.25 + 0.8);
      }
    } catch {}
  };

  function vollbild(alle) {
    if (overlay) return;
    const daten = lesen(alle);
    const alt = gesehen();
    const neueStrerne = { polar: alt.polar ?? 0 };
    const auswahl = [{ ...POLAR, polarstern: true, leuchtet: daten.polar ? 1 : 0, sterne: [[0, 0]], max: 1, punkte: daten.polar ? 1 : 0 }, ...daten.bilder];
    aktuell = Math.max(0, auswahl.findIndex((b) => b.leuchtet < (b.sterne?.length ?? 1) && b.leuchtet > 0));
    if (aktuell < 0 || (auswahl[aktuell].leuchtet === 0 && !daten.polar)) aktuell = 0;
    if (auswahl.every((b) => b.leuchtet >= b.sterne.length)) aktuell = auswahl.length - 1;
    overlay = document.createElement("div");
    overlay.className = "himmel-voll";
    overlay.setAttribute("role", "dialog");
    overlay.setAttribute("aria-label", "Sternenhimmel");
    overlay.innerHTML = '<svg viewBox="0 0 160 90" preserveAspectRatio="xMidYMid slice"></svg><div class="himmel-unten"><div class="himmel-info"><h2></h2><p class="zaehler"></p><p class="text"></p></div>' +
      '<div class="himmel-knoepfe"><button type="button" data-a="zurueck">▲ 1 · Zurück</button><button type="button" data-a="weiter">■ 2 · Weiter</button><button type="button" data-a="zu">5 · Weiß · Schließen</button></div></div>';
    const svg = overlay.querySelector("svg");
    const defs = el("defs", {}, svg);
    const grad = el("linearGradient", { id: "hg", x1: 0, y1: 0, x2: 0, y2: 1 }, defs);
    el("stop", { offset: "0", "stop-color": "#0b1138" }, grad); el("stop", { offset: ".7", "stop-color": "#262a68" }, grad); el("stop", { offset: "1", "stop-color": "#4a3f84" }, grad);
    const mw = el("linearGradient", { id: "mw", x1: 0, y1: 0, x2: 1, y2: 1 }, defs);
    el("stop", { offset: "0", "stop-color": "#fff", "stop-opacity": "0" }, mw); el("stop", { offset: ".5", "stop-color": "#cfd6ff", "stop-opacity": ".14" }, mw); el("stop", { offset: "1", "stop-color": "#fff", "stop-opacity": "0" }, mw);
    el("rect", { width: 160, height: 90, fill: "url(#hg)" }, svg);
    el("rect", { x: -20, y: 30, width: 200, height: 22, fill: "url(#mw)", transform: "rotate(-24 80 45)" }, svg);
    for (let i = 0; i < 110; i++) {
      const x = ((i * 0.6180339) % 1) * 160, y = ((i * 0.3819660 * 5.3 + 0.2) % 1) * 90;
      el("circle", { cx: x.toFixed(1), cy: y.toFixed(1), r: (0.18 + (i % 4) * 0.08).toFixed(2), class: "hint", style: `animation-delay:${((i * 0.41) % 4).toFixed(1)}s` }, svg);
    }
    const gruppen = auswahl.map((b, idx) => {
      const g = el("g", { class: "sb" }, svg);
      const [x, y, s] = b.polarstern ? [80, 9, 0.5] : b.pos;
      g.setAttribute("transform", `translate(${x} ${y}) scale(${s})`);
      const voll = b.leuchtet >= b.sterne.length;
      (b.linien || []).forEach(([a, c]) => {
        const lit = a < b.leuchtet && c < b.leuchtet;
        el("line", { x1: b.sterne[a][0], y1: b.sterne[a][1], x2: b.sterne[c][0], y2: b.sterne[c][1], class: voll ? "linie voll" : lit ? "linie halb" : "linie leer" }, g);
      });
      const gesehenAnzahl = idx === 0 ? (alt.polar ?? 0) : (alt[b.id] ?? 0);
      b.sterne.forEach(([sx, sy], i) => {
        const an = i < b.leuchtet;
        const neu = an && i >= gesehenAnzahl;
        const halter = el("g", { transform: `translate(${sx} ${sy})` }, g);
        el("path", { d: sternPfad(b.polarstern ? 9 : 7), class: `stern ${an ? "an" : "aus"}${neu ? " neu" : ""}`,
          style: neu ? `animation-delay:${(0.4 + i * 0.35).toFixed(2)}s` : "" }, halter);
      });
      const label = el("text", { x: b.polarstern ? 0 : 50, y: b.polarstern ? 22 : Math.max(...b.sterne.map((q) => q[1])) + 18, class: "name", "text-anchor": "middle" }, g);
      label.textContent = b.leuchtet ? b.name : "?";
      g.addEventListener("click", () => { aktuell = idx; zeige(); });
      return g;
    });
    const info = overlay.querySelector(".himmel-info");
    function zeige() {
      const b = auswahl[aktuell], n = b.sterne.length, voll = b.leuchtet >= n;
      gruppen.forEach((g, i) => g.classList.toggle("gewaehlt", i === aktuell));
      info.querySelector("h2").textContent = b.leuchtet || b.polarstern ? b.name : "Ein neues Sternbild wartet";
      info.querySelector(".zaehler").textContent = b.polarstern ? (b.leuchtet ? "Dein erster Stern!" : "Noch dunkel") : `${b.leuchtet} von ${n} Sternen`;
      info.querySelector(".text").textContent = voll ? b.wissen
        : b.polarstern ? "Schaffe deine erste Geschichte, dann leuchtet der Polarstern auf."
        : `Spiele ${b.thema}, dann leuchten hier neue Sterne auf. Für den dritten Stern jeder Folge gibt es Sonderaufgaben.`;
    }
    const aenderung = daten.bilder.some((b) => b.leuchtet > (alt[b.id] ?? 0)) || (daten.polar && !(alt.polar));
    document.body.append(overlay);
    zeige();
    const schliessen = () => { overlay?.remove(); overlay = null; document.removeEventListener("keydown", taste, true); };
    const taste = (e) => {
      if (/^[1-5]$/.test(e.key)) { e.preventDefault(); e.stopImmediatePropagation(); if (!e.repeat) bedienen(Number(e.key)); }
      else if (e.key === "Escape") { e.preventDefault(); schliessen(); }
    };
    document.addEventListener("keydown", taste, true);
    overlay.addEventListener("click", (e) => {
      const a = e.target.closest?.("button")?.dataset.a;
      if (a === "zurueck") bedienen(1); else if (a === "weiter") bedienen(2); else if (a === "zu") bedienen(5);
    });
    const bedienenImpl = (n) => {
      if (n === 1) { aktuell = (aktuell + auswahl.length - 1) % auswahl.length; zeige(); }
      else if (n === 2) { aktuell = (aktuell + 1) % auswahl.length; zeige(); }
      else if (n === 5) schliessen();
      return true;
    };
    overlay.bedienen = bedienenImpl;
    if (aenderung) {
      const neu = daten.bilder.reduce((s, b) => s + Math.max(0, b.leuchtet - (alt[b.id] ?? 0)), 0) + (daten.polar && !alt.polar ? 1 : 0);
      klang(neu);
    }
    merken({ polar: daten.polar ? 1 : 0, ...Object.fromEntries(daten.bilder.map((b) => [b.id, b.leuchtet])) });
  }
  const bedienen = (n) => (overlay?.bedienen ? overlay.bedienen(n) : false);
  return { zeichne, vollbild, bedienen, get offen() { return Boolean(overlay); } };
})();
