const WIDTH = 1000;
const HEIGHT = 562.5;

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
    const blue = "#5ba2c6";
    const brown = "#d4a165";

    switch (task.darstellung) {
      case "hafen-dazu":
        ten(context, 500, 399, 27);
        singles(context, 680, 426, result ? task.a + task.b - 10 : task.a - 10, 28);
        if (!result && !material) singles(context, 222, 429, task.b, 28);
        break;
      case "hafen-weg":
        ten(context, 500, 399, 27);
        singles(context, 680, 426, (material ? task.a : task.a - task.b) - 10, 28);
        if (!material) singles(context, 250, 411, task.b, 26);
        break;
      case "seil-weg":
        rope(context, 288, 432, 10, brown);
        rope(context, 288, 471, material ? 10 : task.a - task.b - 10, brown);
        if (material) rope(context, 288, 508, task.a - 20, brown);
        else rope(context, 779, 460, task.b, brown, 28);
        break;
      case "seil-dazu": {
        const secondRow = task.a - 10;
        const toTwenty = 10 - secondRow;
        rope(context, 288, 432, 10, blue);
        rope(context, 288, 471, secondRow, blue);
        if (result) {
          rope(context, 288 + 37 * secondRow, 471, toTwenty, brown);
          rope(context, 288, 508, task.b - toTwenty, brown);
        } else if (!material) {
          rope(context, 779, 460, task.b, brown, 28);
        }
        break;
      }
      case "turm-dazu":
        ten(context, 385, 392, 19);
        singles(context, 425, 446, task.a - 10, 24);
        if (result) ten(context, 511, 392, 19);
        else if (!material) ten(context, 714, 352, 16);
        break;
      case "turm-weg":
        if (material) {
          ten(context, 385, 392, 19);
          ten(context, 511, 392, 19);
        } else if (!result) {
          ten(context, 657, 281, 19);
          ten(context, 774, 280, 19);
        } else {
          beam(context);
        }
        singles(context, 493, 431, task.a - task.b, 31);
        break;
    }
  });
}

export function paintMikaFinal(canvas) {
  withCanvas(canvas, (context) => {
    beam(context);
    singles(context, 493, 431, 2, 31);
  });
}
