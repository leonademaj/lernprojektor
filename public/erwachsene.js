const namen = { mika: "Mika", fino: "Fino", muster: "Nora", einstieg: "Mika Einstieg" };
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

async function zeigeGeraet() {
  const werte = {};
  const stand = await fetch("/version.txt", { cache: "no-store" }).then(a => a.ok ? a.text() : "").catch(() => "");
  werte.Stand = stand.trim() || "unbekannt";
  if (window.projektorLokal) {
    const s = await fetch("/api/status", { cache: "no-store" }).then(a => a.json()).catch(() => null);
    werte.Dienst = s ? "läuft" : "nicht erreichbar";
    if (s) {
      werte.Tasten = `${s.gpio}${s.lastButton ? ` · zuletzt ${s.lastButton}` : ""}`;
      werte.Kartenleser = s.reader;
      werte.Karte = s.card ? s.card.uid : "keine aufgelegt";
      werte.Sprachantworten = !s.sprache ? "nicht installiert"
        : s.mikrofonFehler ? "Mikrofon liefert keinen Ton" : s.hoert ? "hört gerade zu" : "bereit";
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
zeigeGeraet();
if (window.projektorLokal) setInterval(zeigeGeraet, 2000);
