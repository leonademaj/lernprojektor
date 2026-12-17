import { connectAnswerVoice } from "/shared/sprachantwort.mjs";

const params = new URLSearchParams(location.search);
const projektion = params.get("team") !== "1";
const startButton = document.getElementById("los");
if (!projektion) startButton.textContent = "Episode starten";

// Episode: Standard ist Episode 1 (episode_01.json neben dieser Seite). Mit ?ep=<ordner> wird eine importierte Episode aus
// /inhalte/<ordner>/ geladen (episode.json, bilder/, audio/). Systemansagen kommen immer aus /fino/audio/.
const epParam = params.get("ep") || "";
const EPBASIS = /^[a-z0-9-]{2,60}$/.test(epParam) ? `/inhalte/${epParam}/` : "";
const MODUL = EPBASIS ? epParam : "fino";
const EP = await fetch(EPBASIS ? EPBASIS + "episode.json" : "episode_01.json", { cache: "no-store" })
  .then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
  .catch(() => { document.body.innerHTML = '<p style="padding:2rem;font:1.4rem sans-serif">Diese Episode konnte nicht geladen werden. 5 · Weiß = zurück.</p>'; throw new Error("Episode fehlt"); });
const AUDIOBASIS = EPBASIS ? EPBASIS + "audio/" : "audio/";
const BILDBASIS = EPBASIS ? EPBASIS + "bilder/" : "bilder/";

/* ---------- Bilder ---------- */
const BILDNAMEN = { ...(EP.bildNamen || {}) };
for (const ab of EP.abschnitte) {
  BILDNAMEN[ab.bild] ??= ab.name;
  for (const b of ab.bildwechsel || []) BILDNAMEN[b.bild] ??= ab.name;
}
const ERSTES_BILD = EP.abschnitte[0].bild;
{
  const setze = (id, text) => { const el = document.getElementById(id); if (el && text) el.textContent = text; };
  const nummer = Number(String(EP.id).replace(/\D/g, "")) || 1;
  document.title = `Fino Episode ${nummer} · ${EP.titel}`;
  setze("ep-klein", `Lernbox-Prototyp · Episode ${nummer}`);
  setze("ep-titel", EP.titel);
  setze("ep-einleitung", EP.einleitung || "Hilf Fino und Pip bei ihrer Reise. Wähle die richtige Antwort mit einer der vier Farbtasten.");
  setze("fino-abschluss", EP.abschluss || "Gut gezählt! Die Reise von Fino und Pip geht bald weiter.");
}
const bildVorhanden = {};
function bildPfad(n) { return BILDBASIS + n + ".jpg"; }
function pruefeBilder() {
  const namen = Object.keys(BILDNAMEN);
  return Promise.all(namen.map(n => new Promise(ok => {
    const i = new Image();
    i.onload = () => { bildVorhanden[n] = true; ok(); };
    i.onerror = () => { bildVorhanden[n] = false; ok(); };
    i.src = bildPfad(n);
  }))).then(() => {
    const da = namen.filter(n => bildVorhanden[n]);
    const fehlt = namen.filter(n => !bildVorhanden[n]);
    document.getElementById("bestand").innerHTML =
      `<span><strong>${da.length} von ${namen.length} Bildern</strong> vorhanden: ${da.join(", ") || "keine"}</span>` +
      (fehlt.length ? `<span>Platzhalter für: ${fehlt.join(", ")}</span>` : "") +
      `<span>Wenn eine Audiodatei fehlt, wird ihr Text eingeblendet.</span>`;
  });
}
let aktiveEbene = "A", aktuellesBild = null;
function zeigeBild(n) {
  if (n === aktuellesBild) return;
  aktuellesBild = n;
  const neu = document.getElementById(aktiveEbene === "A" ? "ebeneB" : "ebeneA");
  const alt = document.getElementById(aktiveEbene === "A" ? "ebeneA" : "ebeneB");
  neu.innerHTML = bildVorhanden[n]
    ? `<img src="${bildPfad(n)}" alt="${BILDNAMEN[n] || n}">`
    : `<div class="platzhalter"><div><b>${BILDNAMEN[n] || n}</b><span>Bild ${n} fehlt noch</span></div></div>`;
  neu.classList.add("an"); alt.classList.remove("an");
  aktiveEbene = aktiveEbene === "A" ? "B" : "A";
}

/* ---------- Zahlwörter ---------- */
const EINER = ["null","eins","zwei","drei","vier","fünf","sechs","sieben","acht","neun"];
const SONDER = {10:"zehn",11:"elf",12:"zwölf",13:"dreizehn",14:"vierzehn",15:"fünfzehn",16:"sechzehn",17:"siebzehn",18:"achtzehn",19:"neunzehn"};
const ZEHNER = {2:"zwanzig",3:"dreißig",4:"vierzig",5:"fünfzig",6:"sechzig",7:"siebzig",8:"achtzig",9:"neunzig"};
function zahlwort(n) {
  if (n === 100) return "hundert";
  if (n < 10) return EINER[n];
  if (n < 20) return SONDER[n];
  const z = Math.floor(n / 10), e = n % 10;
  return e === 0 ? ZEHNER[z] : (e === 1 ? "ein" : EINER[e]) + "und" + ZEHNER[z];
}
const gross = s => s.charAt(0).toUpperCase() + s.slice(1);
function fuelle(vorlage, w) { return vorlage.replace(/\{(\w+)\}/g, (_, k) => w[k] ?? ""); }

/* ---------- Ton aus lokal gespeicherten MP3-Dateien ---------- */
const SPRECHER = { erzaehlerin:"Erzählerin", fino:"Fino", pip:"Pip", kreischi:"Kreischi",
  oma_stella:"Oma Stella", knut:"Knut", ottilie:"Kapitänin Ottilie" };
let stopp = null;
let aktuellerTon = null;
let pausierterTon = null;
let tonAn = true;
let navigation = null;
let antwortTasten = [];
const voice = projektion ? connectAnswerVoice(document.getElementById("fino-stimme"), (wert) => {
  if (!wartet || navigation.istOffen() || antwortTasten.some((taste) => Number(taste.value) === wert && taste.disabled)) {
    return false;
  }
  wartet({ art: "zahl", wert, quelle: "sprache" });
  return true;
}) : null;
let warteAufWeiter = null;
const warte = ms => new Promise(r => setTimeout(r, ms));

async function spieleDatei(src, onZeit) {
  await navigation?.warteBisGeschlossen();
  return new Promise(ok => {
    const a = new Audio(src);
    a.muted = !tonAn;
    aktuellerTon = a;
    let fertig = false;
    let letzterZeitpunkt = performance.now();
    let letztePosition = -1;
    const ende = erfolg => {
      if (fertig) return;
      fertig = true;
      clearInterval(wache);
      if (aktuellerTon === a) aktuellerTon = null;
      stopp = null;
      a.pause();
      ok(erfolg);
    };
    const wache = setInterval(() => {
      if (navigation?.istOffen() || a.currentTime !== letztePosition) {
        letztePosition = a.currentTime;
        letzterZeitpunkt = performance.now();
      } else if (performance.now() - letzterZeitpunkt > 7000) {
        ende(false);
      }
    }, 500);
    a.addEventListener("ended", () => ende(true));
    a.addEventListener("error", () => ende(false));
    if (onZeit) a.addEventListener("timeupdate", () => onZeit(a.currentTime));
    stopp = () => ende(true);
    a.play().catch(() => ende(false));
  });
}
function gibtAudio(src) {
  return new Promise(ok => {
    const a = new Audio(); a.preload = "metadata";
    const pruefen = setTimeout(() => {
      a.removeAttribute("src");
      ok(false);
    }, 2500);
    const fertig = wert => { clearTimeout(pruefen); ok(wert); };
    a.addEventListener("loadedmetadata", () => fertig(true), { once: true });
    a.addEventListener("error", () => fertig(false), { once: true });
    a.src = src;
  });
}
async function sage(zeile) {
  await navigation?.warteBisGeschlossen();
  if (projektion && zeile.id === "ep01_intro_09" && !EPBASIS) {
    setzeSpricht({ ...zeile, text: "Hilfst du uns? Wähle die richtige Zahl mit der passenden Farbtaste." });
    if (!await spieleDatei("/fino/audio/taster-intro.mp3")) await warte(2800);
  } else {
    setzeSpricht(zeile);
    const ok = await spieleDatei(AUDIOBASIS + zeile.id + ".mp3");
    if (!ok) await warte(Math.min(7000, 700 + zeile.text.length * 38));
  }
  setzeSpricht(null);
}
function setzeSpricht(z) {
  document.getElementById("spricht").textContent = z ? `${SPRECHER[z.sprecher] || z.sprecher}: ${z.text}` : "";
  const text = z?.text ?? "";
  document.getElementById("untertitel").textContent = text;
  if (projektion) {
    document.getElementById("fino-erzaehlung").textContent = text;
    document.getElementById("fino-wiederholen").disabled = !z;
  }
}


/* ---------- Zählbilder ---------- */
// Platzhalter, bis echte Bilder in bilder/zaehl_<tier>.png liegen. Anzahl der Flügel/Arme/Beine stimmt garantiert.
const SVG_TIER = {
  moewe: `<svg viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg"><g stroke="#3a3a3a" stroke-width="3" stroke-linejoin="round">
    <path d="M58 58 C40 40 18 34 4 40 C20 46 34 56 50 66 Z" fill="#cfd6dc"/><path d="M62 58 C80 40 102 34 116 40 C100 46 86 56 70 66 Z" fill="#cfd6dc"/>
    <ellipse cx="60" cy="68" rx="17" ry="24" fill="#fff"/><circle cx="60" cy="42" r="12" fill="#fff"/>
    <path d="M70 43 L84 47 L70 50 Z" fill="#f2a43a"/><path d="M54 90 L52 108 M66 90 L68 108" fill="none" stroke="#f2a43a" stroke-width="4"/></g>
    <circle cx="63" cy="40" r="2.6" fill="#222"/></svg>`,
  seestern: `<svg viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg"><path d="M60 6 L73 44 L114 44 L81 68 L94 108 L60 84 L26 108 L39 68 L6 44 L47 44 Z"
    fill="#f28a52" stroke="#7a3518" stroke-width="3.5" stroke-linejoin="round"/><circle cx="53" cy="58" r="3.2" fill="#3a1a0c"/><circle cx="67" cy="58" r="3.2" fill="#3a1a0c"/>
    <path d="M53 68 Q60 74 67 68" fill="none" stroke="#3a1a0c" stroke-width="2.6" stroke-linecap="round"/></svg>`,
  krebs: `<svg viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg"><g fill="none" stroke="#9e2a1c" stroke-width="4" stroke-linecap="round">
    <path d="M38 70 L18 64 L8 74"/><path d="M38 76 L16 76 L8 88"/><path d="M40 82 L20 88 L14 100"/><path d="M44 86 L28 98 L24 110"/>
    <path d="M82 70 L102 64 L112 74"/><path d="M82 76 L104 76 L112 88"/><path d="M80 82 L100 88 L106 100"/><path d="M76 86 L92 98 L96 110"/>
    <path d="M44 62 L32 44"/><path d="M76 62 L88 44"/></g>
    <g fill="#e0503a" stroke="#9e2a1c" stroke-width="3"><path d="M22 30 C22 18 38 16 40 28 L33 33 L42 38 C38 48 22 44 22 30 Z"/>
    <path d="M98 30 C98 18 82 16 80 28 L87 33 L78 38 C82 48 98 44 98 30 Z"/><ellipse cx="60" cy="74" rx="26" ry="18"/></g>
    <circle cx="53" cy="70" r="3" fill="#2a0e08"/><circle cx="67" cy="70" r="3" fill="#2a0e08"/></svg>`,
  fischkorb: `<svg viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg"><path d="M14 52 H106 L96 106 H24 Z" fill="#d9a65c" stroke="#6b4a1a" stroke-width="3.5" stroke-linejoin="round"/>
    <path d="M30 52 L36 106 M52 52 L54 106 M72 52 L70 106 M92 52 L84 106 M18 72 H102 M22 90 H98" fill="none" stroke="#6b4a1a" stroke-width="2.5"/>
    <g stroke="#1f5d8a" stroke-width="2.5" stroke-linejoin="round"><path d="M22 44 C34 26 52 28 60 40 L72 30 L70 46 L60 44 C50 54 30 54 22 44 Z" fill="#6cb4e0"/>
    <path d="M52 40 C64 22 84 24 92 38 L104 28 L102 44 L92 42 C82 52 62 52 52 40 Z" fill="#8fd0ee"/></g><circle cx="34" cy="40" r="2.4" fill="#16384f"/><circle cx="84" cy="36" r="2.4" fill="#16384f"/></svg>`,
  quallen: `<svg viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg"><path d="M18 62 C18 20 102 20 102 62 Z" fill="#c9a6f0" stroke="#5a2f8a" stroke-width="3.5" stroke-linejoin="round"/>
    <g fill="none" stroke="#7a4cb0" stroke-width="4" stroke-linecap="round"><path d="M30 64 C24 78 36 86 30 102"/><path d="M48 64 C42 80 54 90 48 108"/><path d="M66 64 C60 80 72 90 66 108"/><path d="M84 64 C78 78 90 86 84 102"/></g>
    <circle cx="46" cy="44" r="3" fill="#3b1a5c"/><circle cx="72" cy="44" r="3" fill="#3b1a5c"/></svg>`,
  boje_rot: `<svg viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg"><path d="M26 108 Q60 96 94 108" fill="none" stroke="#3b7ea8" stroke-width="5" stroke-linecap="round"/><path d="M44 100 L52 52 L68 52 L76 100 Z" fill="#d8402e" stroke="#222" stroke-width="3.5" stroke-linejoin="round"/><rect x="40" y="46" width="40" height="12" rx="4" fill="#f0705f" stroke="#222" stroke-width="3"/><circle cx="40" cy="34" r="6" fill="#fff6a8" stroke="#6b5a00" stroke-width="2.5"/><circle cx="60" cy="34" r="6" fill="#fff6a8" stroke="#6b5a00" stroke-width="2.5"/><circle cx="80" cy="34" r="6" fill="#fff6a8" stroke="#6b5a00" stroke-width="2.5"/></svg>`,
  boje_gruen: `<svg viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg"><path d="M26 108 Q60 96 94 108" fill="none" stroke="#3b7ea8" stroke-width="5" stroke-linecap="round"/><path d="M44 100 L52 52 L68 52 L76 100 Z" fill="#2f9e55" stroke="#222" stroke-width="3.5" stroke-linejoin="round"/><rect x="40" y="46" width="40" height="12" rx="4" fill="#58c77c" stroke="#222" stroke-width="3"/><circle cx="34" cy="34" r="6" fill="#fff6a8" stroke="#6b5a00" stroke-width="2.5"/><circle cx="53" cy="34" r="6" fill="#fff6a8" stroke="#6b5a00" stroke-width="2.5"/><circle cx="72" cy="34" r="6" fill="#fff6a8" stroke="#6b5a00" stroke-width="2.5"/><circle cx="91" cy="34" r="6" fill="#fff6a8" stroke="#6b5a00" stroke-width="2.5"/></svg>`
};
const spriteDa = {};
function pruefeSprites() {
  return Promise.all(Object.keys(SVG_TIER).map(n => new Promise(ok => {
    const i = new Image(); i.onload = () => { spriteDa[n] = true; ok(); }; i.onerror = () => { spriteDa[n] = false; ok(); };
    i.src = BILDBASIS + "zaehl_" + n + ".png";
  })));
}
function tierHTML(art) {
  return spriteDa[art] ? `<img src="${BILDBASIS}zaehl_${art}.png" alt="">`
    : `<img src="data:image/svg+xml;charset=utf-8,${encodeURIComponent(SVG_TIER[art])}" alt="">`;
}
async function zeigeZaehlbild(art, n) {
  const box = document.getElementById("zaehlbild");
  if (!S.zaehlbilder || !art) return;
  const reihen = n <= 5 ? [n] : [5, n - 5];   // Fünferstruktur: 7 = 5 + 2
  box.innerHTML = reihen.map(r => `<div class="reihe5">${Array.from({ length: r }, () => `<div class="tier${art === "seestern" ? "" : " breit"}">${tierHTML(art)}<b></b></div>`).join("")}</div>`).join("");
  box.classList.add("an");
  for (const el of box.querySelectorAll(".tier")) {
    el.classList.add("da");
    if (!projektion) await warte(220);
  }
}
async function zaehleMit(faktor) {
  const marken = document.querySelectorAll("#zaehlbild .tier b");
  for (let i = 0; i < marken.length; i++) { marken[i].textContent = faktor * (i + 1); marken[i].classList.add("da"); await warte(650); }
}
function versteckeZaehlbild() { const b = document.getElementById("zaehlbild"); b.classList.remove("an"); b.innerHTML = ""; }

/* ---------- Zustand und Protokoll ---------- */
let S = null;
function log(ereignis, daten = {}) {
  S.log.push({ t: Math.round((performance.now() - S.start) / 100) / 10, ereignis, ...daten });
  if (!projektion) return;
  if (["antwort", "wiederholt", "uebersprungen"].includes(ereignis)) {
    const { versuch, richtig, sekunden, quelle } = daten;
    window.lern.protokoll(ereignis, { aufgabe: S.aufgabe, versuch, richtig, sekunden, eingabe: quelle });
  } else if (ereignis === "ende" && daten.grund === "fertig") {
    window.lern.protokoll("ende");
    window.lern.merke(MODUL, null);
  }
}
class Abbruch extends Error {}
function pruefeAbbruch() { if (S.abbruch) throw new Abbruch(); }

/* ---------- Eingabe ---------- */
let wartet = null, eingabeText = "";
function setzeModus(dran) {
  const p = document.getElementById("pille");
  p.textContent = projektion ? (dran ? "Wähle die passende Farbe" : "Fino und Pip erzählen")
    : (dran ? "Kind ist dran" : "Box spricht");
  p.classList.toggle("dran", dran);
  document.querySelectorAll("#block button").forEach(b => b.disabled = !dran);
  if (projektion) {
    document.getElementById("fino-auswahl").inert = !dran;
    document.getElementById("fino-wiederholen").disabled = !dran;
  }
  voice?.setReady(dran);
}
function zeigeEingabe() { document.getElementById("anzeige").textContent = eingabeText || "–"; }
async function warteAufKind() {
  await navigation?.warteBisGeschlossen();
  eingabeText = ""; zeigeEingabe();
  return new Promise(ok => {
    wartet = e => { wartet = null; setzeModus(false); ok(e); };
    setzeModus(true);
  });
}
function aktion(a, z) {
  if (!wartet || navigation?.istOffen()) return;
  if (z !== undefined) { if (eingabeText.length < 3) eingabeText += z; zeigeEingabe(); return; }
  if (a === "loeschen") { eingabeText = eingabeText.slice(0, -1); zeigeEingabe(); return; }
  if (a === "ok") { if (projektion && eingabeText === "") return; wartet(eingabeText === "" ? { art: "keine_antwort" } : { art: "zahl", wert: parseInt(eingabeText, 10) }); return; }
  if (a === "weissnicht") wartet({ art: "weiss_nicht" });
  if (a === "keine") wartet({ art: "keine_antwort" });
  if (a === "wiederholen") wartet({ art: "wiederholen" });
  if (a === "weiter") wartet({ art: "weiter" });
}
function rueckmeldung(text, farbe) {
  const r = document.getElementById("rueck");
  r.textContent = text; r.style.background = farbe; r.style.color = "#0b1317";
  r.classList.add("zeigen"); clearTimeout(r._t); r._t = setTimeout(() => r.classList.remove("zeigen"), 1800);
}

/* ---------- Ablauf ---------- */
const STUFEN = { 1: [2, 5], 2: [2, 10], 3: [6, 10] };
const EINSTIEG = { 2: [2, 3, 5], 3: [2, 3, 4, 6], 4: [2, 3, 5], 5: [2, 3, 4, 6], 10: [2, 4, 7] };
const einstiegsfolge = faktor => EINSTIEG[faktor] ?? [2, 3, 4, 5];
const TIERE = {
  moewe: ["Möwen", "Tier"], seestern: ["Seesterne", "Tier"], krebs: ["Krebse", "Tier"],
  fischkorb: ["Fischkörbe", "Korb"], quallen: ["Quallengruppen", "Gruppe"],
  boje_rot: ["rote Bojen", "Boje"], boje_gruen: ["grüne Bojen", "Boje"],
};
// Hindernis mit gemischten Varianten (z. B. rot = 3er-Reihe, grün = 4er-Reihe): zufällig, aber nie dreimal dieselbe.
function waehleVariante(ab, nr) {
  S.varianten ??= {};
  const reihe = (S.varianten[ab.id] ??= []);
  const namen = Object.keys(ab.aufgabe.varianten);
  while (reihe.length >= nr) reihe.pop();
  let wahl = namen[Math.floor(Math.random() * namen.length)];
  if (nr >= 3 && reihe[nr - 1] === reihe[nr - 2] && reihe[nr - 1] === wahl) wahl = namen.find(n => n !== wahl) ?? wahl;
  reihe[nr - 1] = wahl;
  return wahl;
}
const begrenze = s => Math.max(1, Math.min(3, s));
function wuerfle(faktor, stufe) {
  const [lo, hi] = STUFEN[stufe];
  for (let i = 0; i < 40; i++) {
    const n = lo + Math.floor(Math.random() * (hi - lo + 1));
    const k = faktor + "x" + n;
    if (!S.gestellt.has(k)) { S.gestellt.add(k); return n; }
  }
  return lo + Math.floor(Math.random() * (hi - lo + 1));
}
function werte(n, faktor) {
  const reihe = Array.from({ length: n }, (_, i) => zahlwort(faktor * (i + 1))).join(", ");
  const halb = faktor % 2 === 0 ? zahlwort(n * faktor / 2) : "";
  return { anzahl: zahlwort(n), Anzahl: gross(zahlwort(n)), reihe, Reihe: gross(reihe), ergebnis: zahlwort(n * faktor), halb, Halb: halb && gross(halb) };
}
function passeAn(ersterVersuch, geloest) {
  const alt = S.stufe;
  if (ersterVersuch) { S.folge++; if (S.folge >= 2) { S.stufe = begrenze(S.stufe + 1); S.folge = 0; } }
  else { S.folge = 0; if (!geloest) S.stufe = begrenze(S.stufe - 1); }
  if (S.stufe !== alt) log("stufe", { von: alt, nach: S.stufe });
}
const pad = n => String(n).padStart(2, "0");

async function aufgabe(ab, nr) {
  const hid = ab.id;
  const grund = ab.aufgabe;
  const variante = grund.gemischt ? waehleVariante(ab, nr) : "";
  const a = grund.gemischt
    ? { ...grund, ...grund.varianten[variante], fragen: { A: grund.varianten[variante].frage, B: grund.varianten[variante].frage } }
    : grund;
  const stufe = begrenze(S.stufe + (a.bonus ?? 0));
  const n = projektion ? einstiegsfolge(a.faktor)[nr - 1] ?? einstiegsfolge(a.faktor).at(-1) : wuerfle(a.faktor, stufe);
  const w = werte(n, a.faktor), loesung = n * a.faktor;
  const v = projektion ? (nr % 2 ? "A" : "B") : (Math.random() < 0.5 ? "A" : "B");
  const vteil = variante ? `${variante}_` : "";
  const frage = { id: `${EP.id}_${hid}_frage_${variante ? vteil : v + "_"}${pad(n)}`, sprecher: "erzaehlerin", text: fuelle(a.fragen[v], w) };
  if (projektion) {
    const werte = mischeAuswahl([
      loesung, loesung - a.faktor, loesung + a.faktor, n + a.faktor,
      loesung - 2 * a.faktor, loesung + 2 * a.faktor, loesung - 1, loesung + 1,
    ].filter(wert => wert > 0));
    antwortTasten.forEach((taste, index) => {
      taste.value = String(werte[index]);
      taste.querySelector("strong").textContent = taste.value;
      taste.disabled = false;
    });
  }
  const merkeAufgabe = () => navigation?.merke({
    titel: ab.name + " · Aufgabe " + nr,
    text: `${frage.text}\n${n} × ${a.faktor} = ${loesung}`,
    bild: bildPfad(ab.bild),
  });
  const gesamt = EP.abschnitte.reduce((summe, abschnitt) => summe + (abschnitt.aufgabe?.anzahl ?? 0), 0);
  const vorher = EP.abschnitte.slice(0, EP.abschnitte.indexOf(ab))
    .reduce((summe, abschnitt) => summe + (abschnitt.aufgabe?.anzahl ?? 0), 0);
  document.getElementById("ort").textContent =
    projektion ? `Aufgabe ${vorher + nr} von ${gesamt}` : `${ab.name} · Aufgabe ${nr} von ${a.anzahl} · Stufe ${stufe}`;
  document.getElementById("loesung").innerHTML = `${n} × ${a.faktor} = <em>${loesung}</em>`;
  S.aufgabe = vorher + nr;
  if (projektion && S.aufgabe > 1) window.lern.merke(MODUL, { abschnitt: hid, nr });
  const hilfe = document.getElementById("fino-hinweis");
  const rechnung = document.getElementById("fino-rechnung");
  const weiter = document.getElementById("fino-weiter");
  const auswahl = document.getElementById("fino-auswahl");
  const offeneRechnung = `${n} × ${a.faktor} = ?`;
  function zeigeErgebnis(text, kind) {
    if (!projektion) return;
    rechnung.textContent = `${n} × ${a.faktor} = ${loesung}`;
    auswahl.hidden = true;
    hilfe.textContent = text;
    hilfe.dataset.kind = kind;
    hilfe.hidden = false;
  }
  function schliesseAufgabe() {
    document.body.classList.remove("fino-aufgabe");
    auswahl.hidden = true;
    weiter.hidden = true;
    versteckeZaehlbild();
  }
  if (projektion) {
    const frageAb = frage.text.lastIndexOf(". ") + 2;
    const szene = document.getElementById("fino-szene");
    szene.textContent = frage.text.slice(0, frageAb).trim();
    szene.hidden = !szene.textContent;
    document.getElementById("fino-frage").textContent = frage.text.slice(frageAb);
    rechnung.textContent = offeneRechnung;
    rechnung.hidden = false;
    auswahl.hidden = false;
    document.body.classList.add("fino-aufgabe");
  }
  zeigeZaehlbild(a.tier, n);
  if (projektion) {
    const zaehlbild = document.getElementById("zaehlbild");
    zaehlbild.removeAttribute("aria-hidden");
    zaehlbild.setAttribute("role", "img");
    zaehlbild.setAttribute("aria-label", `${n} ${TIERE[a.tier]?.[0] ?? "Gruppen"}`);
  }
  hilfe.hidden = true;
  await sage(frage); pruefeAbbruch();
  let versuch = 0, t0 = performance.now();
  while (true) {
    const e = await warteAufKind(); pruefeAbbruch();
    if (e.art === "wiederholen") { log("wiederholt", { abschnitt: hid, aufgabe: nr }); await sage(frage); pruefeAbbruch(); t0 = performance.now(); continue; }
    if (e.art === "weiter") {
      log("uebersprungen", { abschnitt: hid, aufgabe: nr });
      merkeAufgabe();
      schliesseAufgabe();
      return;
    }
    versuch++;
    const richtig = e.art === "zahl" && e.wert === loesung;
    log("antwort", { abschnitt: hid, aufgabe: nr, stufe, anzahl: n, faktor: a.faktor, loesung, eingabe: e.art,
      wert: e.wert ?? null, quelle: e.quelle ?? "taste", richtig, versuch, sekunden: Math.round((performance.now() - t0) / 100) / 10 });
    if (richtig) {
      rueckmeldung("Richtig", "var(--richtig)");
      const k = 1 + Math.floor(Math.random() * a.lob.length);
      zeigeErgebnis("Richtig!", "correct");
      await sage({ id: `${EP.id}_${hid}_lob_${k}`, sprecher: a.lobSprecher, text: a.lob[k - 1] });
      if (projektion) await warteAufNaechsteAufgabe(2300);
      merkeAufgabe();
      schliesseAufgabe(); passeAn(versuch === 1, true); return;
    }
    const falscheTaste = antwortTasten.find(taste => taste.value === String(e.wert));
    if (falscheTaste) falscheTaste.disabled = true;
    rueckmeldung(e.art === "zahl" ? `${e.wert} ist falsch` : (e.art === "weiss_nicht" ? "Weiß nicht" : "Keine Antwort"), "var(--falsch)");
    if (versuch === 1) {
      if (projektion) {
        hilfe.textContent = `Zähl pro ${TIERE[a.tier]?.[1] ?? "Gruppe"} ${a.faktor} weiter. Zeig dabei auf jede${TIERE[a.tier]?.[1] === "Tier" ? "s Tier" : " Gruppe"}.`;
        hilfe.dataset.kind = "hint";
        hilfe.hidden = false;
      }
      await sage({ id: `${EP.id}_${hid}_tipp${variante ? "_" + variante : ""}`, sprecher: a.loesungSprecher, text: a.tipp }); pruefeAbbruch();
      t0 = performance.now(); continue;
    }
    if (S.zaehlbilder) zaehleMit(a.faktor);
    const erklaerung = { id: `${EP.id}_${hid}_loesung_${vteil}${pad(n)}`, sprecher: a.loesungSprecher, text: fuelle(a.loesung, w) };
    const zwischensummen = Array.from({ length: n }, (_, i) => a.faktor * (i + 1));
    zeigeErgebnis(`Zähle mit. ${zwischensummen.join(", ")}.`, "solution");
    await sage(erklaerung);
    pruefeAbbruch();
    if (projektion) {
      await warteAufNaechsteAufgabe();
      merkeAufgabe();
    }
    schliesseAufgabe(); passeAn(false, false); return;
  }
}

async function warteAufNaechsteAufgabe(automatischNach) {
  await navigation.warteBisGeschlossen();
  const weiter = document.getElementById("fino-weiter");
  weiter.hidden = false;
  await new Promise(resolve => {
    warteAufWeiter = resolve;
    if (automatischNach) {
      setTimeout(async () => {
        await navigation.warteBisGeschlossen();
        resolve();
      }, automatischNach);
    }
  });
  warteAufWeiter = null;
  weiter.hidden = true;

}

async function abschnitt(ab) {
  log("abschnitt", { name: ab.id });
  document.getElementById("ort").textContent = projektion ? "Fino und Pip" : ab.name;
  if (projektion) {
    document.getElementById("fino-kapitel").textContent = EP.stationen?.[ab.id]
      ?? (ab.typ === "hindernis" ? ab.name.split("·").pop().trim() : EP.titel);
  }
  document.getElementById("loesung").innerHTML = "&nbsp;";
  zeigeBild(ab.bild);
  const merkeSzene = () => navigation?.merke({
    titel: ab.name,
    text: ab.zeilen.slice(0, 2).map(zeile => zeile.text).join(" "),
    bild: bildPfad(ab.bild),
  });
  if (ab.audio && !(await gibtAudio(AUDIOBASIS + ab.zeilen[0].id + ".mp3"))) {
    const wechsel = (ab.bildwechsel || []).slice();
    setzeSpricht({ sprecher: "erzaehlerin", text: ab.name + " (Gesamtaufnahme)" });
    const ok = await spieleDatei(EPBASIS + ab.audio, t => { while (wechsel.length && t >= wechsel[0].t) zeigeBild(wechsel.shift().bild); });
    setzeSpricht(null);
    if (ok) { (ab.bildwechsel || []).forEach(b => zeigeBild(b.bild)); merkeSzene(); return; }
  }
  for (const z of ab.zeilen) {
    pruefeAbbruch();
    (ab.bildwechsel || []).forEach(b => { if (ab.zeilen.indexOf(z) >= 2) zeigeBild(b.bild); });
    await sage(z);
  }
  pruefeAbbruch();
  merkeSzene();
  if (ab.typ === "hindernis") {
    const erste = S.weiter?.abschnitt === ab.id ? S.weiter.nr : 1;
    S.weiter = null;
    for (let i = erste; i <= ab.aufgabe.anzahl; i++) { await aufgabe(ab, i); pruefeAbbruch(); }
  }
}

async function episode() {
  try {
    const ab_hier = S.weiter ? EP.abschnitte.findIndex(ab => ab.id === S.weiter.abschnitt) : 0;
    for (const ab of EP.abschnitte.slice(Math.max(0, ab_hier))) { await abschnitt(ab); pruefeAbbruch(); await warte(500); }
    log("ende", { grund: "fertig" });
  } catch (e) {
    if (!(e instanceof Abbruch)) { console.error(e); log("fehler", { text: String(e) }); }
    log("ende", { grund: "abgebrochen" });
  }
  zeigeEnde();
}

function zeigeEnde() {
  versteckeZaehlbild();
  document.getElementById("fino-hinweis").hidden = true;
  document.getElementById("fino-weiter").hidden = true;
  setzeModus(false); document.getElementById("pille").textContent = "Beendet";
  const ant = S.log.filter(e => e.ereignis === "antwort");
  const erste = ant.filter(e => e.versuch === 1), sofort = erste.filter(e => e.richtig);
  const dauer = S.log[S.log.length - 1].t;
  const schnitt = erste.length ? (erste.reduce((s, e) => s + e.sekunden, 0) / erste.length).toFixed(1).replace(".", ",") : "–";
  const abgebrochen = S.log.some(e => e.grund === "abgebrochen");
  document.getElementById("endeTitel").textContent = projektion && !abgebrochen
    ? (EP.endeTitel || "Geschafft! " + EP.titel) : (abgebrochen ? "Abgebrochen" : "Episode beendet") + " · " + S.kind;
  if (projektion && !abgebrochen && erste.length) {
    window.lern.sterneMerken(MODUL, sofort.length, erste.length);
    const buch = { beste: sofort.length, von: erste.length };
    document.getElementById("endeTitel").textContent += "  " + window.sterneBuch.zeile(buch);
    window.sterneBuch.buehne(window.sterneBuch.stufe(buch), document.getElementById("endeZahlen"), false);
  }
  document.getElementById("endeZahlen").innerHTML =
    `<div class="zahl"><b>${(dauer / 60).toFixed(1).replace(".", ",")}</b><span>Minuten</span></div>` +
    `<div class="zahl"><b>${sofort.length}/${erste.length}</b><span>sofort richtig</span></div>` +
    `<div class="zahl"><b>${schnitt} s</b><span>Ø Antwortzeit</span></div>`;
  document.getElementById("endeNotizen").innerHTML = S.log.filter(e => e.ereignis === "notiz")
    .map(e => `<li>${(e.t / 60).toFixed(1).replace(".", ",")} Min.: ${e.text.replace(/</g, "&lt;")}</li>`).join("");
  document.getElementById("protokoll").value = JSON.stringify({ kind: S.kind, episode: EP.id, startstufe: S.startstufe, log: S.log }, null, 1);
  document.body.classList.remove("fino-aufgabe");
  document.getElementById("ende").hidden = false;
}

/* ---------- Bedienung ---------- */
function starte() {
  if (startButton.disabled) return;
  const kind = document.getElementById("kind").value.trim() || "K00";
  const stufe = parseInt(document.getElementById("stufe").value, 10);
  document.body.classList.toggle("untertitel", projektion || document.getElementById("ut").checked);
  S = { kind, startstufe: stufe, stufe, folge: 0, gestellt: new Set(), log: [], start: performance.now(), abbruch: false,
        zaehlbilder: document.getElementById("zb").checked };
  log("start", { kind, episode: EP.id, stufe });
  if (projektion) {
    S.weiter = gespeichert;
    gespeichert = null;
    document.getElementById("von-vorn").hidden = true;
    window.lern.neueRunde(MODUL);
    window.lern.protokoll("start");
  }
  document.getElementById("start").hidden = true;
  setzeModus(false);
  episode();
}
startButton.addEventListener("click", starte);
let gespeichert = null;
function verwirfStand() {
  gespeichert = null;
  window.lern.merke(MODUL, null);
  starte();
}
document.getElementById("von-vorn").addEventListener("click", verwirfStand);
document.getElementById("fino-weiter").addEventListener("click", () => warteAufWeiter?.());
document.getElementById("block").addEventListener("click", e => {
  const b = e.target.closest("button"); if (!b) return;
  aktion(b.dataset.a, b.dataset.z);
});
function notiz() {
  const f = document.getElementById("notiz"), t = f.value.trim();
  if (!S || !t) return;
  log("notiz", { text: t, ort: document.getElementById("ort").textContent });
  f.value = ""; f.blur(); rueckmeldung("Notiz gespeichert", "var(--meer)");
}
document.getElementById("notizOk").addEventListener("click", notiz);
document.getElementById("notiz").addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); notiz(); } if (e.key === "Escape") e.target.blur(); });
document.getElementById("skip").addEventListener("click", () => stopp && stopp());
function panelUmschalten() {
  document.body.classList.toggle("panel-aus");
  document.documentElement.style.setProperty("--panelhoehe", document.body.classList.contains("panel-aus") ? "0px" : document.getElementById("panel").offsetHeight + "px");
}
document.getElementById("aus").addEventListener("click", panelUmschalten);
document.getElementById("zeigen").addEventListener("click", panelUmschalten);
async function vollbild() {
  try { document.fullscreenElement ? await document.exitFullscreen() : await document.documentElement.requestFullscreen(); }
  catch { rueckmeldung("Vollbild hier nicht erlaubt", "var(--falsch)"); }
}
document.getElementById("voll").addEventListener("click", vollbild);
document.getElementById("abbruch").addEventListener("click", () => { if (!S) return; S.abbruch = true; stopp && stopp(); wartet && wartet({ art: "abbruch" }); });
document.getElementById("kopieren").addEventListener("click", async () => {
  const t = document.getElementById("protokoll");
  try { await navigator.clipboard.writeText(t.value); rueckmeldung("Kopiert", "var(--meer)"); }
  catch { t.select(); rueckmeldung("Bitte mit Cmd+C kopieren", "var(--falsch)"); }
});
document.getElementById("neu").addEventListener("click", () => { document.getElementById("ende").hidden = true; document.getElementById("start").hidden = false; });
document.addEventListener("keydown", e => {
  if (e.target.matches("input, select, textarea") || e.metaKey || e.ctrlKey) return;
  if (projektion && tasterTastatur(e, controller)) return;
  if (!S) return;
  const k = e.key;
  if (/^[0-9]$/.test(k)) aktion(undefined, k);
  else if (k === "Backspace") aktion("loeschen");
  else if (k === "Enter") aktion("ok");
  else if (k === "?" || k === "ß") aktion("weissnicht");
  else if (k === "w" || k === "W") aktion("wiederholen");
  else if (k === "s" || k === "S") stopp && stopp();
  else if (k === "n" || k === "N") { e.preventDefault(); document.getElementById("notiz").focus(); }
  else if (k === "p" || k === "P") panelUmschalten();
  else if (k === "t" || k === "T") document.body.classList.toggle("untertitel");
  else if (k === "f" || k === "F") vollbild();
  else return;
  e.preventDefault();
});
new ResizeObserver(() => { if (!document.body.classList.contains("panel-aus")) document.documentElement.style.setProperty("--panelhoehe", document.getElementById("panel").offsetHeight + "px"); }).observe(document.getElementById("panel"));
setzeModus(false); document.getElementById("pille").textContent = "Bereit";
zeigeBild(ERSTES_BILD);
Promise.all([pruefeBilder(), pruefeSprites(), projektion ? window.lern.stand(MODUL) : null]).then(([, , stand]) => {
  if (stand && EP.abschnitte.some(ab => ab.id === stand.abschnitt)) {
    gespeichert = stand;
    startButton.textContent = "1 · ▲ Grün · Weiterspielen";
    document.getElementById("von-vorn").hidden = false;
  }
  aktuellesBild = null;
  zeigeBild(ERSTES_BILD);
  startButton.disabled = false;
  if (projektion && window.projektorLokal && params.get("start") === "1" && !gespeichert) starte();
});

if (projektion) {
  document.body.classList.add("projektion", "spielansicht");
  document.getElementById("fino-material").append(document.getElementById("zaehlbild"));
  const wiederholen = () => {
    if (wartet) aktion("wiederholen");
    else if (aktuellerTon) aktuellerTon.currentTime = 0;
  };
  document.getElementById("fino-wiederholen").addEventListener("click", wiederholen);
  const tonSchalter = document.getElementById("fino-ton");
  tonSchalter.addEventListener("click", () => {
    tonAn = !tonAn;
    if (aktuellerTon) aktuellerTon.muted = !tonAn;
    tonSchalter.setAttribute("aria-pressed", String(tonAn));
    tonSchalter.textContent = tonAn ? "🔊 Ton an" : "🔇 Ton aus";
  });
  document.getElementById("spielmenue").hidden = false;
  navigation = erstelleSpielmenue({
    zurueckTaste: document.getElementById("spielmenue"),
    tonTaste: tonSchalter,
    wiederholen,
    weiter() {
      if (warteAufWeiter) warteAufWeiter();
      else if (wartet) aktion("weiter");
      else stopp?.();
    },
    kannWiederholen: () => Boolean(wartet || aktuellerTon),
    kannWeiter: () => Boolean(warteAufWeiter || wartet || stopp),
    weiterHinweis: () => warteAufWeiter ? "Der gelbe Stern geht zur nächsten Aufgabe. Das grüne Dreieck blickt zurück."
      : wartet ? "Der gelbe Stern überspringt die aktuelle Aufgabe. Das grüne Dreieck blickt zurück."
      : stopp ? "Der gelbe Stern springt zur nächsten Ansage. Das grüne Dreieck blickt zurück."
      : "Das grüne Dreieck blickt zurück. Das orange Viereck öffnet das Hauptmenü.",
    pausieren() {
      voice.setReady(false);
      pausierterTon = aktuellerTon?.paused === false ? aktuellerTon : null;
      pausierterTon?.pause();
    },
    fortsetzen() {
      voice.setReady(Boolean(wartet));
      const ton = pausierterTon;
      pausierterTon = null;
      if (ton && aktuellerTon === ton) ton.play().catch(() => { if (aktuellerTon === ton) stopp?.(); });
    },
  });
  antwortTasten = farbfelder(document.getElementById("fino-auswahl"), nummer => {
    if (!wartet || navigation.istOffen()) return;
    const taste = antwortTasten[nummer - 1];
    if (taste.disabled) return;
    wartet({ art: "zahl", wert: Number(taste.value) });
  });
  document.getElementById("abbruch").addEventListener("click", () => location.assign("/mathe/"));
  document.getElementById("neu").addEventListener("click", () => location.assign("/mathe/"));
  beobachteProjektor({
    status: neueLernkarte,
    eingabe(befehl) {
      if (/^button:[1-5]$/.test(befehl)) {
        controller(Number(befehl.slice(-1)));
      } else if (befehl === "home") {
        window.lern.protokoll("abbruch");
        location.assign("/");   // "Hauptmenü" gesagt: ganz zum Start
      }
      else if (navigation.istOffen()) return;
      else if (befehl === "ok" && warteAufWeiter) warteAufWeiter();
      else if (befehl.startsWith("sprache:") && wartet) {
        const wert = Number(befehl.slice(8));
        // Jede Zahl zählt, auch eine, die nicht als Antwort angeboten wird; schon abgehakte Zahlen nicht noch einmal.
        if (!antwortTasten.some(taste => Number(taste.value) === wert && taste.disabled)) {
          wartet({ art: "zahl", wert, quelle: "sprache" });
        }
      } else if (befehl.startsWith("answer:") && wartet) {
        eingabeText = befehl.slice(7);
        zeigeEingabe();
        aktion("ok");
      } else if (/^[0-9]$/.test(befehl)) aktion(undefined, befehl);
      else {
        const taste = { ok: "ok", delete: "loeschen", repeat: "wiederholen" }[befehl];
        if (taste) aktion(taste);
      }
    }
  });
}

function controller(nummer) {
  if (navigation.taste(nummer)) return;
  if (nummer === 1 && !document.getElementById("start").hidden) {
    starte();
    return;
  }
  if (nummer === 1 && !document.getElementById("ende").hidden) {
    location.assign("/mathe/");
    return;
  }
  if (nummer === 4 && gespeichert && !document.getElementById("start").hidden) {
    verwirfStand();
    return;
  }
  if (warteAufWeiter && nummer === 4) warteAufWeiter();
  else if (wartet) antwortTasten[nummer - 1].click();
}
