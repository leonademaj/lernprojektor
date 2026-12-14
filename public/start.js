const statusText = document.querySelector("#status");
let wechsel = false;

function oeffne(url) {
  if (wechsel) return;
  wechsel = true;
  location.replace(url);
}

// Lernkarten direkt am Gerät zuordnen: Karte auflegen, Farbtaste drücken. Nur auf dem Pi.
let aufliegend = null;
let zuordnung = null;      // Kennung der Karte, für die die Auswahl offen ist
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
  zuordnung = aufliegend.uid;
  zeigeZuordnung((aufliegend.url ? "Karte neu zuordnen" : "Neue Lernkarte") +
    "\n1 Grün = Mika  ·  3 Blau = Fino  ·  4 Gelb = Nora\n2 Rot = ohne Abenteuer  ·  5 Weiß = abbrechen");
}

async function speichereKarte(modul) {
  const uid = zuordnung;
  zuordnung = null;
  const antwort = await fetch("/api/karte", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ uid, modul }) }).catch(() => null);
  gespeichert = uid;
  zeigeZuordnung(!antwort?.ok ? "Nicht gespeichert. Bitte die Karte neu auflegen."
    : "✓ Gespeichert. Karte abnehmen und wieder auflegen.");
}

function pruefeKarte(karte) {
  if (!window.projektorLokal) return;
  aufliegend = karte;
  if (!karte) {
    gespeichert = null;
    schliesseZuordnung();
  } else if (!karte.url && zuordnung !== karte.uid && gespeichert !== karte.uid) {
    oeffneZuordnung();
  }
}

// Spielmodus: mit Tasten antworten oder mit dem Mikrofon (Weiß drücken und sprechen). Rot wechselt.
let eingabe = "tasten";
const modusKnopf = document.querySelector("#modus-knopf");
function zeigeModus() {
  modusKnopf.textContent = eingabe === "mikro" ? "2 · Rot · Antworten mit: 🎤 Mikrofon (Weiß drücken und sprechen)"
    : "2 · Rot · Antworten mit: Tasten";
}
async function wechsleModus() {
  eingabe = eingabe === "mikro" ? "tasten" : "mikro";
  zeigeModus();
  await fetch("/api/einstellungen", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ eingabe }) }).catch(() => {});
}
modusKnopf.addEventListener("click", wechsleModus);
if (window.projektorLokal) document.querySelector("#modus").hidden = false;
zeigeModus();

function wählePfad(nummer) {
  if (zuordnung) {
    const modul = { 1: "mika", 2: null, 3: "fino", 4: "muster" }[nummer];
    if (nummer === 5) {
      gespeichert = zuordnung;
      schliesseZuordnung();
    } else if (modul !== undefined) speichereKarte(modul);
    return;
  }
  if (nummer === 5 && aufliegend) {
    gespeichert = null;
    oeffneZuordnung();
    return;
  }
  if (nummer === 2) {
    if (window.projektorLokal) wechsleModus();
    return;
  }
  const pfad = { 1: "mika", 3: "demo", 4: "muster" }[nummer];
  if (pfad) oeffne(document.getElementById(pfad).href);
}

function zeigeStatus(daten) {
  if (!daten) {
    statusText.textContent = "Verbindung zum Lernprojektor wird hergestellt …";
    return;
  }
  const karte = daten.card;
  if (daten.eingabe && daten.eingabe !== eingabe) { eingabe = daten.eingabe; zeigeModus(); }
  pruefeKarte(karte);
  if (karte?.url) {
    const url = neueLernkarte(daten);
    if (url) oeffne(url);
    statusText.textContent = "Matheabenteuer · 2. Klasse";
  } else if (karte) {
    statusText.textContent = "Diese Lernkarte ist noch keinem Lernpfad zugeordnet.";
  } else statusText.textContent = "Matheabenteuer · 2. Klasse";
}

beobachteProjektor({
  status: zeigeStatus,
  eingabe(befehl) {
    if (befehl === "einstieg") {
      oeffne("/mika/?runde=einstieg&start=1");
    } else if (befehl === "demo") {
      oeffne(document.getElementById("demo").href);
    } else if (befehl === "mika" || befehl === "muster") {
      oeffne(document.getElementById(befehl).href);
    } else if (/^button:[1-5]$/.test(befehl)) wählePfad(Number(befehl.slice(-1)));
  }
});

// Auf dem Pi darf das Kind das Abenteuer auch ansagen (nur mit installierter Spracherkennung).
if (window.projektorLokal) {
  const hoere = daten => fetch("/api/hoeren", { method: "POST", keepalive: true,
    headers: { "Content-Type": "application/json" }, body: JSON.stringify(daten) }).catch(() => {});
  // Während eine Karte zugeordnet wird, startet kein Wort ein Abenteuer.
  const melde = () => { if (!wechsel) hoere(zuordnung ? { zahlen: [] } : { start: true }); };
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
  const karten = { Mika: "mika", Fino: "demo", Nora: "muster", Unbekannt: null };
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
