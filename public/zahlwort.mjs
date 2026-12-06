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

export function spokenNumber(transcript) {
  const phrase = transcript.normalize("NFC").toLocaleLowerCase("de-DE").trim()
    .replace(/[.!?]+$/, "")
    .replace(/^(?:(?:die |meine )?(?:lösung|antwort) ist|das (?:sind|ist|ergibt)|es sind|ich (?:denke|glaube))[ ,]+/, "")
    .trim();
  if (/^\d{1,3}$/.test(phrase)) return Number(phrase) <= 100 ? Number(phrase) : null;
  if (!/^[a-zäöüß]+(?:[ -]+[a-zäöüß]+)*$/.test(phrase)) return null;
  return words.get(phrase.replace(/[ -]+/g, "")) ?? null;
}
