// Wort-Antworten (Deutsch): wie ein Kind eine Antwortkarte ausspricht. Genutzt für die Spracheingabe.
const BUCHSTABEN = {
  a: "a", b: "be", c: "ce", d: "de", e: "e", f: "ef", g: "ge", h: "ha", i: "i", j: "jot", k: "ka", l: "el", m: "em",
  n: "en", o: "o", p: "pe", q: "ku", r: "er", s: "es", t: "te", u: "u", v: "vau", w: "we", x: "iks", y: "ypsilon", z: "zet",
};
const ZEICHEN = {
  ".": ["punkt"], "!": ["ausrufezeichen"], "?": ["fragezeichen"], ",": ["komma"], ":": ["doppelpunkt"],
};

export function normalisiere(text) {
  return String(text).toLowerCase().replace(/[^a-zäöüß ]/g, " ").replace(/\s+/g, " ").trim();
}

// Alle Aussprachen, die als diese Antwort gelten. Groß/klein ist egal, Umlaute zählen („körbe“ ≠ „korbe“).
export function sprechformen(option) {
  const text = String(option).trim();
  if (ZEICHEN[text]) return ZEICHEN[text];
  const wort = normalisiere(text);
  if (/^[a-z]$/.test(wort)) return [...new Set([BUCHSTABEN[wort], wort])];
  return wort ? [wort] : [];
}

// Welche Karte meint das Gesagte? Gibt die Nummer (1 bis 4) oder null zurück.
export function waehleKarte(gesagt, karten) {
  const text = normalisiere(gesagt);
  if (!text) return null;
  const woerter = text.split(" ");
  const tasten = [["dreieck", "grün", "gruen"], ["viereck", "orange"], ["kreis", "rot"], ["stern", "gelb"]];
  const treffer = [];
  karten.forEach((formen, index) => {
    if (formen.some((f) => f === text || (f.includes(" ") && text.includes(f)) || (!f.includes(" ") && woerter.includes(f)))) treffer.push(index + 1);
  });
  if (treffer.length === 1) return treffer[0];
  if (treffer.length > 1) return null;
  const taste = tasten.findIndex((namen) => namen.some((n) => woerter.includes(n)));
  return taste >= 0 && taste < karten.length ? taste + 1 : null;
}
