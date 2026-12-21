// Auswahl am Gerät: Themengebiet nach Lehrplan, darin die Geschichten. Nur mit den Farbtasten bedienbar.
const SEITE = 4;                     // so viele Felder (Dreieck, Viereck, Kreis, Stern) pro Seite
const FARBEN = ["green", "orange", "red", "yellow"];
const NAMEN = ["▲ Grün", "■ Orange", "● Rot", "★ Gelb"];
const el = id => document.getElementById(id);
let sterne = {}, katalog, programm, thema = null, seite = 0, wechsel = false;

function oeffne(url) {
  if (wechsel) return;
  wechsel = true;
  location.assign(url);
}

function eintraege() {
  if (!thema) {
    return programm.themengebiete.map(t => ({ art: "thema", t, n: katalog.geschichten.filter(g => g.programm === programm.id && g.thema === t.id) }))
      .filter(e => e.n.length);
  }
  return katalog.geschichten.filter(g => g.programm === programm.id && g.thema === thema.id).map(g => ({ art: "geschichte", g }));
}

function felder() {
  const alle = eintraege();
  if (alle.length <= SEITE) return { sichtbar: alle, mehr: false };
  const pro = SEITE - 1;                // vierte Taste blättert weiter
  const von = (seite * pro) % alle.length;
  return { sichtbar: alle.slice(von, von + pro), mehr: true };
}

let aktuell = [];

function zeige() {
  const { sichtbar, mehr } = felder();
  aktuell = sichtbar;
  el("pfad").textContent = thema ? `${programm.titel} · ${thema.titel}` : programm.titel;
  el("titel").textContent = thema ? "Welche Geschichte?" : "Was möchtest du üben?";
  el("unter").textContent = thema ? thema.lehrplan : "Wähle ein Themengebiet";
  if (!el("himmel").classList.contains("sternenhimmel") || el("himmel").dataset.n !== String(JSON.stringify(sterne).length)) {
    window.sternenhimmel.zeichne(el("himmel"), sterne);
    el("himmel").dataset.n = String(JSON.stringify(sterne).length);
  }
  const box = el("auswahl");
  box.replaceChildren();
  if (!sichtbar.length) {
    const p = document.createElement("p");
    p.className = "leer";
    p.textContent = "Hier gibt es noch keine Geschichten.";
    box.append(p);
  }
  sichtbar.forEach((e, i) => {
    const a = document.createElement("a");
    a.className = "choice " + FARBEN[i];
    a.href = "#";
    a.addEventListener("click", ev => { ev.preventDefault(); waehle(i + 1); });
    const nummer = document.createElement("span");
    nummer.textContent = `${i + 1} · ${NAMEN[i]}`;
    if (e.art === "thema") {
      const sym = document.createElement("span");
      sym.className = "symbol";
      if (window.symbole?.svg(e.t.id)) sym.innerHTML = window.symbole.svg(e.t.id); else sym.textContent = "★";
      const titel = document.createElement("strong");
      titel.textContent = e.t.titel;
      const klein = document.createElement("small");
      klein.textContent = `${e.n.length} ${e.n.length === 1 ? "Geschichte" : "Geschichten"}`;
      a.append(nummer, sym, titel, klein);
    } else {
      const bild = document.createElement("img");
      bild.src = e.g.bild;
      bild.alt = "";
      const titel = document.createElement("strong");
      titel.textContent = e.g.titel;
      const sub = document.createElement("span");
      sub.textContent = e.g.untertitel;
      const klein = document.createElement("small");
      klein.textContent = `${e.g.figur} · ${e.g.aufgaben} Aufgaben`;
      const buch = document.createElement("span");
      buch.className = "sternzeile";
      buch.textContent = window.sterneBuch.zeile(sterne[e.g.id]);
      buch.setAttribute("aria-label", `${window.sterneBuch.stufe(sterne[e.g.id])} von 3 Sternen`);
      a.append(nummer, bild, titel, sub, buch, klein);
    }
    box.append(a);
  });
  if (mehr) {
    const b = document.createElement("a");
    b.className = "choice yellow";
    b.href = "#";
    b.addEventListener("click", ev => { ev.preventDefault(); waehle(4); });
    const nummer = document.createElement("span");
    nummer.textContent = `4 · ${NAMEN[3]}`;
    const titel = document.createElement("strong");
    titel.textContent = "Weitere ▶";
    b.append(nummer, titel);
    box.append(b);
  }
  el("tasten").textContent = thema ? "5 Weiß = zurück zu den Themengebieten" : "5 Weiß = zurück zum Start";
}

function waehle(nummer) {
  if (window.sternenhimmel?.offen) { window.sternenhimmel.bedienen(nummer); return; }
  if (nummer === 5) {
    if (thema) { thema = null; seite = 0; try { sessionStorage.removeItem("mathe-thema"); } catch {} zeige(); }
    else oeffne("/");
    return;
  }
  const { mehr } = felder();
  if (mehr && nummer === 4) { seite += 1; zeige(); return; }
  const e = aktuell[nummer - 1];
  if (!e) return;
  if (e.art === "thema") {
    thema = e.t;
    seite = 0;
    try { sessionStorage.setItem("mathe-thema", thema.id); } catch {}
    zeige();
  } else oeffne(e.g.pfad);
}

async function lade() {
  katalog = await fetch("/katalog.json", { cache: "no-store" }).then(r => r.json());
  programm = katalog.programme.find(p => p.id === (new URLSearchParams(location.search).get("programm") || "mathe2")) || katalog.programme[0];
  let gemerkt = null;
  try { gemerkt = sessionStorage.getItem("mathe-thema"); } catch {}
  // Eine Fach-Figur am Leser öffnet das Fach direkt (?thema=…).
  const abfrage = new URLSearchParams(location.search);
  gemerkt = abfrage.has("thema") ? abfrage.get("thema") : gemerkt;   // ?thema= (leer) zeigt die Themengebiete
  thema = programm.themengebiete.find(t => t.id === gemerkt) || null;
  zeige();
  window.lern.sterneLesen().then(alle => { sterne = alle || {}; zeige(); });
}

beobachteProjektor({
  status() {},
  eingabe(befehl) {
    if (/^button:[1-5]$/.test(befehl)) waehle(Number(befehl.slice(-1)));
  },
});
document.addEventListener("keydown", event => tasterTastatur(event, waehle));

if (window.projektorLokal) {
  const hoere = daten => fetch("/api/hoeren", { method: "POST", keepalive: true,
    headers: { "Content-Type": "application/json" }, body: JSON.stringify(daten) }).catch(() => {});
  hoere({ zahlen: [] });
  setInterval(() => { if (!wechsel) hoere({ zahlen: [] }); }, 3000);
}

lade();
