const WIDTH = 1000;
const HEIGHT = 562.5;
const SX = 165; // Seile auf dem Steg-Tisch
const ST = 30;

function rounded(context, x, y, width, height, radius, fill, stroke) {
  context.beginPath();
  context.roundRect(x, y, width, height, radius);
  context.fillStyle = fill;
  context.fill();
  if (stroke) {
    context.strokeStyle = stroke;
    context.stroke();
  }
}

function stone(context, x, y, radius) {
  context.beginPath();
  context.moveTo(x - radius, y);
  context.lineTo(x - radius * .53, y - radius * .76);
  context.lineTo(x + radius * .48, y - radius * .79);
  context.lineTo(x + radius, y - radius * .08);
  context.lineTo(x + radius * .43, y + radius * .66);
  context.lineTo(x - radius * .51, y + radius * .61);
  context.closePath();
  const color = context.createLinearGradient(x, y - radius, x, y + radius);
  color.addColorStop(0, "#fff09b");
  color.addColorStop(.58, "#ffc65e");
  color.addColorStop(1, "#d1862d");
  context.fillStyle = color;
  context.fill();
  context.lineWidth = 1.8;
  context.strokeStyle = "#6e391c";
  context.stroke();
}

function ten(context, x, y, gap = 22, count = 10) {
  context.lineWidth = 2;
  rounded(context, x - 11, y - 10, gap * 4 + 22, gap + 20, 6, "#75451f", "#532b16");
  for (let index = 0; index < count; index += 1) {
    stone(context, x + index % 5 * gap, y + Math.floor(index / 5) * gap, gap * .34);
  }
}

function singles(context, x, y, count, gap = 23) {
  for (let index = 0; index < count; index += 1) stone(context, x + index * gap, y, gap * .34);
}

function rope(context, x, y, count, color, step = 37) {
  const end = x + step * count;
  context.lineCap = "round";
  context.strokeStyle = "#553520";
  context.lineWidth = 10;
  context.beginPath();
  context.moveTo(x, y);
  context.lineTo(end, y);
  context.stroke();
  context.lineWidth = 6;
  context.strokeStyle = color;
  context.stroke();
  context.lineWidth = 1.9;
  for (let index = 0; index <= count; index += 1) {
    const marker = x + index * step;
    context.strokeStyle = index % 5 === 0 || index === count ? "#673c27" : "#795642";
    context.beginPath();
    context.moveTo(marker, y - 8);
    context.lineTo(marker, y + 8);
    context.stroke();
  }
}

function beam(context) {
  const light = context.createLinearGradient(720, 161, 130, 170);
  light.addColorStop(0,"#ffe39d99");
  light.addColorStop(1,"#f8bc4e25");
  context.fillStyle = light;
  context.beginPath();
  context.moveTo(735, 137);
  context.lineTo(144, 104);
  context.lineTo(150, 231);
  context.lineTo(735, 183);
  context.closePath();
  context.fill();
}


// ---- Zählfelder der Leuchtturm-Staffel: Das Bild lässt eine freie Fläche (task.feld, Anteile des Bildes) ----
const TINTE = "#4a2d14";

function kasten(context, x, y, radius, fill) {
  context.lineWidth = 1.8;
  rounded(context, x - radius, y - radius, radius * 2, radius * 2, radius * .28, fill, "#5a3a22");
}

function boot(context, x, y, radius) {
  context.lineWidth = 1.8;
  context.beginPath();
  context.moveTo(x - radius, y + radius * .1);
  context.lineTo(x + radius, y + radius * .1);
  context.lineTo(x + radius * .6, y + radius * .75);
  context.lineTo(x - radius * .6, y + radius * .75);
  context.closePath();
  context.fillStyle = "#8f5a33";
  context.fill();
  context.strokeStyle = "#4a2d14";
  context.stroke();
  context.beginPath();
  context.moveTo(x, y - radius * .85);
  context.lineTo(x + radius * .7, y - radius * .05);
  context.lineTo(x, y - radius * .05);
  context.closePath();
  context.fillStyle = "#fff6dc";
  context.fill();
  context.stroke();
}

function symbol(context, art, x, y, radius, farbe) {
  if (art === "kasten") kasten(context, x, y, radius * .85, farbe);
  else if (art === "boot") boot(context, x, y, radius);
  else stone(context, x, y, radius);
}

function flaeche(context, box) {
  context.lineWidth = 2;
  rounded(context, box.x, box.y, box.w, box.h, 14, "rgba(255,250,232,.86)", "rgba(120,82,40,.6)");
}

/** Reihen zu je zehn Plätzen. zustand(i): "normal", "neu" (leuchtet), "weg" (durchgestrichen), "platz" (leerer Platz) */
function raster(context, box, plaetze, art, zustand, farbe = () => "#ffc65e") {
  const spalten = 10;
  const reihen = Math.ceil(plaetze / spalten);
  const zelle = Math.min((box.w - 16) / spalten, (box.h - 12) / reihen);
  const x0 = box.x + (box.w - zelle * spalten) / 2 + zelle / 2;
  const y0 = box.y + (box.h - zelle * reihen) / 2 + zelle / 2;
  const radius = zelle * .4;
  for (let i = 0; i < plaetze; i += 1) {
    const x = x0 + i % spalten * zelle;
    const y = y0 + Math.floor(i / spalten) * zelle;
    const art_i = zustand(i);
    if (!art_i) continue;
    if (art_i === "platz") {
      context.save();
      context.globalAlpha = .28;
      context.lineWidth = 1.6;
      context.strokeStyle = TINTE;
      context.beginPath();
      context.arc(x, y, radius * .85, 0, Math.PI * 2);
      context.stroke();
      context.restore();
      continue;
    }
    if (art_i === "neu") {
      context.beginPath();
      context.arc(x, y, radius * 1.3, 0, Math.PI * 2);
      context.fillStyle = "rgba(255,226,91,.85)";
      context.fill();
    }
    context.save();
    if (art_i === "weg") context.globalAlpha = .4;
    symbol(context, art, x, y, radius, farbe(i));
    context.restore();
    if (art_i === "weg") {
      context.lineWidth = 3;
      context.strokeStyle = "#c0262c";
      context.beginPath();
      context.moveTo(x - radius, y - radius);
      context.lineTo(x + radius, y + radius);
      context.moveTo(x + radius, y - radius);
      context.lineTo(x - radius, y + radius);
      context.stroke();
    }
  }
}

function senkrechtesLineal(context, box, a, b, ergaenzen, fertig) {
  const oben = box.y + 14;
  const unten = box.y + box.h - 14;
  const meter = (unten - oben) / 20;
  const balken = box.x + box.w * .28;
  const breite = Math.max(14, box.w * .34);
  const bis = ergaenzen ? b : a;                 // so weit ist das Lineal schon gefüllt
  const ziel = ergaenzen ? a : a + b;
  context.lineWidth = 2;
  rounded(context, balken, oben, breite, unten - oben, 5, "#fff", "#5a3a22");
  const gefuellt = fertig ? ziel : bis;
  rounded(context, balken, unten - gefuellt * meter, breite, gefuellt * meter, 5, "#d4a165", "#5a3a22");
  if (!fertig) {
    context.setLineDash([5, 4]);
    rounded(context, balken, unten - ziel * meter, breite, (ziel - bis) * meter, 5, "rgba(255,226,91,.8)", "#a8741a");
    context.setLineDash([]);
  }
  context.fillStyle = TINTE;
  context.font = "bold 13px sans-serif";
  context.textAlign = "left";
  for (let m = 0; m <= 20; m += 1) {
    const y = unten - m * meter;
    context.lineWidth = m % 5 === 0 ? 2 : 1;
    context.strokeStyle = "#5a3a22";
    context.beginPath();
    context.moveTo(balken + breite, y);
    context.lineTo(balken + breite + (m % 5 === 0 ? 9 : 5), y);
    context.stroke();
    if (m % 5 === 0) context.fillText(String(m), balken + breite + 11, y + 4);
  }
}

function zahlenstrahl(context, box, von, bis, fertig) {
  const schritte = bis - von;
  const x0 = box.x + 26;
  const x1 = box.x + box.w - 26;
  const y = box.y + box.h * .62;
  const abstand = (x1 - x0) / schritte;
  context.lineWidth = 3;
  context.strokeStyle = "#5a3a22";
  context.beginPath();
  context.moveTo(x0 - 12, y);
  context.lineTo(x1 + 12, y);
  context.stroke();
  for (let i = 0; i <= schritte; i += 1) {
    const x = x0 + i * abstand;
    const rand = i === 0 || i === schritte;
    context.lineWidth = 2;
    context.beginPath();
    context.moveTo(x, y - (rand ? 12 : 6));
    context.lineTo(x, y + (rand ? 12 : 6));
    context.stroke();
    if (i > 0) {
      const mitte = x - abstand / 2;
      context.beginPath();
      context.arc(mitte, y - 22, Math.min(9, abstand * .32), 0, Math.PI * 2);
      context.fillStyle = fertig ? "#ffc65e" : "rgba(255,255,255,.9)";
      context.fill();
      context.lineWidth = 1.8;
      context.strokeStyle = "#a8741a";
      context.stroke();
    }
  }
  context.fillStyle = TINTE;
  context.font = "bold 19px sans-serif";
  context.textAlign = "center";
  context.fillText(String(von), x0, y + 34);
  context.fillText(String(bis), x1, y + 34);
}

function zaehlfeld(context, task, phase) {
  const [fx, fy, fb, fh] = task.feld;
  const box = { x: fx * WIDTH, y: fy * HEIGHT, w: fb * WIDTH, h: fh * HEIGHT };
  const fertig = phase === "result";
  const { a, b } = task;
  flaeche(context, box);
  const art = task.darstellung;
  if (art === "steine-dazu" || art === "seil-dazu" || art === "boote-dazu" || art === "reihen-dazu") {
    const symbolArt = art.startsWith("seil") ? "kasten" : art.startsWith("boote") ? "boot" : "stein";
    const plaetze = art === "reihen-dazu" ? 30 : a + b;
    raster(context, box, plaetze, symbolArt, (i) => i >= a + b ? "platz" : i < a || fertig ? "normal" : "neu",
      (i) => symbolArt === "kasten" ? (i < a ? "#5ba2c6" : "#d4a165") : "#ffc65e");
  } else if (art === "steine-weg" || art === "seil-weg" || art === "boote-weg" || art === "reihen-weg") {
    const symbolArt = art.startsWith("seil") ? "kasten" : art.startsWith("boote") ? "boot" : "stein";
    const plaetze = art === "reihen-weg" ? 30 : a;
    raster(context, box, plaetze, symbolArt, (i) => i >= a ? "platz" : i < a - b ? "normal" : fertig ? (art === "reihen-weg" ? "platz" : null) : "weg",
      () => symbolArt === "kasten" ? "#d4a165" : "#ffc65e");
  } else if (art === "meter-dazu" || art === "meter-ergaenzen") {
    senkrechtesLineal(context, box, a, b, art === "meter-ergaenzen", fertig);
  } else if (art === "stufen-ergaenzen") {
    zahlenstrahl(context, box, b, a, fertig);
  }
}

function withCanvas(canvas, draw) {
  if (!canvas) return;
  canvas.width = 1600;
  canvas.height = 900;
  const context = canvas.getContext("2d");
  context.scale(canvas.width / WIDTH, canvas.height / HEIGHT);
  draw(context);
}

export function paintMika(canvas, task, phase = "question") {
  withCanvas(canvas, (context) => {
    const result = phase === "result";
    const material = phase === "material";
    if (phase === "transition") {
      if (task.uebergang?.lichtstrahl) {
        beam(context);
        singles(context, 493, 431, 2, 31);
      }
      return;
    }
    if (task.feld) {
      zaehlfeld(context, task, phase);
      return;
    }
    const blue = "#5ba2c6";
    const brown = "#d4a165";

    switch (task.darstellung) {
      // Hafen-Aufgaben: Bild zeigt nur die Szene, das Material steht auf der Aufgabenkarte
      case "hafen-dazu":
      case "hafen-weg":
        break;
      // Steg-Szenen: Seile liegen auf dem Tisch (x 160-600, y 380-440)
      case "seil-weg":
        rope(context, SX, 382, 10, brown, ST);
        rope(context, SX, 404, material ? 10 : task.a - task.b - 10, brown, ST);
        if (material) rope(context, SX, 426, task.a - 20, brown, ST);
        else rope(context, 492, 382, task.b, brown, 22);
        break;
      case "seil-dazu": {
        const secondRow = task.a - 10;
        const toTwenty = 10 - secondRow;
        rope(context, SX, 382, 10, blue, ST);
        rope(context, SX, 404, secondRow, blue, ST);
        if (result) {
          rope(context, SX + ST * secondRow, 404, toTwenty, brown, ST);
          rope(context, SX, 426, task.b - toTwenty, brown, ST);
        } else if (!material) {
          rope(context, 492, 382, task.b, brown, 22);
        }
        break;
      }
      // Lampenraum: Steine liegen auf dem Tisch, zehn Steine kommen aus dem Korb rechts
      case "turm-dazu":
        ten(context, 480, 430, 19);
        singles(context, 522, 484, task.a - 10, 24);
        if (result) ten(context, 606, 430, 19);
        else if (!material) ten(context, 890, 292, 14);
        break;
      case "turm-weg":
        if (material) {
          ten(context, 480, 430, 19);
          ten(context, 606, 430, 19);
        } else if (!result) {
          ten(context, 712, 200, 11);
          ten(context, 712, 242, 11);
        }
        singles(context, 560, 484, task.a - task.b, 31);
        break;
    }
  });
}

export function paintMikaFinal(canvas) {
  withCanvas(canvas, () => {});
}
