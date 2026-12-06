const ones = "null eins zwei drei vier fünf sechs sieben acht neun zehn elf zwölf dreizehn vierzehn fünfzehn sechzehn siebzehn achtzehn neunzehn".split(" ");
const tens = "zwanzig dreißig vierzig fünfzig sechzig siebzig achtzig neunzig".split(" ");
const words = new Map(ones.map((word, number) => [word, number]));
words.set("ein", 1);
words.set("hundert", 100);
words.set("einhundert", 100);
for (const [index, ten] of tens.entries()) {
  const value = (index + 2) * 10;
  words.set(ten, value);
  for (let digit = 1; digit <= 9; digit++) {
    const one = digit === 1 ? "ein" : ones[digit];
    words.set(`${one}und${ten}`, value + digit);
  }
}

const numberNames = new Map([...words].map(([word, number]) => [number, word]));
numberNames.set(1, "eins");
numberNames.set(100, "hundert");

export function narrationText(text) {
  return text.replace(/\b\d+\b/g, (digits) => numberNames.get(Number(digits)) ?? digits)
    .replaceAll(" + ", " plus ")
    .replaceAll(" − ", " minus ")
    .replaceAll(" × ", " mal ")
    .replaceAll(" = ", " ergibt ");
}

export function registerActionKey(action) {
  document.addEventListener("keydown", (event) => {
    if (!["Enter", " "].includes(event.key) || event.repeat || event.altKey || event.ctrlKey || event.metaKey ||
        event.target.closest("button, a, textarea, select, audio, video, [contenteditable]") ||
        (event.target.matches("input") && (event.target.inputMode !== "numeric" || event.target.value))) return;
    event.preventDefault();
    action();
  });
}
