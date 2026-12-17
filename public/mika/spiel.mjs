export function initialRound() {
  return { position: 0, stars: 0, failures: 0, feedback: null };
}

const mikaFeedback = {
  correct: "Genau, das stimmt! Dafür bekommst du einen Stern.",
  hint: "Probier’s mal so:",
  solution: "Schauen wir uns den Rechenweg gemeinsam an.",
};

// Deutsch: Antworten sind Wörter. Die Tasten stehen in fester Reihenfolge (Dreieck, Viereck, Kreis, Stern) und werden als 1 bis 4 gewertet.
export const deutschFeedback = {
  ...mikaFeedback,
  solution: "Schauen wir uns das gemeinsam an.",
};

export function istAuswahl(task) {
  return task.typ === "auswahl" && Array.isArray(task.optionen);
}

export function solutionFor({ a, b, op, folge, schritte, typ, loesung, optionen }) {
  if (typ === "auswahl" && Array.isArray(optionen)) return optionen.indexOf(loesung) + 1;
  if (typ === "zahl" && Number.isInteger(loesung)) return loesung;
  if (folge) return folge.at(-1) + schritte[(folge.length - 1) % schritte.length];
  const operations = { "+": () => a + b, "−": () => a - b, "×": () => a * b };
  return operations[op]();
}

export function equationFor(task, solved = false) {
  if (task.typ) return "";
  const end = solved ? solutionFor(task) : "?";
  return task.folge ? [...task.folge, end].join(" → ") : `${task.a} ${task.op} ${task.b} = ${end}`;
}

export function answerChoices(task) {
  if (istAuswahl(task)) return task.optionen.map((_, index) => index + 1);
  const solution = solutionFor(task);
  const candidates = [
    solution, task.extra_hinweis?.bei, ...(task.weitere_antworten ?? []),
    solution - 1, solution + 1, solution - 10, solution + 10, solution - 2, solution + 2,
  ];
  const choices = [...new Set(candidates.filter((value) =>
    Number.isInteger(value) && value >= 0 && value <= 100))].slice(0, 4);
  for (let index = choices.length - 1; index > 0; index--) {
    const other = Math.floor(Math.random() * (index + 1));
    [choices[index], choices[other]] = [choices[other], choices[index]];
  }
  return choices;
}

export function evaluateAnswer(round, task, input, copy = mikaFeedback) {
  if (round.feedback?.advance) return round;

  const digits = input.trim();
  if (!/^[0-9]{1,3}$/.test(digits) || Number(digits) > 100) {
    const lastHint = round.feedback?.hint ?? "";
    return {
      ...round,
      feedback: {
        kind: "retry",
        text: ["Gib eine ganze Zahl von 0 bis 100 ein.", lastHint].filter(Boolean).join(" "),
        hint: lastHint,
        advance: false,
      },
    };
  }

  const answer = Number(digits);
  const solution = solutionFor(task);
  if (answer === solution) {
    return { ...round, stars: round.stars + 1, feedback: {
      kind: "correct", text: copy.correct, advance: true,
    } };
  }

  if (round.failures === 0) {
    const hint = answer === task.extra_hinweis?.bei ? task.extra_hinweis.text : task.hinweis;
    return { ...round, failures: 1, feedback: {
      kind: "hint", text: `${copy.hint} ${hint}`, hint, advance: false,
    } };
  }

  return { ...round, failures: 2, feedback: {
    kind: "solution", text: `${copy.solution} ${task.weg}`, advance: true,
  } };
}

export function nextRound(round, ueberspringen = false) {
  if (!ueberspringen && !round.feedback?.advance) return round;
  return { ...round, position: round.position + 1, failures: 0, feedback: null };
}

export function chapterIndex(chapters, position) {
  return chapters.findLastIndex((chapter) => chapter.ab <= position);
}
