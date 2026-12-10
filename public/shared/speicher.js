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
    eintraege: () => window.projektorLokal ? hole("/api/protokoll", []) : Promise.resolve(lesen("lern:protokoll", [])),
    loeschen: () => window.projektorLokal ? sende("/api/protokoll", { loeschen: true })
      : Promise.resolve(schreiben("lern:protokoll", [])),
  };
})();
