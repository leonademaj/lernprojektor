// Spielstand und Beobachtungsprotokoll. Auf dem Pi liegen beide als Datei beim lokalen Dienst
// (übersteht auch das Ausschalten), in der Vorschau im Browser. Es werden keine Namen erfasst.
window.lern = (() => {
  // Lautstärke für alle Ansagen; Erwachsene stellen sie auf der Erwachsenenseite ein.
  let laut = 100;
  let ton = null;
  const abspielen = HTMLMediaElement.prototype.play;
  HTMLMediaElement.prototype.play = function () {
    ton = this;
    this.volume = laut / 100;
    return abspielen.call(this);
  };
  const setzeLautstaerke = (wert) => {
    if (!(wert >= 10 && wert <= 100)) return;
    laut = wert;
    if (ton) ton.volume = laut / 100;
  };
  let modul = "";
  let runde = "";
  const lesen = (schluessel, leer) => {
    try { return JSON.parse(localStorage.getItem(schluessel)) ?? leer; } catch { return leer; }
  };
  const schreiben = (schluessel, wert) => {
    try { localStorage.setItem(schluessel, JSON.stringify(wert)); } catch { /* optional */ }
  };
  const sende = (url, daten) => fetch(url, {
    method: "POST", keepalive: true,
    headers: { "Content-Type": "application/json" }, body: JSON.stringify(daten),
  }).catch(() => {});
  const hole = async (url, leer) => {
    try {
      const antwort = await fetch(url, { cache: "no-store", signal: AbortSignal.timeout(2000) });
      return antwort.ok ? await antwort.json() : leer;
    } catch { return leer; }
  };

  if (window.projektorLokal) hole("/api/status", null).then((daten) => setzeLautstaerke(daten?.lautstaerke));
  else setzeLautstaerke(lesen("lern:lautstaerke", 100));

  return {
    lautstaerke: setzeLautstaerke,
    merkeLautstaerke(wert) {
      setzeLautstaerke(wert);
      if (window.projektorLokal) sende("/api/einstellungen", { lautstaerke: wert });
      else schreiben("lern:lautstaerke", wert);
    },
    leseLautstaerke: () => laut,
    neueRunde(name) {
      modul = name;
      runde = Math.random().toString(36).slice(2, 8);
    },
    protokoll(ereignis, daten = {}) {
      if (!runde) return;
      const eintrag = { ...daten, modul, runde, ereignis };
      if (window.projektorLokal) sende("/api/protokoll", eintrag);
      else schreiben("lern:protokoll",
        [...lesen("lern:protokoll", []), { zeit: new Date().toISOString(), ...eintrag }].slice(-2000));
    },
    async stand(name) {
      const alle = window.projektorLokal ? await hole("/api/stand", {}) : lesen("lern:stand", {});
      const stand = alle[name];
      // Nach einem Tag beginnt das Abenteuer wieder vorn.
      return stand && Date.now() - stand.zeit < 864e5 ? stand : null;
    },
    merke(name, stand) {
      if (stand) stand = { ...stand, zeit: Date.now() };
      if (window.projektorLokal) {
        sende("/api/stand", { modul: name, stand });
        return;
      }
      const alle = lesen("lern:stand", {});
      if (stand) alle[name] = stand;
      else delete alle[name];
      schreiben("lern:stand", alle);
    },
    // Sternenbuch: bleibt dauerhaft, zählt den besten Durchlauf je Geschichte.
    // modell 2 (Leuchtturm): Durchspielen gibt zwei Sterne, den dritten gibt die Sonderrunde (sonderMerken).
    sterneMerken(name, sterne, von, modell) {
      if (!(von >= 1 && sterne >= 0)) return Promise.resolve();
      sterne = Math.min(sterne, von);
      if (window.projektorLokal) return sende("/api/sterne", modell ? { modul: name, sterne, von, modell } : { modul: name, sterne, von });
      const alle = lesen("lern:sterne", {});
      const alt = alle[name] || {};
      alle[name] = { beste: alt.von === von ? Math.max(sterne, alt.beste || 0) : sterne, von, mal: (alt.mal || 0) + 1,
        ...(modell ? { modell, ...(alt.sonder ? { sonder: true } : {}) } : {}) };
      schreiben("lern:sterne", alle);
      return Promise.resolve();
    },
    sonderMerken(name) {
      if (window.projektorLokal) return sende("/api/sterne", { modul: name, sonder: true });
      const alle = lesen("lern:sterne", {});
      alle[name] = { beste: 0, von: 1, ...(alle[name] || {}), modell: 2, sonder: true };
      schreiben("lern:sterne", alle);
      return Promise.resolve();
    },
    sterneLesen: () => window.projektorLokal ? hole("/api/sterne", {}) : Promise.resolve(lesen("lern:sterne", {})),
    eintraege: () => window.projektorLokal ? hole("/api/protokoll", []) : Promise.resolve(lesen("lern:protokoll", [])),
    loeschen: () => window.projektorLokal ? sende("/api/protokoll", { loeschen: true })
      : Promise.resolve(schreiben("lern:protokoll", [])),
  };
})();

// Sternenbuch: je Geschichte bis zu drei Sterne nach dem besten Durchlauf, dazu ein Sternenhimmel als Summe.
// 1 Stern = geschafft, 2 Sterne = fast alles gleich richtig, 3 Sterne = (fast) alles gleich richtig.
window.sterneBuch = (() => {
  const stufe = (e) => {
    if (!e || !(e.von >= 1)) return 0;
    if (e.modell === 2) return e.sonder ? 3 : 2;
    const anteil = e.beste / e.von;
    return anteil >= 0.9 ? 3 : anteil >= 0.6 ? 2 : 1;
  };
  const zeile = (e) => { const n = stufe(e); return "★".repeat(n) + "☆".repeat(3 - n); };
  const himmel = (alle) => Object.values(alle || {}).reduce((s, e) => s + stufe(e), 0);
  // Sichtbare Sternenbühne fürs Folgenende: drei große Sterne, die nacheinander aufleuchten; bei drei Sternen Sternschnuppen.
  const buehne = (n, davor, nochmal, feier, hinweisText) => {
    document.querySelector(".sternenbuehne")?.remove();
    const b = document.createElement("div");
    b.className = "sternenbuehne" + (n >= 3 ? " alle" : "");
    b.setAttribute("role", "img");
    b.setAttribute("aria-label", `${n} von 3 Sternen`);
    for (let i = 1; i <= 3; i++) {
      const s = document.createElement("span");
      s.className = "stern " + (i <= n ? "an" : "aus");
      s.style.setProperty("--i", i);
      s.textContent = i <= n ? "★" : "☆";
      b.append(s);
    }
    if (n >= 3) for (let i = 0; i < 5; i++) {
      const s = document.createElement("span");
      s.className = "schnuppe";
      s.style.setProperty("--i", i);
      s.textContent = "✦";
      b.append(s);
    }
    if (nochmal && n < 3) {
      const t = document.createElement("p");
      t.className = "sternhinweis";
      t.textContent = n === 0 ? "" : (hinweisText || "Mit 4 · ★ Gelb noch einmal spielen: Für den dritten Stern!");
      b.append(t);
    }
    if (feier && n >= 1) {
      b.classList.add("feier");
      // Funkeln rund um die verdienten Sterne, bei drei Sternen zusätzlich ein Sternenregen über der Bühne
      for (let i = 1; i <= n; i++) for (let k = 0; k < 4; k++) {
        const f = document.createElement("span");
        f.className = "funke";
        f.style.cssText = `--i:${i};--k:${k};left:${((i - 0.5) / 3) * 100 + (k % 2 ? 7 : -7)}%;top:${k < 2 ? 8 : 78}%`;
        f.textContent = "✦";
        b.append(f);
      }
      if (n >= 3 && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
        const farben = ["#f3b81f", "#ffe27a", "#ff8fb1", "#7fd1ff", "#9be58f"];
        for (let i = 0; i < 28; i++) {
          const r = document.createElement("span");
          r.className = "regen";
          r.textContent = i % 3 === 0 ? "✦" : "★";
          r.style.cssText = `left:${Math.round(Math.random() * 100)}vw;color:${farben[i % farben.length]};animation-delay:${(1.2 + Math.random() * 2.2).toFixed(2)}s;font-size:${(1.6 + Math.random() * 2.4).toFixed(1)}vmin`;
          b.append(r);
        }
      }
    }
    davor.before(b);
    return b;
  };
  return { stufe, zeile, himmel, buehne };
})();
