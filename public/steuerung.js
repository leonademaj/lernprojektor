import { spokenNumber } from "./zahlwort.mjs";

const statusText = document.querySelector("#status");
const fehler = document.querySelector("#fehler");
const medienStatus = document.querySelector("#medien-status");
const ton = document.querySelector("#ton");
const tonTaste = document.querySelector("#mac-ton");
const mikroTaste = document.querySelector("#mac-mikrofon");
const antwortTaste = document.querySelector("#mac-antwort");
let sendung = Promise.resolve();
let erkannteZahl = null;

beobachteProjektor({
  status(daten) {
    statusText.textContent = daten?.card ? "Kartenkennung: " + daten.card.uid
      : daten ? "Mit dem Lernprojektor verbunden." : "Verbindung zum Pi fehlt.";
  }
});

function sende(befehl) {
  sendung = sendung.then(async () => {
    try {
      const antwort = await fetch("/api/input", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ command: befehl }),
        signal: AbortSignal.timeout(2000)
      });
      if (!antwort.ok) throw new Error("Eingabe abgelehnt");
      fehler.textContent = "";
    } catch {
      fehler.textContent = "Eingabe konnte nicht übertragen werden.";
    }
  });
}

function stoppeTon() {
  ton.pause();
  ton.removeAttribute("src");
  ton.load();
  tonTaste.textContent = "Ton am Mac einschalten";
  tonTaste.setAttribute("aria-pressed", "false");
}

function tonFehlt() {
  if (!ton.hasAttribute("src")) return;
  stoppeTon();
  medienStatus.textContent = "Kein Ton vom Pi. Prüfe, ob er mit aktiviertem Mac-Ton neu gestartet wurde.";
}

ton.addEventListener("error", tonFehlt);
ton.addEventListener("ended", tonFehlt);
tonTaste.addEventListener("click", () => {
  medienStatus.textContent = "";
  if (ton.hasAttribute("src")) {
    stoppeTon();
    return;
  }
  ton.src = "/api/audio";
  tonTaste.textContent = "Ton am Mac ausschalten";
  tonTaste.setAttribute("aria-pressed", "true");
  ton.play().catch((error) => { if (error.name !== "AbortError") tonFehlt(); });
});

const SpeechRecognition = window.SpeechRecognition ?? window.webkitSpeechRecognition;
if (SpeechRecognition) {
  const erkennung = new SpeechRecognition();
  erkennung.lang = "de-DE";
  erkennung.interimResults = false;
  erkennung.onresult = ({ results }) => {
    erkannteZahl = spokenNumber(results[0][0].transcript);
    if (erkannteZahl === null) {
      medienStatus.textContent = "Sag eine Zahl von 0 bis 100 oder benutze die Tastatur.";
      return;
    }
    antwortTaste.textContent = erkannteZahl + " senden";
    antwortTaste.hidden = false;
    medienStatus.textContent = "Erkannt: " + erkannteZahl;
  };
  erkennung.onerror = ({ error }) => {
    medienStatus.textContent = ["not-allowed", "service-not-allowed", "audio-capture"].includes(error)
      ? "Chrome hat keinen Mikrofonzugriff. Prüfe die Freigabe am Mac und im Browser."
      : "Spracherkennung fehlgeschlagen. Versuch es erneut oder tippe die Zahl ein.";
  };
  erkennung.onend = () => {
    mikroTaste.disabled = false;
    mikroTaste.setAttribute("aria-pressed", "false");
    if (medienStatus.textContent === "Sag deine Zahl.") medienStatus.textContent = "Keine Zahl erkannt.";
  };
  mikroTaste.addEventListener("click", () => {
    erkannteZahl = null;
    antwortTaste.hidden = true;
    try {
      erkennung.start();
      mikroTaste.disabled = true;
      mikroTaste.setAttribute("aria-pressed", "true");
      medienStatus.textContent = "Sag deine Zahl.";
    } catch {
      medienStatus.textContent = "Die Spracherkennung konnte nicht starten.";
    }
  });
} else {
  mikroTaste.disabled = true;
  medienStatus.textContent = "Öffne das Bedienfeld in Google Chrome, um Antworten zu sprechen.";
}

antwortTaste.addEventListener("click", () => {
  if (erkannteZahl === null) return;
  sende("answer:" + erkannteZahl);
  erkannteZahl = null;
  antwortTaste.hidden = true;
  medienStatus.textContent = "";
});

document.addEventListener("click", event => {
  const taste = event.target.closest("[data-command]");
  if (taste) sende(taste.dataset.command);
});

document.addEventListener("keydown", event => {
  if (event.ctrlKey || event.metaKey || event.altKey || event.repeat) return;
  const befehl = /^[0-9]$/.test(event.key) ? event.key : {
    Enter: "ok", Backspace: "delete", w: "repeat"
  }[event.key];
  if (!befehl || (event.key === "Enter" && event.target instanceof HTMLButtonElement)) return;
  if (/^[0-9]$/.test(befehl) && event.target instanceof HTMLButtonElement) event.target.blur();
  event.preventDefault();
  sende(befehl);
});
