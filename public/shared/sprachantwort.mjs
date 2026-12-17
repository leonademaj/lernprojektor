import { connectRecognition, spokenNumber } from "/sprache.mjs";
import { waehleKarte } from "/mika/wortantwort.mjs";

// Wort-Aufgaben (Deutsch): Die Antwortkarten tragen ihre Aussprachen in data-woerter, ihre Nummer ist 1 bis 4.
function wortKarten() {
  return [...document.querySelectorAll("#answer-choices button.choice[data-woerter]")]
    .filter((taste) => !taste.hidden && !taste.disabled)
    .map((taste) => ({ nummer: Number(taste.value), formen: JSON.parse(taste.dataset.woerter) }));
}

// Auf dem Pi erkennt der lokale Dienst die Antwort; er hört nur, solange eine Aufgabe offen ist.
function piSprache() {
  let bereit = false;
  let reihe = Promise.resolve();
  const sende = (zahlen) => fetch("/api/hoeren", { method: "POST", keepalive: true,
    headers: { "Content-Type": "application/json" }, body: JSON.stringify(zahlen) }).catch(() => {});
  const zahlen = () => !bereit ? { zahlen: [] } : wortKarten().length ? { auswahl: wortKarten().map((k) => ({ nummer: k.nummer, formen: k.formen })) } : { zahlen: zahlenWerte() };
  const zahlenWerte = () => !bereit ? [] : [...document.querySelectorAll("#answer-choices button.choice, #fino-auswahl button.choice")]
    .filter((taste) => !taste.disabled && taste.value !== "").map((taste) => Number(taste.value));
  // Nacheinander senden, damit "zuhören" und "still sein" nie vertauscht ankommen.
  const melde = () => { reihe = reihe.then(() => sende(zahlen())); };
  setInterval(() => { if (bereit) melde(); }, 3000);
  window.addEventListener("pagehide", () => { bereit = false; sende([]); });
  return {
    setReady(wert) {
      bereit = wert;
      melde();
    },
  };
}

export function connectAnswerVoice(container, submit) {
  if (window.projektorLokal) return piSprache();
  if (!(window.SpeechRecognition ?? window.webkitSpeechRecognition)) {
    return { setReady() {} };
  }

  const controls = document.createElement("div");
  controls.className = "projector-voice";
  controls.innerHTML = `
    <div><button type="button" class="voice-button">Antwort sprechen</button>
    <button type="button" data-automatic-voice></button></div>
    <p class="voice-status" role="status"></p>
    <small>Der Browser kann Ton zur Spracherkennung an seinen Anbieter übertragen.</small>`;
  container.append(controls);

  const button = controls.querySelector(".voice-button");
  let ready = false;
  button.disabled = true;
  const voice = connectRecognition({
    button,
    status: controls.querySelector(".voice-status"),
    note: controls.querySelector("small"),
    automaticButton: controls.querySelector("[data-automatic-voice]"),
    stopPlayback() {},
    isReady: () => ready,
    prompt: () => "Ich höre zu. Sag deine Antwort.",
    handle(transcript) {
      const karten = wortKarten();
      if (karten.length) {
        const nummer = waehleKarte(transcript, karten.map((k) => k.formen));
        return ready && nummer !== null && submit(karten[nummer - 1].nummer);
      }
      const value = spokenNumber(transcript);
      return ready && value !== null && submit(value);
    },
  });

  return {
    setReady(value) {
      ready = value;
      button.disabled = !value;
      if (value) voice.startAutomatic();
      else voice.reset();
    },
  };
}
