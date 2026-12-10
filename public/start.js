const statusText = document.querySelector("#status");
let wechsel = false;

function oeffne(url) {
  if (wechsel) return;
  wechsel = true;
  location.replace(url);
}

function wählePfad(nummer) {
  const pfad = { 1: "mika", 3: "demo", 4: "muster" }[nummer];
  if (pfad) oeffne(document.getElementById(pfad).href);
}

function zeigeStatus(daten) {
  if (!daten) {
    statusText.textContent = "Verbindung zum Lernprojektor wird hergestellt …";
    return;
  }
  const karte = daten.card;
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
  const melde = () => { if (!wechsel) hoere({ start: true }); };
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
