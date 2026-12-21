// Eine Karte nur einmal pro Auflegen auswerten, auch nach einem Seitenwechsel.
function neueLernkarte(daten) {
  const karte = daten?.card;
  if (!karte?.url) return null;
  const scan = daten.boot + ":" + karte.id;
  if (sessionStorage.getItem("letzteLernkarte") === scan) return null;
  sessionStorage.setItem("letzteLernkarte", scan);
  return karte.url;
}

// Sichtbares Zeichen, wann der Pi zuhört und was er verstanden hat.
function zeigeZuhoeren(daten) {
  const mikro = daten.eingabe === "mikro";
  // Mit Mikrofon antwortet das Kind laut: keine Farbkarten, kein Fragetext, nur Rechenschritt und Hilfe (CSS: spielansicht.css).
  document.documentElement.dataset.eingabe = mikro ? "mikro" : "tasten";
  // Untertitel (Einstellungen): aus = Erzähl- und Rückmeldetexte nicht im Bild, nur zu hören
  document.documentElement.dataset.untertitel = daten.untertitel === "an" ? "an" : "aus";
  let text = "";
  if (daten.verstanden) text = `✓ Verstanden: ${daten.verstanden.text}`;
  else if (mikro && daten.sprechbereit && !daten.sprache) text = "Mikrofon nicht eingerichtet";
  else if (mikro && daten.mikrofonFehler) text = "Mikrofon liefert keinen Ton";
  else if (daten.hoert) text = "Ich höre zu";
  else if (mikro && daten.sprechen === "taste" && daten.sprechbereit) text = "Weiß drücken, dann sprechen";
  let zeichen = document.getElementById("hoert");
  if (!zeichen && text) {
    zeichen = document.createElement("div");
    zeichen.id = "hoert";
    zeichen.style.cssText = "position:fixed;left:2vmin;top:2vmin;z-index:30;padding:.4em .8em;" +
      "border-radius:2em;background:#10292c;color:#fff;font:700 clamp(1rem,3vmin,1.8rem) system-ui";
    document.body.append(zeichen);
  }
  if (zeichen) {
    zeichen.textContent = text;
    zeichen.hidden = !text;
  }
  // Mit Sprechtaste gehört Weiß dem Sprechen: das Menü öffnet man dann mit dem Wort "Menü".
  const sprechtaste = mikro && daten.sprechen === "taste";
  document.body.dataset.sprechtaste = sprechtaste ? "an" : "aus";
  for (const knopf of document.querySelectorAll("#spielmenue")) {
    knopf.dataset.original ??= knopf.textContent;
    knopf.textContent = sprechtaste ? "Menü (sag „Menü“)" : knopf.dataset.original;
  }
}

// Eingaben aus dem Mac-Bedienfeld nur nach Öffnen der aktuellen Seite übernehmen.
function beobachteProjektor({ status, eingabe }) {
  if (!window.projektorLokal) return;
  let boot;
  let letzteEingabe;
  async function aktualisieren() {
    try {
      const antwort = await fetch("/api/status", { cache: "no-store", signal: AbortSignal.timeout(1800) });
      if (!antwort.ok) throw new Error("Lokaler Dienst nicht verfügbar");
      const daten = await antwort.json();
      zeigeZuhoeren(daten);
      window.lern?.lautstaerke(daten.lautstaerke);
      status?.(daten);
      if (boot === daten.boot) {
        for (const [nummer, befehl] of daten.commands) {
          if (nummer > letzteEingabe) eingabe?.(befehl);
        }
      }
      boot = daten.boot;
      letzteEingabe = daten.commandId;
    } catch {
      status?.(null);
    } finally {
      setTimeout(aktualisieren, 300);
    }
  }
  aktualisieren();
}
