// Eine Karte nur einmal pro Auflegen auswerten, auch nach einem Seitenwechsel.
function neueLernkarte(daten) {
  const karte = daten?.card;
  if (!karte?.url) return null;
  const scan = daten.boot + ":" + karte.id;
  if (sessionStorage.getItem("letzteLernkarte") === scan) return null;
  sessionStorage.setItem("letzteLernkarte", scan);
  return karte.url;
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
