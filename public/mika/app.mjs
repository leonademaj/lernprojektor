import { istMassaufgabe, baueGeld, baueMassband } from "./massbild.mjs";
import { connectAnswerVoice } from "/shared/sprachantwort.mjs";
import { paintMika, paintMikaFinal } from "./lichtsteine.mjs";
import { narrationText, registerActionKey } from "./sprache.mjs";
import { createNarrator } from "./vorlesen.mjs";
import { answerChoices, chapterIndex, deutschFeedback, equationFor, evaluateAnswer, initialRound, istAuswahl, nextRound, solutionFor } from "./spiel.mjs";
import { sprechformen } from "./wortantwort.mjs";

const byId = (id) => document.getElementById(id);
const params = new URLSearchParams(location.search);
const sonderModus = params.get("sonder") === "1";   // Sonderrunde: 10 Extra-Aufgaben für den dritten Stern (sonder.json)
let hatSonder = false;
const mikroModus = () => document.documentElement.dataset.eingabe === "mikro";
const istEinstieg = params.get("runde") === "einstieg" && Boolean(byId("intro-level"));
const datenpfad = istEinstieg ? "./einstieg/" : "./";
const intro = byId("intro");
const game = byId("game");
const finish = byId("finish");
const start = byId("start");
const sound = byId("sound");
const replayAudio = byId("replay-audio");
const choices = byId("answer-choices");
const choiceButtons = [...choices.querySelectorAll("button")];
const advance = byId("continue");
const voice = connectAnswerVoice(choices, (wert) => submitAnswer(wert, "sprache"));
const chapterVideo = byId("chapter-video");
const gameFallbackImg = byId("game-fallback-img");
const finishVideo = byId("finish-video");
const finishFallbackImg = byId("finish-fallback-img");
const stops = [...document.querySelectorAll(".stops li")];

let tasks;
let story;
if (sonderModus && window.lern) { window.lern.merke = () => {}; window.lern.stand = async () => null; }
let recordings = {};
let round = initialRound();
let audio;
let soundEnabled = false;
let soundPreferenceChosen = false;
let lastSpokenParts = [];
let questionParts = [];
let typedAnswer = "";
let currentChapterVideoSrc = "";
let advanceTimer;
let recordedSession;
let vorlauf = false;
let startLaeuft = false;
let vorlaufTimer;
let mikaPhase;
let mikaHintPlaying = false;
let station = null;
// Erzählszenen aus "ablauf": Bild im Vollbild, die Zeilen werden nacheinander vorgelesen und eingeblendet.
let szene = null, szenenSchlange = [], szenenDanach = null, szenenFuer = -1, endeSzenenGespielt = false;
const szenentext = byId("szenentext");
const SPRECHER = { fino: "Fino", mika: "Mika", nora: "Nora", ben: "Ben", opa: "Opa Biber" };
const heim = istEinstieg ? "/" : document.body.dataset.heim || "/";
// Am Folgenende bietet Grün die nächste Folge an, sonst geht es zurück zur Auswahl.
const nachEnde = () => story?.naechste || heim;
const modul = location.pathname.match(/^\/inhalte\/([a-z0-9-]+)\//)?.[1] ?? (location.pathname.includes("muster") ? "muster" : istEinstieg ? "einstieg" : "mika");
const vonVorn = byId("von-vorn");
let gespeichert = null;
let fragezeit = 0;
const mikaLayer = byId("mika-ebene");

// Mika mit Lichtsteinen nur für Rechenaufgaben; Wort-Aufgaben (Deutsch) zeigen die Anzeige im Bild.
function visualMika() {
  return Boolean(story?.illustrationen) && !(typeof tasks !== "undefined" && tasks?.some((t) => t.typ));
}
const rueckmeldung = () => story?.programm === "deutsch2" ? deutschFeedback : undefined;
const narrator = createNarrator(window.speechSynthesis, window.SpeechSynthesisUtterance, (speaking) => {
  replayAudio.classList.toggle("speaking", speaking);
});
const menuTaste = byId("spielmenue");
const navigation = erstelleSpielmenue({
  zurueckTaste: menuTaste,
  tonTaste: sound,
  wiederholen: wiederholeAudio,
  weiter: () => !intro.hidden ? begin() : szene ? naechsteZeile(true) : station ? endeStation() : round.feedback?.advance ? weiterZurNaechstenSzene() : goNext(true),
  kannWiederholen: () => lastSpokenParts.length > 0,
  kannWeiter: () => finish.hidden && Boolean(tasks),
  weiterHinweis: () => !finish.hidden ? "Blättere zurück oder gehe zum Hauptmenü."
    : !game.hidden && !round.feedback?.advance
      ? "Der gelbe Stern überspringt die aktuelle Aufgabe. Das grüne Dreieck blickt zurück."
      : "Der gelbe Stern geht weiter. Das grüne Dreieck blickt zurück.",
  pausieren() {
    voice.setReady(false);
    clearTimeout(advanceTimer);
    clearTimeout(vorlaufTimer);
    stopSpeech();
    chapterVideo.pause();
    finishVideo.pause();
  },
  fortsetzen() {
    if (vorlauf) spieleAuftakt();
    const video = finish.hidden ? chapterVideo : finishVideo;
    if (!video.hidden && intro.hidden) video.play().catch(() => {});
    if (szene) {
      spieleZeile();
      return;
    }
    if (station) {
      spieleStation();
      return;
    }
    if (mikaHintPlaying) {
      spielHinweis();
      return;
    }
    if (visualMika() && !game.hidden) {
      if (mikaPhase) mikaAbschnitt(mikaPhase);
      else speak(questionParts);
      return;
    }
    if (round.feedback?.kind === "correct") advanceTimer = setTimeout(goNext, 3000);
    else if (!game.hidden && !choices.hidden) speak(round.feedback?.text ?? questionParts);
  },
});

function updateSoundUI() {
  document.documentElement.dataset.ton = soundEnabled ? "an" : "aus";
  sound.setAttribute("aria-pressed", String(soundEnabled));
  sound.textContent = soundEnabled ? "Ton an" : "Ton aus";
  replayAudio.hidden = !soundEnabled || !lastSpokenParts.length ||
    (!lastSpokenParts.every((text) => recordings[text]) && !narrator.hasVoice());
}

async function enableSound() {
  if (soundEnabled) return;
  const AudioCtx = window.AudioContext ?? window.webkitAudioContext;
  if (AudioCtx) {
    try {
      audio ??= new AudioCtx();
      if (audio.state !== "running") await audio.resume();
    } catch {
      // Fallback falls blockiert
    }
  }
  soundEnabled = true;
  updateSoundUI();
}

function stopSpeech() {
  const session = recordedSession;
  recordedSession = null;
  if (session) {
    clearTimeout(session.timer);
    session.player?.pause();
    replayAudio.classList.remove("speaking");
  }
  narrator.stop();
}

// Sätze ohne Aufnahme merkt sich der Pi, vertonen.sh holt sie beim nächsten Lauf nach.
const gemeldet = new Set();
// Lob nach richtigen Antworten: reihum ein Satz aus geschichte.lob, sonst "Richtig!".
function lobFuer(position) {
  if (mikroModus()) return "";   // Mikrofon: statt Lobtext gibt es die Jubel-Animation
  return story?.lob?.length ? story.lob[position % story.lob.length] : "Richtig!";
}
function meldeLuecken(parts, gefunden) {
  if (!window.projektorLokal) return;
  parts.forEach((text, i) => {
    if (gefunden[i] || gemeldet.has(text) || text.length > 300) return;
    gemeldet.add(text);
    fetch("/api/fehlt", { method: "POST", keepalive: true, headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, modul }) }).catch(() => {});
  });
}

function speak(content, after = () => {
  voice.setReady(!game.hidden && !choices.hidden && !navigation.istOffen());
}, delay = 0) {
  voice.setReady(false);
  stopSpeech();
  lastSpokenParts = (Array.isArray(content) ? content : [content]).filter(Boolean).map(narrationText);
  updateSoundUI();
  if (!soundEnabled) {
    after();
    return;
  }
  const parts = lastSpokenParts;
  // Ein Eintrag in narration.json ist eine Datei oder eine Liste von Dateien, die nacheinander laufen.
  const gefunden = parts.map((text) => recordings[text]);
  if (!gefunden.length || gefunden.some((path) => !path || (Array.isArray(path) && !path.length))) {
    meldeLuecken(parts, gefunden);
    narrator.play(parts, after, delay);
    return;
  }
  const paths = gefunden.flat();

  const session = { timer: null, player: null };
  recordedSession = session;
  function read(index) {
    if (recordedSession !== session) return;
    if (index === paths.length) {
      stopSpeech();
      after();
      return;
    }
    const player = new Audio(paths[index]);
    session.player = player;
    player.addEventListener("ended", () => read(index + 1), { once: true });
    const fallback = () => {
      if (recordedSession !== session) return;
      stopSpeech();
      narrator.play(parts.slice(Math.min(index, parts.length - 1)), after);
    };
    player.addEventListener("error", fallback, { once: true });
    replayAudio.classList.add("speaking");
    player.play().catch(fallback);
  }
  session.timer = setTimeout(() => read(0), delay);
}

function playToneSequence(notes, type = "sine", volume = 0.085) {
  if (!soundEnabled || !audio || audio.state !== "running") return;
  const now = audio.currentTime;
  for (const [index, [frequency, duration, delay]] of notes.entries()) {
    const time = now + (delay ?? index * 0.1);
    const oscillator = audio.createOscillator();
    const gain = audio.createGain();
    oscillator.type = type;
    oscillator.frequency.value = frequency;
    gain.gain.setValueAtTime(0.0001, time);
    gain.gain.exponentialRampToValueAtTime(volume, time + 0.02);
    gain.gain.exponentialRampToValueAtTime(0.0001, time + duration);
    oscillator.connect(gain).connect(audio.destination);
    oscillator.start(time);
    oscillator.stop(time + duration + 0.02);
  }
}

function playEffect(kind) {
  if (kind === "correct") {
    playToneSequence([
      [523.25, 0.25, 0],
      [659.25, 0.25, 0.095],
      [783.99, 0.35, 0.19],
    ]);
  } else if (kind === "hint" || kind === "solution") {
    playToneSequence([
      [440.0, 0.22, 0],
      [392.0, 0.3, 0.14],
    ], "triangle", 0.06);
  } else if (kind === "retry") {
    playToneSequence([[330.0, 0.18, 0]], "sine", 0.05);
  } else if (kind === "finale") {
    playToneSequence([
      [523.25, 0.22, 0],
      [659.25, 0.22, 0.11],
      [783.99, 0.22, 0.22],
      [1046.5, 0.55, 0.33],
    ]);
  }
}

/** Jeder verdiente Stern bekommt einen eigenen hellen Ton nach der Fanfare; drei Sterne enden mit einem Glitzerlauf. */
function sternenFanfare(n) {
  const noten = [[783.99, 0.3], [987.77, 0.3], [1318.51, 0.7]];
  playToneSequence(noten.slice(0, Math.max(0, Math.min(3, n))).map(([f, d], i) => [f, d, 0.9 + i * 0.55]), "sine", 0.08);
  if (n >= 3) playToneSequence([1568, 1760, 2093, 2349, 2637].map((f, i) => [f, 0.18, 2.7 + i * 0.09]), "triangle", 0.04);
}

function setStageMedia(videoEl, fallbackImgEl, src) {
  if (!src || window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    videoEl.hidden = true;
    videoEl.pause();
    fallbackImgEl.hidden = false;
    return;
  }

  videoEl.onerror = () => {
    videoEl.hidden = true;
    fallbackImgEl.hidden = false;
  };

  videoEl.onloadeddata = () => {
    if (videoEl.parentElement.closest("[hidden]")) return;
    fallbackImgEl.hidden = true;
    videoEl.hidden = false;
    if (navigation.istOffen()) return;
    videoEl.play().catch(() => {
      if (videoEl.getAttribute("src") !== src) return;
      videoEl.hidden = true;
      fallbackImgEl.hidden = false;
    });
  };

  if (videoEl.getAttribute("src") !== src) {
    fallbackImgEl.hidden = false;
    videoEl.hidden = true;
    videoEl.src = src;
    videoEl.load();
  } else if (!videoEl.hidden) {
    videoEl.play().catch(() => {});
  }
}

function setRoute(current, complete = false) {
  for (const [index, stop] of stops.entries()) {
    if (index === current) stop.setAttribute("aria-current", "step");
    else stop.removeAttribute("aria-current");
  }
  byId("route-summary").textContent = complete ? "Alle Stationen geschafft!" :
    current < 0 ? `${stops.length} Stationen · ${tasks.length} Aufgaben` :
    `Station ${current + 1} von ${stops.length}`;
}

function starCount(number) {
  return `${number} ${number === 1 ? "Stern" : "Sterne"}`;
}

function zeigePunktebild(task, geloest) {
  const bild = byId("punktebild");
  const addition = task.op === "+";
  const anzahl = geloest ? solutionFor(task) : addition ? task.a + task.b : task.a;
  const seil = task.einheit === "m";
  bild.dataset.material = seil ? "seil" : visualMika() ? "lichtstein" : "punkte";
  const titel = document.createElement("p");
  titel.textContent = geloest ? (task.ergebnis ?? "") : [
    seil ? "Jedes Kästchen steht für 1 Meter." : "Ein volles Feld hat 10.",
    addition ? "Gelb kommt dazu." : "Durchgestrichen geht weg.",
  ].join(" ");
  bild.setAttribute("role", "img");
  const einheit = seil ? "Meter" : visualMika() ? "Lichtsteine" : "Punkte";
  bild.setAttribute("aria-label", geloest ? `${anzahl} ${einheit}`
    : `${task.a} ${einheit}. ${task.b} ${addition ? "kommen dazu" : "gehen weg"}.`);
  bild.replaceChildren(titel);
  const felder = document.createElement("div");
  felder.className = "punktefelder";
  felder.setAttribute("aria-hidden", "true");
  for (let start = 0; start < anzahl; start += 10) {
    const feld = document.createElement("div");
    feld.className = "zehnerfeld";
    for (let index = start; index < start + 10; index++) {
      const punkt = document.createElement("span");
      if (index < anzahl) {
        punkt.className = "belegt";
        if (!geloest && addition && index >= task.a) punkt.classList.add("dazu");
        const ganzesFach = task.b % 10 === 0;
        if (!geloest && !addition && (ganzesFach ? index < task.b : index >= task.a - task.b)) {
          punkt.classList.add("weg");
        }
      }
      feld.append(punkt);
    }
    felder.append(feld);
  }
  bild.append(felder);
  bild.hidden = false;
}

function zeigeMusterbild(task, geloest, hilfe) {
  const bild = byId("punktebild");
  const schritt = task.schritte[0];
  const sprung = `${schritt < 0 ? "−" : "+"}${Math.abs(schritt)}`;
  const zahlen = [...task.folge, geloest ? solutionFor(task) : null];
  bild.classList.add("musterbild");
  bild.setAttribute("role", "img");
  bild.setAttribute("aria-label", zahlen.map((zahl) => zahl ?? "Welche Zahl fehlt?").join(" → ") +
    (hilfe ? `. Schritt: ${sprung}.` : ""));
  bild.replaceChildren(...zahlen.map((zahl, index) => {
    const karte = document.createElement("span");
    karte.className = "muster-karte";
    if (zahl === null) karte.classList.add("muster-luecke");
    if (geloest && index === zahlen.length - 1) karte.classList.add("muster-ergebnis");
    karte.textContent = zahl ?? "?";
    if (!index) return karte;

    const feld = document.createElement("span");
    feld.className = "muster-schritt";
    const pfeil = document.createElement("span");
    pfeil.className = "muster-pfeil";
    const label = document.createElement("small");
    if (hilfe) label.textContent = sprung;
    pfeil.append(label, "→");
    feld.append(pfeil, karte);
    return feld;
  }));
  bild.hidden = false;
}

// Zahlen auf Schildern im Bild (Nora): Lage der Schilder in Anteilen der Bildbreite.
function tellerEbene(bild, klasse = "teller-ebene") {
  const art = bild.parentElement;
  let ebene = art.querySelector(`:scope > .${klasse}`);
  if (!ebene) {
    ebene = document.createElement("div");
    ebene.className = klasse;
    ebene.setAttribute("aria-hidden", "true");
    art.append(ebene);
    const lege = () => {
      const breite = Math.min(art.clientWidth, art.clientHeight * 16 / 9);
      Object.assign(ebene.style, {
        left: `${(art.clientWidth - breite) / 2}px`, top: `${(art.clientHeight - breite * 9 / 16) / 2}px`,
        width: `${breite}px`, height: `${breite * 9 / 16}px`,
      });
    };
    new ResizeObserver(lege).observe(art);
    lege();
  }
  return ebene;
}

// Deutsch: Wort oder Satz groß in der Textfläche des Bildes (`feld` = [x, y, Breite, Höhe] in Anteilen des Bildes).
// "_" ist eine Lücke, "·" trennt die Wörter einer Liste. Die Lösung füllt die Lücke, sobald die Aufgabe gelöst ist.
function zeigeAnzeige(task, geloest = false) {
  const ebene = tellerEbene(gameFallbackImg, "anzeige-ebene");
  ebene.replaceChildren();
  if (!task.anzeige || !task.feld) {
    ebene.hidden = true;
    return;
  }
  ebene.hidden = false;
  const [x, y, breite, hoehe] = task.feld;
  const feld = document.createElement("div");
  feld.className = "anzeige-feld";
  feld.style.cssText = `left:${x * 100}%;top:${y * 100}%;width:${breite * 100}%;height:${hoehe * 100}%`;
  const text = String(task.anzeige);
  if (geloest && Array.isArray(task.silben)) {
    // Silbenbögen: jede Silbe sitzt in einem Bogen, so sieht man das Klatschen.
    const silben = document.createElement("p");
    silben.className = "silben";
    for (const silbe of task.silben) {
      const bogen = document.createElement("span");
      bogen.className = "silbenbogen";
      bogen.textContent = silbe;
      silben.append(bogen);
    }
    feld.append(silben);
    feld.setAttribute("role", "img");
    feld.setAttribute("aria-label", task.silben.join(", "));
    ebene.append(feld);
    const passeSilben = () => passeSchrift(feld, ebene);
    passeSilben();
    requestAnimationFrame(passeSilben);
    return;
  }
  const woerter = text.includes("·") ? text.split("·").map((t) => t.trim()) : null;
  const fuelle = (t) => {
    const teile = t.split(/(_+)/);
    return teile.map((teil) => {
      if (!/^_+$/.test(teil)) return teil;
      const luecke = document.createElement("span");
      luecke.className = "anzeige-luecke";
      const antwort = istAuswahl(task) ? task.loesung : "";
      luecke.textContent = geloest && istAuswahl(task) && antwort.length <= 12 ? antwort : "";
      if (geloest && luecke.textContent) luecke.classList.add("gefuellt");
      return luecke;
    });
  };
  if (woerter) {
    const liste = document.createElement("ul");
    for (const w of woerter) {
      const li = document.createElement("li");
      li.append(...fuelle(w));
      liste.append(li);
    }
    // Breite Felder mit vielen Wörtern: zwei Spalten, damit die Schrift größer bleibt.
    if (woerter.length >= 4 && breite / hoehe > 1.1) liste.classList.add("zweispaltig");
    feld.append(liste);
  } else {
    const p = document.createElement("p");
    p.append(...fuelle(text));
    if (!text.trim().includes(" ")) p.style.whiteSpace = "nowrap";   // einzelnes Wort mit Lücke bleibt in einer Zeile
    feld.append(p);
  }
  feld.setAttribute("role", "img");
  feld.setAttribute("aria-label", text.replaceAll("_", "Lücke"));
  ebene.append(feld);
  const passe = () => passeSchrift(feld, ebene);
  passe();
  requestAnimationFrame(passe);
  anzeigeBeobachter?.disconnect();
  if (window.ResizeObserver) {
    anzeigeBeobachter = new ResizeObserver(passe);
    anzeigeBeobachter.observe(ebene);
  }
}

let anzeigeBeobachter = null;
let gefeiert = "";

/** Mikrofon-Modus: ohne Text, dafür ein großer springender Stern mit Ringen und Funken, der Lust auf die nächste Aufgabe macht. */
function jubel() {
  const alt = document.querySelector(".jubel");
  alt?.remove();
  const b = document.createElement("div");
  b.className = "jubel";
  b.setAttribute("aria-hidden", "true");
  b.innerHTML = '<i class="ring r1"></i><i class="ring r2"></i><i class="ring r3"></i><b class="grossstern">★</b>';
  const farben = ["#f3b81f", "#ff8fb1", "#7fd1ff", "#9be58f", "#ffe27a"];
  for (let i = 0; i < 14; i++) {
    const f = document.createElement("u");
    f.textContent = i % 2 ? "✦" : "★";
    const winkel = (i / 14) * 2 * Math.PI;
    f.style.cssText = `--dx:${Math.round(Math.cos(winkel) * 34)}vmin;--dy:${Math.round(Math.sin(winkel) * 34)}vmin;color:${farben[i % farben.length]}`;
    b.append(f);
  }
  document.body.append(b);
  setTimeout(() => b.remove(), 2400);
}

/** Kurzer Sternenregen bei einer richtigen Antwort (ohne Bewegung, wenn das System sie abschaltet). */
function feiere() {
  if (window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) return;
  if (mikroModus()) jubel();
  const ebene = tellerEbene(gameFallbackImg, "konfetti-ebene");
  ebene.replaceChildren();
  const farben = ["#f4c542", "#e8743b", "#4aa56b", "#4f86c6", "#d9534f"];
  for (let i = 0; i < 18; i++) {
    const stern = document.createElement("span");
    stern.textContent = i % 3 === 0 ? "✦" : "★";
    stern.style.cssText = `left:${6 + Math.random() * 88}%;color:${farben[i % farben.length]};animation-delay:${(Math.random() * 0.5).toFixed(2)}s;font-size:${(2.6 + Math.random() * 2.6).toFixed(1)}cqw`;
    ebene.append(stern);
  }
  setTimeout(() => ebene.replaceChildren(), 2600);
}

function zeigeMass(task, geloest) {
  const ebene = tellerEbene(gameFallbackImg, "mass-ebene");
  ebene.replaceChildren();
  ebene.hidden = !task;
  if (!task) return;
  const ergebnis = solutionFor(task);
  ebene.append(["m", "cm"].includes(task.einheit) ? baueMassband(task, geloest, ergebnis) : baueGeld(task, geloest, ergebnis));
}

/** Größte Schrift, bei der der Text noch ganz in sein Feld passt (höchstens 13 % der Bildhöhe, damit einzelne Wörter nicht überladen wirken). */
function passeSchrift(feld, ebene) {
  const inhalt = feld.firstElementChild;
  const stil = getComputedStyle(feld);
  const breiteMax = feld.clientWidth - parseFloat(stil.paddingLeft) - parseFloat(stil.paddingRight);
  const hoeheMax = feld.clientHeight - parseFloat(stil.paddingTop) - parseFloat(stil.paddingBottom);
  if (!inhalt || breiteMax <= 0 || hoeheMax <= 0) return;
  let klein = 8, gross = Math.min(hoeheMax, ebene.clientHeight * 0.13);
  const passt = (px) => {
    feld.style.fontSize = `${px}px`;
    return inhalt.scrollWidth <= breiteMax + 1 && inhalt.offsetHeight <= hoeheMax + 1;
  };
  if (passt(gross)) return;
  for (let i = 0; i < 12; i++) {
    const mitte = (klein + gross) / 2;
    if (passt(mitte)) klein = mitte; else gross = mitte;
  }
  feld.style.fontSize = `${klein}px`;
}

function zeigeTeller(bild, teller, werte, { ergebnis = false, schritt = "" } = {}) {
  const ebene = tellerEbene(bild);
  ebene.replaceChildren();
  ebene.hidden = !teller;
  if (!teller) return;
  teller.forEach(([x, y, r, groesse], index) => {
    const feld = document.createElement("span");
    feld.className = "teller";
    if (werte[index] == null) feld.classList.add("teller-frage");
    else if (ergebnis && index === teller.length - 1) feld.classList.add("teller-ergebnis");
    feld.style.cssText = `left:${x * 100}%;top:${y * 100}%;width:${r * 200}%;font-size:${groesse ?? r * 2 * 52}cqw`;
    feld.textContent = werte[index] ?? "?";
    ebene.append(feld);
  });
  if (schritt) {
    for (let i = 0; i < teller.length - 1; i += 1) {
      const chip = document.createElement("span");
      chip.className = "teller-schritt";
      chip.style.cssText = `left:${(teller[i][0] + teller[i + 1][0]) * 50}%;top:${(teller[i][1] + teller[i + 1][1]) * 50}%`;
      chip.textContent = schritt;
      ebene.append(chip);
    }
  }
}

function showQuestion() {
  const task = tasks[round.position];
  if (task.szenenVor?.length && szenenFuer !== round.position) {
    szenenFuer = round.position;
    spieleSzenen(task.szenenVor, showQuestion);
    return;
  }
  const chapter = chapterIndex(story.kapitel, round.position);
  const place = story.kapitel[chapter];
  const auftakt = round.position === place.ab ? place.auftakt : "";
  const sceneText = [auftakt, task.szene].filter(Boolean).join(" ");
  if (round.position > 0) window.lern.merke(modul, { position: round.position, stars: round.stars });
  fragezeit = performance.now();
  mikaPhase = null;
  mikaHintPlaying = false;
  // Neue Station: erst nur Bild und Stimme, wie bei Fino.
  station = soundEnabled && round.position > 0 && round.position === place.ab && auftakt ? auftakt : null;
  document.body.classList.toggle("erzaehlt", Boolean(station));

  byId("chapter").textContent = place.titel;
  const nummer = byId("question-number");
  nummer.textContent = `Aufgabe ${round.position + 1} von ${tasks.length} `;
  const punkte = document.createElement("span");
  punkte.className = "fortschrittspunkte";
  punkte.setAttribute("aria-hidden", "true");
  punkte.textContent = tasks.map((_, i) => (i < round.position ? "●" : i === round.position ? "◉" : "○")).join(" ");
  nummer.append(punkte);
  byId("scene").textContent = visualMika() || task.folge ? task.szene : sceneText;
  byId("question").textContent = task.frage;
  const werte = answerChoices(task);
  choiceButtons.forEach((button, index) => {
    button.hidden = index >= werte.length;
    delete button.dataset.woerter;
    button.classList.remove("wortkarte");
    button.querySelector("strong").style.fontSize = "";
  });
  werte.forEach((value, index) => {
    const button = choiceButtons[index];
    const text = istAuswahl(task) ? task.optionen[index] : `${value}${task.einheit ? ` ${task.einheit}` : ""}`;
    button.value = String(value);
    button.querySelector("strong").textContent = text;
    button.setAttribute("aria-label", `${button.querySelector("span").textContent}: ${text}`);
    if (istAuswahl(task)) {
      button.dataset.woerter = JSON.stringify(sprechformen(task.optionen[index]));
      button.classList.add("wortkarte");
      // Lange Wörter bekommen eine kleinere Schrift, damit sie ganz auf die Karte passen.
      const laenge = Math.max(...text.split(" ").map((w) => w.length));
      if (laenge > 5) button.querySelector("strong").style.fontSize = `${Math.max(1.5, 17 / laenge).toFixed(2)}vmin`;
    }
    button.disabled = false;
  });
  zeigeAnzeige(task);
  byId("stars").textContent = starCount(round.stars);
  game.dataset.chapter = chapter;
  game.dataset.karte = task.karte ?? "";
  setRoute(chapter);
  renderFeedback();

  if (task.bild || place.bild) gameFallbackImg.src = task.bild || place.bild;
  if (visualMika()) {
    mikaLayer.hidden = Boolean(station) || istMassaufgabe(task);
    paintMika(mikaLayer, task);
  }
  const chapterVideoSrc = place.video ?? "";
  if (currentChapterVideoSrc !== chapterVideoSrc) {
    currentChapterVideoSrc = chapterVideoSrc;
    setStageMedia(chapterVideo, gameFallbackImg, currentChapterVideoSrc);
  }

  const vorweg = round.position > 0 ? "" : auftakt;
  questionParts = visualMika()
    ? [vorweg, task.szene, task.frage].filter(Boolean)
    : task.folge ? [`${[vorweg, task.szene].filter(Boolean).join(" ")} Die Zahlen sind: ${task.folge.join(", ")}.`, task.frage]
    : round.position === 0 && !story.bild_intro ? [story.start, sceneText, task.frage] : [sceneText, task.frage];
  if (station) spieleStation();
  else speak(questionParts);
  byId("chapter").focus({ preventScroll: true });
}

function spieleSzenen(liste, danach) {
  szenenSchlange = [...liste];
  szenenDanach = danach;
  clearTimeout(advanceTimer);
  voice.setReady(false);
  naechsteSzene();
}

function naechsteSzene() {
  const neu = szenenSchlange.shift();
  if (!neu) {
    const danach = szenenDanach;
    beendeSzenen();
    danach?.();
    return;
  }
  szene = { ...neu, nr: 0 };
  station = szene.zeilen.map((zeile) => zeile.text);
  document.body.classList.add("erzaehlt");
  mikaLayer.hidden = true;
  zeigeTeller(gameFallbackImg, null, []);
  byId("punktebild").hidden = true;
  gameFallbackImg.hidden = false;
  chapterVideo.pause();
  chapterVideo.hidden = true;
  currentChapterVideoSrc = "";
  if (szene.bild) gameFallbackImg.src = szene.bild;
  spieleZeile();
}

function beendeSzenen() {
  szene = null;
  szenenSchlange = [];
  szenenDanach = null;
  station = null;
  szenentext.hidden = true;
  document.body.classList.remove("erzaehlt");
}

function spieleZeile() {
  if (!szene) return;
  clearTimeout(advanceTimer);
  const zeile = szene.zeilen[szene.nr];
  const name = SPRECHER[zeile.sprecher];
  szenentext.replaceChildren(...(name ? [Object.assign(document.createElement("b"), { textContent: `${name}: ` })] : []), zeile.text);
  szenentext.dataset.sprecher = zeile.sprecher ?? "erzaehler";
  szenentext.hidden = false;
  const hatTon = soundEnabled && Boolean(recordings[narrationText(zeile.text)]);
  szenentext.toggleAttribute("data-ohne-ton", !hatTon);
  const aktuelle = szene;
  const weiter = () => { if (szene === aktuelle && !navigation.istOffen()) naechsteZeile(); };
  advanceTimer = setTimeout(weiter, hatTon ? 20000 : Math.max(3500, zeile.text.length * 95));
  const beginn = Date.now();
  speak(zeile.text, () => {
    if (!(hatTon || (soundEnabled && Date.now() - beginn > 1500))) return;
    clearTimeout(advanceTimer);
    advanceTimer = setTimeout(weiter, 1100);
  });
}

function naechsteZeile(ueberspringen = false) {
  if (!szene || navigation.istOffen()) return;
  clearTimeout(advanceTimer);
  stopSpeech();
  szene.nr += 1;
  if (szene.nr < szene.zeilen.length) spieleZeile();
  else naechsteSzene();
}

function spieleStation() {
  if (szene) return spieleZeile();
  clearTimeout(advanceTimer);
  // Ohne Aufnahme bleibt die Szene so lange stehen, wie man zum Lesen braucht.
  const texte = (Array.isArray(station) ? station : [station]).filter(Boolean);
  const hatTon = soundEnabled && texte.every((text) => recordings[narrationText(text)]);
  const lesezeit = Math.max(6000, texte.join(" ").length * 90);
  advanceTimer = setTimeout(endeStation, hatTon ? 15000 : lesezeit);
  const beginn = Date.now();
  speak(station, () => {
    if (hatTon || Date.now() - beginn > 3000) endeStation();
  });
}

function endeStation() {
  if (!station || navigation.istOffen()) return;
  if (szene) return naechsteZeile(true);
  clearTimeout(advanceTimer);
  station = null;
  fragezeit = performance.now();
  document.body.classList.remove("erzaehlt");
  if (visualMika()) mikaLayer.hidden = false;
  speak(questionParts);
}

function renderFeedback() {
  const result = round.feedback;
  const feedback = byId("feedback");
  feedback.dataset.kind = result?.kind ?? "";
  const task = tasks[round.position];
  const transition = mikaPhase === "transition";
  feedback.textContent = transition ? task.uebergang.text : result?.kind === "correct"
    ? [lobFuer(round.position), visualMika() ? "" : task.ergebnis].filter(Boolean).join(" ")
    : result?.kind === "solution" ? [task.weg, !visualMika() && task.ergebnis].filter(Boolean).join(" ")
    : result?.hint || result?.text || "";
  byId("question").textContent = transition ? "" : task.frage;
  byId("scene").hidden = transition;
  byId("stars").textContent = starCount(round.stars);
  choices.hidden = Boolean(result?.advance);
  advance.hidden = !result?.advance;
  const weiter = round.position === tasks.length - 1 ? story.weiter_letzte ?? "Abschließen" : "Weiter";
  advance.textContent = `4 · ★ Gelb · ${weiter}`;
  const equation = byId("equation");
  equation.hidden = Boolean(task.folge) || Boolean(task.typ) || transition;
  const geloest = Boolean(result?.advance);
  if (result?.kind === "correct" && gefeiert !== `${modul}:${round.position}`) {
    gefeiert = `${modul}:${round.position}`;
    feiere();
  }
  if (task.typ) zeigeAnzeige(task, geloest);
  zeigeMass(istMassaufgabe(task) && !transition ? task : null, geloest);
  if (!task.folge) {
    equation.textContent = equationFor(task, geloest) + (geloest && task.einheit ? ` ${task.einheit}` : "");
  }
  if (task.teller) {
    byId("punktebild").hidden = true;
    const schritt = task.schritte[0];
    zeigeTeller(gameFallbackImg, task.teller, [...task.folge, geloest ? solutionFor(task) : null],
      { ergebnis: geloest, schritt: round.failures > 0 ? `${schritt < 0 ? "−" : "+"}${Math.abs(schritt)}` : "" });
  } else {
    zeigeTeller(gameFallbackImg, null, []);
  }
  if (task.teller) { /* Zahlen stehen im Bild */ }
  else if (task.folge) zeigeMusterbild(task, geloest, round.failures > 0);
  else if (istMassaufgabe(task)) byId("punktebild").hidden = true;   // Münzen, Scheine oder Maßband liegen über dem Bild
  else if (visualMika() || istEinstieg) {
    const bild = byId("punktebild");
    if (transition || task.feld) bild.hidden = true;
    else zeigePunktebild(task, geloest && mikaPhase !== "solution");
  }
}

function spieleAuftakt() {
  clearTimeout(vorlaufTimer);
  // Ohne Aufnahme (neuer Text, keine Sprachausgabe) bleibt das Bild so lange stehen, wie man zum Lesen braucht.
  const hatTon = soundEnabled && Boolean(recordings[narrationText(story.start)]);
  const lesezeit = Math.max(7000, story.start.length * 90);
  vorlaufTimer = setTimeout(starteAufgaben, hatTon ? 25000 : lesezeit);
  const beginn = Date.now();
  speak(story.start, () => {
    if (hatTon || Date.now() - beginn > 3000) starteAufgaben();
  });
}

async function begin() {
  if (!tasks || !story || !game.hidden || startLaeuft) return;
  if (vorlauf) {
    starteAufgaben();
    return;
  }
  startLaeuft = true;
  if (!soundPreferenceChosen) await enableSound();
  startLaeuft = false;
  if (story.bild_intro && !gespeichert && !story.ablauf) {
    vorlauf = true;
    start.textContent = "1 · ▲ Grün · Weiter zu den Aufgaben";
    document.body.classList.add("erzaehlt");
    spieleAuftakt();
  } else starteAufgaben();
}

function starteAufgaben() {
  if (!game.hidden || navigation.istOffen()) return;
  vorlauf = false;
  szenenFuer = -1;
  endeSzenenGespielt = false;
  beendeSzenen();
  clearTimeout(vorlaufTimer);
  clearTimeout(advanceTimer);
  finishVideo.pause();
  round = { ...initialRound(), ...gespeichert };
  gespeichert = null;
  vonVorn.hidden = true;
  window.lern.neueRunde(modul);
  window.lern.protokoll("start", { aufgabe: round.position + 1 });
  navigation.reset();
  currentChapterVideoSrc = "";
  typedAnswer = "";
  intro.hidden = true;
  finish.hidden = true;
  game.hidden = false;
  showQuestion();
  window.scrollTo(0, 0);
}

start.addEventListener("click", begin);

function verwirfStand() {
  gespeichert = null;
  vonVorn.hidden = true;
  window.lern.merke(modul, null);
  begin();
}
vonVorn.addEventListener("click", verwirfStand);
byId("restart").addEventListener("click", () => location.assign(nachEnde()));

function spielHinweis() {
  const givenRound = round;
  const ready = () => {
    if (round !== givenRound || navigation.istOffen()) return;
    clearTimeout(advanceTimer);
    mikaHintPlaying = false;
    voice.setReady(true);
  };
  mikaHintPlaying = true;
  clearTimeout(advanceTimer);
  advanceTimer = setTimeout(ready, 12000);
  speak(visualMika() ? round.feedback.hint : round.feedback.text, ready);
}

function mikaAbschnitt(phase) {
  const task = tasks[round.position];
  const givenRound = round;
  mikaPhase = phase;
  clearTimeout(advanceTimer);
  const transition = phase === "transition";
  document.body.classList.toggle("erzaehlt", transition && soundEnabled);
  if (transition) {
    gameFallbackImg.src = task.uebergang.bild;
  }
  paintMika(mikaLayer, task, phase);
  renderFeedback();

  const progress = () => {
    if (givenRound !== round || phase !== mikaPhase || navigation.istOffen()) return;
    if (phase === "solution") mikaAbschnitt("result");
    // Nach dem Lösungsweg wartet das Spiel auf Gelb, wie bei Fino und Nora.
    else if (phase === "result" && round.feedback?.kind === "solution" && !mikroModus()) return;
    else if (!transition && task.uebergang) mikaAbschnitt("transition");
    else goNext();
  };
  const words = phase === "solution" ? task.weg : transition ? task.uebergang.text
    : round.feedback?.kind === "correct" && story.lob?.length ? [lobFuer(round.position), task.ergebnis] : task.ergebnis;
  const minimum = phase === "result" ? 3800 : 2800;
  const started = performance.now();
  if (words && soundEnabled) {
    advanceTimer = setTimeout(progress, 12000);
    speak(words, () => {
      clearTimeout(advanceTimer);
      advanceTimer = setTimeout(progress, Math.max(450, minimum - (performance.now() - started)));
    });
  } else {
    stopSpeech();
    advanceTimer = setTimeout(progress, minimum);
  }
}

function submitAnswer(input, eingabe = "taste") {
  if (navigation.istOffen() || game.hidden || choices.hidden || station || mikaHintPlaying || input === "") return false;
  const choice = choiceButtons.find((button) => Number(button.value) === Number(input));
  if (choice?.disabled) return false;
  const next = evaluateAnswer(round, tasks[round.position], String(input), rueckmeldung());
  if (next === round) return false;
  round = next;
  typedAnswer = "";
  const { kind } = round.feedback;
  if (kind !== "retry") {
    window.lern.protokoll("antwort", {
      aufgabe: round.position + 1, versuch: round.failures + (kind === "correct" ? 1 : 0),
      richtig: kind === "correct", eingabe, sekunden: Math.round((performance.now() - fragezeit) / 100) / 10,
    });
    fragezeit = performance.now();
  }
  if (visualMika()) {
    renderFeedback();
    if (round.feedback.kind === "hint") {
      if (choice) choice.disabled = true;
      spielHinweis();
    } else if (round.feedback.kind === "correct") {
      playEffect("correct");
      mikaAbschnitt("result");
    } else if (round.feedback.kind === "solution") mikaAbschnitt("solution");
    else speak(round.feedback.text);
    byId("chapter").focus({ preventScroll: true });
    return true;
  }
  if (round.feedback.kind === "hint" && choice) choice.disabled = true;
  renderFeedback();
  playEffect(round.feedback.kind);
  if (round.feedback.kind === "hint") {
    spielHinweis();
    byId("chapter").focus({ preventScroll: true });
    return true;
  }
  const completed = round;
  if (completed.feedback.kind === "correct") {
    const proceed = () => { if (round === completed) goNext(); };
    advanceTimer = setTimeout(proceed, 12000);
    const outcome = tasks[round.position].ergebnis;
    speak(outcome ? [lobFuer(round.position), outcome] : completed.feedback.text, () => {
      if (round !== completed) return;
      clearTimeout(advanceTimer);
      advanceTimer = setTimeout(proceed, 3000);
    }, 480);
  } else {
    const task = tasks[round.position];
    const parts = task.folge && completed.feedback.kind === "solution"
      ? [task.weg, task.ergebnis]
      : completed.feedback.text;
    speak(parts, mikroModus() ? () => {
      clearTimeout(advanceTimer);
      advanceTimer = setTimeout(() => { if (round === completed) goNext(); }, 2500);
    } : undefined, 480);
  }
  if (round.feedback.advance && !mikroModus()) advance.focus();
  else byId("chapter").focus({ preventScroll: true });
  return true;
}

for (const button of choiceButtons) {
  button.addEventListener("click", () => submitAnswer(button.value));
}

function goNext(ueberspringen = false) {
  if (game.hidden || navigation.istOffen()) return;
  clearTimeout(advanceTimer);
  mikaHintPlaying = false;
  mikaPhase = null;
  const next = nextRound(round, ueberspringen);
  if (next === round) return;
  if (ueberspringen && !round.feedback?.advance) window.lern.protokoll("uebersprungen", { aufgabe: round.position + 1 });
  station = null;
  document.body.classList.remove("erzaehlt");
  const task = tasks[round.position];
  navigation.merke({
    titel: byId("question-number").textContent,
    text: `${byId("scene").textContent}\n${task.frage}\n${equationFor(task, true)}`,
    bild: task.bild || gameFallbackImg.src,
  });
  round = next;
  typedAnswer = "";
  if (round.position < tasks.length) {
    showQuestion();
  } else if (story.endeSzenen?.length && !endeSzenenGespielt) {
    endeSzenenGespielt = true;
    spieleSzenen(story.endeSzenen, zeigeEnde);
  } else zeigeEnde();
  window.scrollTo(0, 0);
}
let nochmalMoeglich = false;
function zeigeEnde() {
    game.hidden = true;
    window.lern.protokoll("ende");
    window.lern.merke(modul, null);
    chapterVideo.pause();
    finish.hidden = false;
    byId("final-stars").textContent = `✦ ${starCount(round.stars)} gesammelt`;
    if (hatSonder) {
      // Modell 2: Durchspielen gibt zwei Sterne, die Sonderrunde mit 10 Aufgaben den dritten.
      const gemerkt = sonderModus ? window.lern.sonderMerken(modul) : window.lern.sterneMerken(modul, round.stars, tasks.length, 2);
      nochmalMoeglich = false;
      Promise.resolve(gemerkt).then(() => window.lern.sterneLesen()).catch(() => ({})).then((alle) => {
        const eintrag = alle?.[modul] ?? { modell: 2, beste: 0, von: 1, ...(sonderModus ? { sonder: true } : {}) };
        const n = window.sterneBuch.stufe(eintrag);
        byId("final-stars").textContent = `✦ ${starCount(round.stars)} gesammelt · ${window.sterneBuch.zeile(eintrag)}`;
        nochmalMoeglich = n < 3;
        window.sterneBuch.buehne(n, byId("restart"), n < 3, true, "Mit 4 · ★ Gelb: 10 Sonderaufgaben für den dritten Stern!");
        sternenFanfare(n);
      });
    } else {
      const buchEintrag = { beste: round.stars, von: tasks.length };
      byId("final-stars").textContent += ` · ${window.sterneBuch?.zeile(buchEintrag) ?? ""}`;
      nochmalMoeglich = (window.sterneBuch?.stufe(buchEintrag) ?? 3) < 3;
      window.sterneBuch?.buehne(window.sterneBuch.stufe(buchEintrag), byId("restart"), nochmalMoeglich, true);
      window.lern.sterneMerken(modul, round.stars, tasks.length);
      sternenFanfare(window.sterneBuch?.stufe(buchEintrag) ?? 1);
    }
    byId("ending").textContent = story.ende;
    byId("restart").firstChild.textContent = story.naechste ? "1 · ▲ Grün · Nächste Folge " : "1 · ▲ Grün · Zurück zur Auswahl ";
    setRoute(-1, true);
    if (story.finale_bild) finishFallbackImg.src = story.finale_bild;
    zeigeTeller(finishFallbackImg, story.finale_teller, story.finale_zahlen ?? []);
    setStageMedia(finishVideo, finishFallbackImg, story.finale_video);
    if (visualMika()) {
      const finale = byId("mika-finale");
      finale.hidden = false;
      paintMikaFinal(finale);
    }
    playEffect("finale");
    const endeTitel = story.ende_titel ?? "Das Licht ist zurück!";
    byId("finish-title").textContent = endeTitel;
    speak([endeTitel, story.ende], undefined, 840);
    byId("finish-title").focus({ preventScroll: true });
    window.scrollTo(0, 0);
}

function weiterZurNaechstenSzene() {
  const task = tasks[round.position];
  if (mikaPhase === "solution") mikaAbschnitt("result");
  else if (mikaPhase === "result" && task.uebergang) mikaAbschnitt("transition");
  else goNext();
}
advance.addEventListener("click", weiterZurNaechstenSzene);
registerActionKey(() => {
  if (navigation.istOffen()) return;
  if (!intro.hidden) begin();
  else if (!advance.hidden && !game.hidden) weiterZurNaechstenSzene();
  else if (!finish.hidden) location.assign(nachEnde());
});

sound.addEventListener("click", async () => {
  soundPreferenceChosen = true;
  if (!soundEnabled) {
    await enableSound();
    if (vorlauf) spieleAuftakt();
    else if (szene) spieleZeile();
    else if (visualMika() && mikaPhase) mikaAbschnitt(mikaPhase);
    else if (mikaHintPlaying) spielHinweis();
    else if (lastSpokenParts.length) speak(lastSpokenParts);
  } else {
    soundEnabled = false;
    stopSpeech();
    updateSoundUI();
    if (vorlauf) starteAufgaben();
    else if (szene) spieleZeile();
    else if (station) endeStation();
    else if (visualMika() && mikaPhase) mikaAbschnitt(mikaPhase);
    else if (mikaHintPlaying) spielHinweis();
    else voice.setReady(!game.hidden && !choices.hidden && !navigation.istOffen());
  }
});

function wiederholeAudio() {
  if (!game.hidden && !station && !round.feedback?.advance) {
    window.lern.protokoll("wiederholt", { aufgabe: round.position + 1 });
  }
  if (vorlauf) spieleAuftakt();
  else if (szene) spieleZeile();
  else if (station) spieleStation();
  else if (mikaPhase) mikaAbschnitt(mikaPhase);
  else if (mikaHintPlaying) spielHinweis();
  else if (!game.hidden && !round.feedback?.advance) speak(questionParts);
  else if (lastSpokenParts.length) speak(lastSpokenParts);
}
replayAudio.addEventListener("click", wiederholeAudio);

if ("speechSynthesis" in window) {
  window.speechSynthesis.getVoices();
  window.speechSynthesis.onvoiceschanged = updateSoundUI;
}

async function readContent(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error("Spieldaten konnten nicht geladen werden.");
  return response.json();
}

function projektionEingabe(befehl) {
  if (/^button:[1-5]$/.test(befehl)) {
    controller(Number(befehl.slice(-1)));
    return;
  }
  if (befehl === "home") {
    window.lern.protokoll("abbruch");
    location.assign("/");   // "Hauptmenü" gesagt: ganz zum Start
  } else if (navigation.istOffen()) return;
  else if (befehl === "ok") {
    if (!intro.hidden) begin();
    else if (!finish.hidden) location.assign(nachEnde());
    else if (round.feedback?.advance) weiterZurNaechstenSzene();
    else submitAnswer(typedAnswer);
  } else if (!game.hidden && !choices.hidden) {
    if (befehl.startsWith("sprache:")) {
      submitAnswer(befehl.slice(8), "sprache");
    } else if (befehl.startsWith("answer:")) {
      submitAnswer(befehl.slice(7));
    } else if (befehl === "repeat") wiederholeAudio();
    else if (befehl === "delete") typedAnswer = typedAnswer.slice(0, -1);
    else if (/^[0-9]$/.test(befehl) && typedAnswer.length < 3) typedAnswer += befehl;
  }
}

function controller(number) {
  if (navigation.taste(number)) return;
  if (number === 1 && !intro.hidden) {
    begin();
    return;
  }
  if (number === 4 && !intro.hidden && !vonVorn.hidden) {
    verwirfStand();
    return;
  }
  if (number === 4 && !finish.hidden && nochmalMoeglich) {
    window.lern.merke(modul, null);
    location.assign(location.pathname + (hatSonder && !sonderModus ? "?sonder=1&start=1" : "?start=1"));
    return;
  }
  if (number === 1 && !finish.hidden && story.bild_intro) {
    location.assign(nachEnde());
    return;
  }
  if (szene && (number === 1 || number === 4)) {
    naechsteZeile(true);
    return;
  }
  if (game.hidden || station) return;
  if (!choices.hidden && !choiceButtons[number - 1].hidden) choiceButtons[number - 1].click();
  else if (number === 4 && !advance.hidden) weiterZurNaechstenSzene();
}

document.addEventListener("keydown", (event) => tasterTastatur(event, controller));

try {
  [tasks, story, recordings] = await Promise.all([
    readContent(datenpfad + "aufgaben.json"),
    readContent(datenpfad + "geschichte.json"),
    readContent(datenpfad + "narration.json").catch(() => ({})),
  ]);
  const sonder = await readContent("./sonder.json").catch(() => null);
  hatSonder = Array.isArray(sonder?.aufgaben) && sonder.aufgaben.length > 0;
  if (sonderModus && hatSonder) {
    tasks = sonder.aufgaben;
    story = { ...story, ablauf: undefined, kapitel: [{ ab: 0, auftakt: story.kapitel?.[0]?.auftakt ?? "" }],
      ende_titel: sonder.ende_titel ?? "Sonderrunde geschafft!", ende: sonder.ende ?? "Der dritte Stern gehört dir!", naechste: story.naechste };
    document.title = `${document.title} · Sonderaufgaben`;
    // Ohne Geschichte: ruhiger Nachthintergrund, dazu die Köpfe von Fino und Mika
    document.body.classList.add("sonderrunde");
    const figuren = document.createElement("div");
    figuren.className = "sonder-figuren";
    figuren.setAttribute("aria-hidden", "true");
    figuren.innerHTML = '<img src="/mika/assets/kopf-fino.webp" alt=""><img src="/mika/assets/kopf-mika.webp" alt="">';
    document.body.append(figuren);
  }
  if (story.ablauf?.length) {
    // Szenen vor jeder Aufgabe; was nach der letzten Aufgabe kommt, spielt am Ende.
    let vor = [];
    for (const eintrag of story.ablauf) {
      if (eintrag.typ === "szene") vor.push(eintrag);
      else if (eintrag.typ === "aufgabe" && tasks[eintrag.nr - 1]) {
        tasks[eintrag.nr - 1].szenenVor = vor;
        vor = [];
      }
    }
    story.endeSzenen = vor;
    for (const bild of new Set(story.ablauf.map((e) => e.bild).filter(Boolean))) new Image().src = bild;
  }
  if (visualMika()) {
    document.body.classList.add("mika-lichtsteine");
    const bilder = new Set(tasks.flatMap(({ bild, uebergang }) => [bild, uebergang?.bild]).filter(Boolean));
    for (const bild of bilder) new Image().src = bild;
  }
  if (istEinstieg) {
    document.title = story.titel;
    document.body.classList.add("einstieg");
    byId("intro-level").textContent = "Matheabenteuer · 1. Klasse";
    byId("intro-title").textContent = story.titel;
    byId("lernziel").textContent = "Plus und Minus bis 20";
    stops.forEach((stop, index) => {
      stop.querySelector("strong").textContent = story.kapitel[index].titel;
    });
  }
  if (story.bild_intro) {
    document.body.classList.add("bildergeschichte");
    intro.querySelector(".hero-art img").src = story.bild_intro;
  }
  byId("intro-text").textContent = story.start;
  setRoute(-1);
  const stand = await window.lern.stand(modul);
  if (stand?.position > 0 && stand.position < tasks.length) {
    gespeichert = { position: stand.position, stars: stand.stars || 0 };
    start.textContent = `1 · ▲ Grün · Weiter bei Aufgabe ${stand.position + 1}`;
    vonVorn.hidden = false;
  }
  start.disabled = false;
  window.beobachteProjektor({ status: window.neueLernkarte, eingabe: projektionEingabe });
  if (window.projektorLokal && params.get("start") === "1" && !gespeichert) begin();
} catch (error) {
  byId("load-note").textContent = "Das Abenteuer konnte nicht geladen werden. Lade die Seite neu.";
  console.error(error);
}
