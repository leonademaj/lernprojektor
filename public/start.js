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

beobachteProjektor({
  status(daten) {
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
  },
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

document.addEventListener("keydown", event => {
  tasterTastatur(event, wählePfad);
});
