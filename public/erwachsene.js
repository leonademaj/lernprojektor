const namen = { mika: "Mika", fino: "Fino", muster: "Nora", einstieg: "Mika Einstieg", test: "Schnelltest" };
fetch("/katalog.json", { cache: "no-store" }).then(r => r.json()).then(k => { for (const g of k.geschichten) namen[g.id] ??= g.titel; namen.mathe2 = "Mathe 2. Klasse"; }).catch(() => {});
const zelle = (zeile, text) => zeile.insertCell().textContent = text;

function runden(eintraege) {
  const alle = new Map();
  for (const e of eintraege) {
    if (!alle.has(e.runde)) alle.set(e.runde, { beginn: e.zeit, modul: e.modul, antworten: [], wiederholt: 0, uebersprungen: 0, ende: "offen" });
    const r = alle.get(e.runde);
    if (e.ereignis === "antwort") r.antworten.push(e);
    else if (e.ereignis === "wiederholt") r.wiederholt++;
    else if (e.ereignis === "uebersprungen") r.uebersprungen++;
    else if (e.ereignis === "ende") r.ende = "geschafft";
    else if (e.ereignis === "abbruch") r.ende = "abgebrochen";
  }
  return [...alle.values()].reverse();
}

async function zeigeProtokoll() {
  const eintraege = await lern.eintraege();
  const tabelle = document.querySelector("#runden");
  tabelle.replaceChildren();
  for (const r of runden(eintraege)) {
    const erste = r.antworten.filter(a => a.versuch === 1);
    const zeiten = erste.map(a => a.sekunden).filter(Number.isFinite);
    const zeile = tabelle.insertRow();
    for (const wert of [
      new Date(r.beginn).toLocaleString("de-DE", { dateStyle: "short", timeStyle: "short" }),
      namen[r.modul] ?? r.modul,
      new Set(r.antworten.map(a => a.aufgabe)).size,
      erste.filter(a => a.richtig).length,
      erste.filter(a => !a.richtig).length,
      r.antworten.filter(a => a.versuch === 2 && !a.richtig).length,
      r.wiederholt,
      r.uebersprungen,
      zeiten.length ? (zeiten.reduce((a, b) => a + b, 0) / zeiten.length).toFixed(1).replace(".", ",") : "–",
      r.ende,
    ]) zelle(zeile, wert);
  }
  const spalten = ["zeit", "runde", "modul", "ereignis", "aufgabe", "versuch", "richtig", "sekunden", "eingabe"];
  const csv = [spalten.join(";"), ...eintraege.map(e => spalten.map(s => e[s] ?? "").join(";"))].join("\n");
  const link = document.querySelector("#csv");
  URL.revokeObjectURL(link.href);
  link.href = URL.createObjectURL(new Blob(["﻿" + csv], { type: "text/csv" }));
}

let karte = null;

async function zeigeKarten(aufliegend) {
  karte = aufliegend;
  const zuordnungen = await fetch("/api/karten", { cache: "no-store" }).then(a => a.json()).catch(() => ({}));
  document.querySelector("#karten").hidden = false;
  const name = zuordnungen[karte?.uid];
  document.querySelector("#karte").textContent = !karte
    ? "Lege eine Karte auf den Leser, um sie zuzuordnen."
    : `Karte ${karte.uid} · ${name ? "startet " + namen[name] : "noch nicht zugeordnet"}`;
  for (const taste of document.querySelectorAll("#zuordnen button")) {
    taste.disabled = !karte;
    taste.setAttribute("aria-pressed", String(Boolean(karte) && taste.dataset.modul === name));
  }
  document.querySelector("#kartenliste").textContent = Object.entries(zuordnungen)
    .map(([uid, modul]) => `${uid}: ${namen[modul] ?? modul}`).join(" · ") || "Noch keine Karte zugeordnet.";
}

document.querySelector("#zuordnen").addEventListener("click", async (ereignis) => {
  const modul = ereignis.target.dataset.modul;
  if (modul === undefined || !karte) return;
  const antwort = await fetch("/api/karte", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ uid: karte.uid, modul: modul || null }) }).catch(() => null);
  await zeigeKarten(karte);
  if (!antwort?.ok) document.querySelector("#karte").textContent = "Nicht gespeichert. Liegt die Karte noch auf?";
});

const laut = document.querySelector("#laut");
const zeigeLaut = () => document.querySelector("#laut-wert").textContent = laut.value + " %";
laut.addEventListener("input", zeigeLaut);
laut.addEventListener("change", () => lern.merkeLautstaerke(Number(laut.value)));
const startwert = window.projektorLokal
  ? fetch("/api/status", { cache: "no-store" }).then(a => a.json()).then(s => s.lautstaerke).catch(() => 100)
  : Promise.resolve(lern.leseLautstaerke());
startwert.then(wert => { laut.value = wert; zeigeLaut(); });

// Spielmodus (nur auf dem Pi): Tasten oder Mikrofon, Push-to-talk
async function ladeModus() {
  if (!window.projektorLokal) return;
  const s = await fetch("/api/status", { cache: "no-store" }).then(a => a.json()).catch(() => null);
  if (!s) return;
  document.querySelector("#spielmodus").hidden = false;
  for (const name of ["eingabe", "sprechen"]) {
    const feld = document.querySelector("#" + name);
    feld.value = s[name];
    feld.addEventListener("change", async () => {
      await fetch("/api/einstellungen", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ [name]: feld.value }) }).catch(() => {});
      zeigeModusHinweis();
    });
  }
  const zeigeModusHinweis = () => {
    const mikro = document.querySelector("#eingabe").value === "mikro";
    const taste = document.querySelector("#sprechen").value === "taste";
    document.querySelector("#modus-hinweis").textContent = !mikro ? "Weiß öffnet das Menü. Das Mikrofon bleibt aus."
      : (taste ? "Weiß drücken, dann 15 Sekunden sprechen; nach einer erkannten Antwort schaltet das Mikrofon ab. Das Menü öffnet man mit dem Wort „Menü“. " : "Weiß öffnet das Menü. ")
        + (s.sprache ? "" : "Achtung: Die Spracherkennung ist nicht installiert (install.sh --sprache).");
  };
  zeigeModusHinweis();
}

async function zeigeGeraet() {
  const werte = {};
  const stand = await fetch("/version.txt", { cache: "no-store" }).then(a => a.ok ? a.text() : "").catch(() => "");
  werte.Stand = stand.trim() || "unbekannt";
  if (window.projektorLokal) {
    const s = await fetch("/api/status", { cache: "no-store" }).then(a => a.json()).catch(() => null);
    werte.Dienst = s ? "läuft" : "nicht erreichbar";
    if (s) {
      werte.Tasten = `${{ ready: "bereit", unavailable: "kein Pi 5", error: "Fehler (siehe diagnose.sh)" }[s.gpio] ?? s.gpio}${s.lastButton ? ` · zuletzt ${s.lastButton}` : ""}`;
      werte.Kartenleser = (s.leser ? s.leser + " · " : "") + ({ ready: "bereit", waiting: "nicht gefunden", disabled: "nicht eingerichtet (install.sh --nfc)",
        error: "Fehler (siehe diagnose.sh)", unsupported: "Karte wird nicht unterstützt" }[s.reader] ?? s.reader);
      werte.Karte = s.card ? s.card.uid : "keine aufgelegt";
      werte.Sprachantworten = !s.sprache ? "nicht installiert"
        : s.mikrofonFehler ? "Mikrofon liefert keinen Ton" : s.hoert ? "hört gerade zu" : "bereit";
      await zeigeKarten(s.card);
    }
  } else werte.Umgebung = "Vorschau im Browser (Gerätewerte nur auf dem Pi)";
  document.querySelector("#geraet").replaceChildren(...Object.entries(werte).flatMap(([name, wert]) => {
    const dt = document.createElement("dt");
    const dd = document.createElement("dd");
    dt.textContent = name;
    dd.textContent = wert;
    return [dt, dd];
  }));
}

document.querySelector("#loeschen").addEventListener("click", async () => {
  if (!confirm("Alle Beobachtungen auf diesem Gerät löschen?")) return;
  await lern.loeschen();
  zeigeProtokoll();
});
zeigeProtokoll();
ladeModus();
zeigeGeraet();
if (window.projektorLokal) setInterval(zeigeGeraet, 2000);
