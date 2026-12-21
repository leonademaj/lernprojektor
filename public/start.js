const statusText = document.querySelector("#status");
let wechsel = false;

function oeffne(url) {
  if (wechsel) return;
  wechsel = true;
  location.replace(url);
}

// Lernkarten direkt am Gerät zuordnen: Karte auflegen, Farbtaste drücken. Nur auf dem Pi.
let aufliegend = null;     // {platz, uid}: Leser 1 = Fach-Figur, Leser 2 = Story-Figur
let zuordnung = null;      // Kennung der Karte, für die die Auswahl offen ist
let zuordnungPlatz = 1;
let programme = [];
let FAECHER = [["zahlen", "Zählen und Zahlenfolgen"], ["plusminus", "Plus und Minus"], ["einmaleins", "Einmaleins"]];
fetch("/katalog.json", { cache: "no-store" }).then(a => a.json()).then(k => {
  programme = k.programme.slice(0, 4);
  // Themen-Figur: jedes Themengebiet, in dem es Geschichten gibt (Mathe und Deutsch), höchstens vier Tasten.
  const mitGeschichten = new Set(k.geschichten.map(g => g.thema));
  const themen = k.programme.flatMap(p => p.themengebiete).filter(t => mitGeschichten.has(t.id)).map(t => [t.id, t.titel]);
  if (themen.length) FAECHER = themen;
}).catch(() => {});

// Tasten 1 bis 4 bei der Zuordnung: Leser 1 (Themen-Figur) wählt ein Themengebiet, Leser 2 (Story-Figur) das Programm, zum Beispiel Mathe 2. Klasse.
function auswahl() {
  if (zuordnungPlatz === 2) return programme.map(p => ["programm:" + p.id, (p.hauptfigur ? p.hauptfigur + " · " : "") + (p.kurz || p.titel)]);
  const alle = FAECHER.map(([id, titel]) => ["thema:" + id, titel]);
  if (alle.length <= 4) return alle;
  // Mehr als vier Themengebiete: Taste 4 blättert weiter, die Tasten 1 bis 3 wählen.
  const seite = themenSeite % Math.ceil(alle.length / 3);
  return [...alle.slice(seite * 3, seite * 3 + 3), ["weiter", "weitere Themengebiete ▸"]];
}
let themenSeite = 0;
let gespeichert = null;    // Kennung, die gerade gespeichert wurde
const tafel = document.createElement("div");
tafel.id = "zuordnung";
tafel.hidden = true;
document.querySelector("main").prepend(tafel);

function zeigeZuordnung(text) {
  tafel.hidden = !text;
  tafel.textContent = text;
}

function schliesseZuordnung() {
  zuordnung = null;
  zeigeZuordnung("");
}

function oeffneZuordnung() {
  if (zuordnung !== aufliegend.uid) themenSeite = 0;
  zuordnung = aufliegend.uid;
  zuordnungPlatz = aufliegend.platz;
  const symbole = ["▲ 1 Grün", "■ 2 Orange", "● 3 Rot", "★ 4 Gelb"];
  const zeilen = auswahl().map(([, titel], i) => `${symbole[i]} = ${titel}`);
  zeigeZuordnung((aufliegend.neu ? "Neue " : "") + (zuordnungPlatz === 2 ? "Story-Figur (Leser 2)" : "Themen-Figur (Leser 1)") +
    "\n" + (zeilen.join("\n") || "Keine Geschichten vorhanden") + "\n5 Weiß = abbrechen");
}

async function speichereKarte(modul) {
  const uid = zuordnung;
  zuordnung = null;
  const antwort = await fetch("/api/karte", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ uid, modul, platz: zuordnungPlatz }) }).catch(() => null);
  gespeichert = uid;
  zeigeZuordnung(!antwort?.ok ? "Nicht gespeichert. Bitte die Karte neu auflegen."
    : "✓ Gespeichert. Karte abnehmen und wieder auflegen.");
}

function pruefeKarte(karte) {
  if (!window.projektorLokal) return;
  const offen = karte?.offen?.[0];
  aufliegend = !karte ? null : offen ? { ...offen, neu: true } : { platz: karte.uids[0] ? 1 : 2, uid: karte.uids[0] ?? karte.uids[1] };
  if (!karte) {
    gespeichert = null;
    schliesseZuordnung();
  } else if (offen && zuordnung !== offen.uid && gespeichert !== offen.uid) {
    oeffneZuordnung();
  }
}

// Einstellungen am Gerät, nur mit den Tasten bedienbar: Dreieck hoch, Kreis runter, Viereck ändern, Stern wählen, Weiß zurück.
const werte = { eingabe: "tasten", sprechen: "taste", lautstaerke: 100, untertitel: "aus" };
const modusKnopf = document.querySelector("#modus-knopf");
const panel = document.createElement("section");
panel.id = "einstellungen";
panel.hidden = true;
panel.setAttribute("aria-label", "Einstellungen");
document.body.append(panel);
let einstellungenOffen = false;
let zeile = 0;

const ZEILEN = [
  { name: "Antworten mit", text: () => werte.eingabe === "mikro" ? "Mikrofon" : "Tasten",
    aendern: () => speichere({ eingabe: werte.eingabe === "mikro" ? "tasten" : "mikro" }) },
  { name: "Mikrofon hört zu", text: () => werte.sprechen === "taste" ? "nach Druck auf Weiß, 15 Sekunden" : "immer bei offener Aufgabe",
    aendern: () => speichere({ sprechen: werte.sprechen === "taste" ? "dauer" : "taste" }) },
  { name: "Untertitel", text: () => werte.untertitel === "an" ? "an: Texte im Bild" : "aus",
    aendern: () => speichere({ untertitel: werte.untertitel === "an" ? "aus" : "an" }) },
  { name: "Lautstärke", text: () => werte.lautstaerke + " %",
    aendern: () => speichere({ lautstaerke: werte.lautstaerke >= 100 ? 20 : werte.lautstaerke + 20 }) },
  { name: "Zurück", text: () => "zum Startbildschirm", aendern: () => schliesseEinstellungen() },
];

async function speichere(aenderung) {
  Object.assign(werte, aenderung);
  zeigeEinstellungen();
  await fetch("/api/einstellungen", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(aenderung) }).catch(() => {});
}

function hinweis() {
  const mikro = werte.eingabe === "mikro";
  if (!mikro) return "Weiß öffnet im Spiel das Menü. Das Mikrofon bleibt aus.";
  return werte.sprechen === "taste"
    ? "Bei einer Aufgabe: Weiß drücken, dann bis zu 15 Sekunden sprechen. Nach einer erkannten Antwort schaltet das Mikrofon ab. Das Menü öffnet man mit dem Wort „Menü“."
    : "Das Mikrofon hört bei jeder offenen Aufgabe zu. Weiß öffnet das Menü.";
}

function zeigeEinstellungen() {
  modusKnopf.textContent = "2 · ■ Orange · Einstellungen (" + (werte.eingabe === "mikro" ? "Mikrofon" : "Tasten") + ")";
  panel.replaceChildren();
  const titel = document.createElement("h2");
  titel.textContent = "Einstellungen";
  const liste = document.createElement("ol");
  ZEILEN.forEach((z, index) => {
    const eintrag = document.createElement("li");
    eintrag.className = index === zeile ? "aktiv" : "";
    const name = document.createElement("span");
    name.textContent = z.name;
    const wert = document.createElement("strong");
    wert.textContent = z.text();
    eintrag.append(name, wert);
    eintrag.addEventListener("click", () => { zeile = index; z.aendern(); zeigeEinstellungen(); });
    liste.append(eintrag);
  });
  const hilfe = document.createElement("p");
  hilfe.className = "hilfe";
  hilfe.textContent = hinweis();
  const tasten = document.createElement("p");
  tasten.className = "tasten";
  tasten.textContent = "▲ 1 Grün hoch  ·  ● 3 Rot runter  ·  ■ 2 Orange ändern  ·  ★ 4 Gelb wählen  ·  5 Weiß zurück";
  panel.append(titel, liste, hilfe, tasten);
}

function oeffneEinstellungen() {
  if (!window.projektorLokal || einstellungenOffen) return;
  einstellungenOffen = true;
  zeile = 0;
  panel.hidden = false;
  zeigeEinstellungen();
}

function schliesseEinstellungen() {
  einstellungenOffen = false;
  panel.hidden = true;
}

function bedieneEinstellungen(nummer) {
  if (nummer === 1) zeile = (zeile + ZEILEN.length - 1) % ZEILEN.length;
  else if (nummer === 3) zeile = (zeile + 1) % ZEILEN.length;
  else if (nummer === 2 || nummer === 4) { ZEILEN[zeile].aendern(); }
  else if (nummer === 5) { schliesseEinstellungen(); return; }
  if (einstellungenOffen) zeigeEinstellungen();
}

modusKnopf.addEventListener("click", oeffneEinstellungen);
if (window.projektorLokal) document.querySelector("#modus").hidden = false;
zeigeEinstellungen();

function wählePfad(nummer) {
  if (window.sternenhimmel?.offen) { window.sternenhimmel.bedienen(nummer); return; }
  if (einstellungenOffen) {
    bedieneEinstellungen(nummer);
    return;
  }
  if (zuordnung) {
    const wahl = auswahl()[nummer - 1];
    if (nummer === 5) {
      gespeichert = zuordnung;
      schliesseZuordnung();
    } else if (wahl?.[0] === "weiter") {
      themenSeite++;
      oeffneZuordnung();
    } else if (wahl) speichereKarte(wahl[0]);
    return;
  }
  if (nummer === 5 && aufliegend) {
    gespeichert = null;
    oeffneZuordnung();
    return;
  }
  if (nummer === 2) {
    oeffneEinstellungen();
    return;
  }
  if (nummer === 1) oeffne(document.getElementById("mathe").href);
  if (nummer === 4 && !zuordnung && !einstellungenOffen) window.sternenhimmel.vollbild(alleSterne);
}

function zeigeStatus(daten) {
  if (!daten) {
    statusText.textContent = "Verbindung zum Lernprojektor wird hergestellt …";
    return;
  }
  const karte = daten.card;
  if (!einstellungenOffen) {
    for (const name of ["eingabe", "sprechen", "lautstaerke", "untertitel"]) if (daten[name] != null) werte[name] = daten[name];
    zeigeEinstellungen();
  }
  pruefeKarte(karte);
  if (karte?.url) {
    const url = neueLernkarte(daten);
    if (url) oeffne(url);
    statusText.textContent = "Matheabenteuer · 2. Klasse";
  } else if (karte) {
    statusText.textContent = "Diese Figur ist noch nicht zugeordnet.";
  } else statusText.textContent = "Matheabenteuer · 2. Klasse";
}

beobachteProjektor({
  status: zeigeStatus,
  eingabe(befehl) {
    if (befehl === "einstieg") {
      oeffne("/mika/?runde=einstieg&start=1");
    } else if (befehl === "mathe") {
      oeffne(document.getElementById("mathe").href);
    } else if (/^button:[1-5]$/.test(befehl)) wählePfad(Number(befehl.slice(-1)));
  }
});

// Auf dem Pi darf das Kind das Abenteuer auch ansagen (nur mit installierter Spracherkennung).
if (window.projektorLokal) {
  const hoere = daten => fetch("/api/hoeren", { method: "POST", keepalive: true,
    headers: { "Content-Type": "application/json" }, body: JSON.stringify(daten) }).catch(() => {});
  // Während eine Karte zugeordnet wird, startet kein Wort ein Abenteuer.
  const melde = () => { if (!wechsel) hoere(zuordnung || einstellungenOffen ? { zahlen: [] } : { start: true }); };
  melde();
  setInterval(melde, 3000);
  window.addEventListener("pagehide", () => { wechsel = true; hoere({ zahlen: [] }); });
}

document.addEventListener("keydown", event => {
  tasterTastatur(event, wählePfad);
});

// Welcher Stand läuft? Wird von Vercel beim Bauen und auf dem Pi von install.sh geschrieben.
fetch("/version.txt", { cache: "no-store" })
  .then(antwort => antwort.ok ? antwort.text() : "")
  .then(stand => {
    if (stand.trim()) document.querySelector("#version").textContent = "Stand " + stand.trim();
  })
  .catch(() => {});

// Nur in der Vorschau mit /?nfc-test: Karte auflegen ohne Leser, über denselben Weg wie auf dem Pi.
if (!window.projektorLokal && new URLSearchParams(location.search).has("nfc-test")) {
  const leiste = document.createElement("p");
  leiste.textContent = "Testkarte auflegen: ";
  const karten = { "Figur (Mathe 2)": "mathe", Unbekannt: null };
  for (const [name, id] of Object.entries(karten)) {
    const taste = document.createElement("button");
    taste.type = "button";
    taste.textContent = name;
    taste.addEventListener("click", () => {
      const url = id && document.getElementById(id).getAttribute("href");
      zeigeStatus({ boot: "test-" + Date.now(), card: { id: 1, url } });
    });
    leiste.append(taste, " ");
  }
  document.querySelector("main").append(leiste);
}

let alleSterne = {};
window.lern.sterneLesen().then(alle => {
  alleSterne = alle || {};
  const h = document.querySelector("#himmel");
  if (h) window.sternenhimmel.zeichne(h, alle);
});
