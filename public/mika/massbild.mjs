// Bilder zu Größen: Euro-Münzen und -Scheine, Cent-Münzen und ein Maßband für Meter.
// Alles wird aus der Aufgabe (a, op, b, einheit) gebaut, die Bilder der Geschichten bleiben unberührt.

const EURO = [20, 10, 5, 2, 1];
const CENT = [50, 20, 10, 5, 2, 1];
const BEZEICHNUNG = { euro: "Euro", cent: "Cent" };

export function istMassaufgabe(task) {
  return !task.typ && ["Euro", "Cent", "m", "cm"].includes(task.einheit) && (task.op === "+" || task.op === "−");
}

/** Zerlegt einen Betrag in möglichst wenige Münzen und Scheine, größte zuerst. */
export function zerlege(betrag, einheit) {
  const stuecke = [];
  let rest = betrag;
  if (einheit === "Cent") {
    for (; rest >= 100; rest -= 100) stuecke.push({ art: "euro", wert: 1 });   // 100 Cent = 1 Euro
  }
  for (const wert of einheit === "Euro" ? EURO : CENT) {
    while (rest >= wert) {
      stuecke.push({ art: einheit === "Euro" ? "euro" : "cent", wert });
      rest -= wert;
    }
  }
  return stuecke;
}

function stueck(s, klasse = "") {
  const el = document.createElement("span");
  const schein = s.art === "euro" && s.wert >= 5;
  el.className = `geld ${schein ? "schein" : "muenze"} ${s.art} w${s.wert} ${klasse}`.trim();
  el.textContent = String(s.wert);
  const einheit = s.art === "euro" ? "€" : "ct";
  el.dataset.einheit = einheit;
  return el;
}

function gruppe(stuecke, klasse = "") {
  const el = document.createElement("span");
  el.className = `geld-gruppe ${klasse}`.trim();
  el.append(...stuecke.map((s) => stueck(s)));
  return el;
}

function zeichen(text) {
  const el = document.createElement("span");
  el.className = "mass-zeichen";
  el.textContent = text;
  return el;
}

export function baueGeld(task, geloest, ergebnis) {
  const wurzel = document.createElement("div");
  wurzel.className = "mass-tafel geld-tafel";
  const reihe = document.createElement("div");
  reihe.className = "mass-reihe";
  const a = gruppe(zerlege(task.a, task.einheit));
  const b = gruppe(zerlege(task.b, task.einheit), task.op === "−" ? "weg" : "dazu");
  reihe.append(a, zeichen(task.op), b, zeichen("="));
  if (geloest) reihe.append(gruppe(zerlege(ergebnis, task.einheit), "ergebnis"));
  else reihe.append(zeichen("?"));
  wurzel.append(reihe);
  if (task.einheit === "Cent" && (task.a >= 100 || ergebnis >= 100)) {
    const hinweis = document.createElement("p");
    hinweis.className = "mass-hinweis";
    hinweis.textContent = "1 Euro sind 100 Cent.";
    wurzel.append(hinweis);
  }
  wurzel.setAttribute("role", "img");
  wurzel.setAttribute("aria-label", `${task.a} ${task.einheit} ${task.op === "+" ? "und" : "weniger"} ${task.b} ${task.einheit}`);
  return wurzel;
}

export function baueMassband(task, geloest, ergebnis) {
  const wurzel = document.createElement("div");
  wurzel.className = "mass-tafel band-tafel";
  const addition = task.op === "+";
  const laenge = addition ? task.a + task.b : task.a;
  const band = document.createElement("div");
  band.className = "massband";
  band.style.setProperty("--n", String(laenge));
  for (let i = 0; i < laenge; i++) {
    const feld = document.createElement("span");
    feld.className = "massfeld";
    if (addition) feld.classList.add(i < task.a ? "stueck-a" : "stueck-b");
    else feld.classList.add(i < task.a - task.b ? "stueck-a" : "stueck-weg");
    if (geloest) feld.classList.add(i < ergebnis ? "gefunden" : "weiter");
    band.append(feld);
  }
  const skala = document.createElement("div");
  skala.className = "massskala";
  skala.style.setProperty("--n", String(laenge));
  const schritt = laenge > 12 ? 5 : 1;
  for (let i = 0; i <= laenge; i++) {
    const marke = document.createElement("span");
    marke.style.left = `${(i / laenge) * 100}%`;
    marke.textContent = i % schritt === 0 || i === laenge ? String(i) : "";
    skala.append(marke);
  }
  const text = document.createElement("p");
  text.className = "mass-hinweis";
  text.textContent = geloest ? `${ergebnis} Meter` : addition ? "Blau und Orange kommen zusammen." : "Orange wird abgeschnitten.";
  wurzel.append(text, band, skala);
  wurzel.setAttribute("role", "img");
  wurzel.setAttribute("aria-label", `Maßband mit ${laenge} Metern`);
  return wurzel;
}
