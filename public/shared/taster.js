const tasterFarben = ["green", "orange", "red", "yellow"];
const tasterNamen = ["▲ Grün", "■ Orange", "● Rot", "★ Gelb"];

function farbfelder(container, auswahl) {
  return tasterFarben.map((farbe, index) => {
    const taste = document.createElement("button");
    taste.type = "button";
    taste.className = "choice " + farbe;
    const label = document.createElement("span");
    label.textContent = `${index + 1} · ${tasterNamen[index]}`;
    taste.append(label, document.createElement("strong"));
    taste.addEventListener("click", () => auswahl(index + 1));
    container.append(taste);
    return taste;
  });
}

function mischeAuswahl(kandidaten) {
  const werte = [...new Set(kandidaten.filter((zahl) =>
    Number.isInteger(zahl) && zahl >= 0 && zahl <= 100))].slice(0, 4);
  for (let index = werte.length - 1; index > 0; index--) {
    const andere = Math.floor(Math.random() * (index + 1));
    [werte[index], werte[andere]] = [werte[andere], werte[index]];
  }
  return werte;
}

function erstelleSpielmenue({
  zurueckTaste, tonTaste, wiederholen, weiter, kannWiederholen, kannWeiter,
  weiterHinweis, pausieren, fortsetzen,
}) {
  const verlauf = [];
  let rueckblick = null;
  let bestaetigung = false;
  let warten = null;
  let aufloesen;
  const dialog = document.createElement("dialog");
  dialog.className = "taster-menue";
  dialog.setAttribute("aria-labelledby", "taster-titel");
  dialog.innerHTML = `
    <h2 id="taster-titel" tabindex="-1"></h2>
    <p id="taster-stand"></p>
    <figure id="taster-rueckblick" hidden>
      <img alt="">
      <figcaption></figcaption>
    </figure>
    <div class="farbfelder" aria-label="Spielnavigation"></div>
    <button type="button" class="weisse-taste">5 · Weiß · Zurück zum Spiel</button>`;
  if (tonTaste) dialog.append(tonTaste);
  document.body.append(dialog);

  const titel = dialog.querySelector("h2");
  const stand = dialog.querySelector("p");
  const ansicht = dialog.querySelector("figure");
  const bild = ansicht.querySelector("img");
  const beschreibung = ansicht.querySelector("figcaption");
  const farbtasten = farbfelder(dialog.querySelector(".farbfelder"), bedieneDialog);
  const schliessen = dialog.querySelector(".weisse-taste");

  function zeichneMenue() {
    const szene = rueckblick === null ? null : verlauf[rueckblick];
    titel.textContent = bestaetigung ? "Zum Hauptmenü?" : szene ? szene.titel : "Spiel pausiert";
    stand.textContent = bestaetigung ? "Orange bestätigt. Weiß bringt dich zurück ins Spiel."
      : szene ? `Rückblick ${rueckblick + 1} von ${verlauf.length}` : weiterHinweis();
    ansicht.hidden = bestaetigung || !szene;
    if (szene) {
      bild.hidden = !szene.bild;
      if (szene.bild) bild.src = szene.bild;
      beschreibung.textContent = szene.text;
    }
    const labels = ["Zurück", bestaetigung ? "Hauptmenü bestätigen" : "Hauptmenü",
      "Wiederholen", "Weiter"];
    const aktiv = [
      !bestaetigung && (rueckblick === null ? verlauf.length > 0 : rueckblick > 0),
      true,
      !bestaetigung && !szene && kannWiederholen(),
      !bestaetigung && (Boolean(szene) || kannWeiter()),
    ];
    farbtasten.forEach((taste, i) => {
      taste.querySelector("strong").textContent = labels[i];
      taste.disabled = !aktiv[i];
    });
    titel.focus({ preventScroll: true });
  }

  function schliesseMenue() {
    dialog.close();
    fortsetzen();
    aufloesen?.();
    warten = null;
  }

  function bedieneDialog(nummer) {
    if (nummer === 5) {
      schliesseMenue();
      return;
    }
    if (farbtasten[nummer - 1].disabled) return;
    if (nummer === 2) {
      if (bestaetigung) {
        window.lern?.protokoll("abbruch");
        location.assign(document.body.dataset.heim || "/");
        return;
      }
      bestaetigung = true;
    } else if (nummer === 1) {
      rueckblick = rueckblick === null ? verlauf.length - 1 : rueckblick - 1;
    } else if (nummer === 4 && rueckblick !== null) {
      rueckblick = rueckblick === verlauf.length - 1 ? null : rueckblick + 1;
    } else {
      schliesseMenue();
      if (nummer === 3) wiederholen();
      else weiter();
      return;
    }
    zeichneMenue();
  }

  zurueckTaste.addEventListener("click", () => taste(5));
  schliessen.addEventListener("click", schliesseMenue);
  dialog.addEventListener("cancel", (event) => {
    event.preventDefault();
    schliesseMenue();
  });

  function taste(nummer) {
    if (dialog.open) {
      bedieneDialog(nummer);
      return true;
    }
    if (nummer !== 5) return false;
    rueckblick = null;
    bestaetigung = false;
    warten = new Promise((resolve) => { aufloesen = resolve; });
    pausieren();
    dialog.showModal();
    zeichneMenue();
    return true;
  }

  return {
    taste,
    istOffen: () => dialog.open,
    warteBisGeschlossen: () => warten,
    merke: (szene) => verlauf.push(szene),
    reset: () => { verlauf.length = 0; },
  };
}

function tasterTastatur(event, bediene) {
  if (event.altKey || event.ctrlKey || event.metaKey || !/^[1-5]$/.test(event.key)) return false;
  event.preventDefault();
  if (!event.repeat) bediene(Number(event.key));
  return true;
}
