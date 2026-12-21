
// v4RealisticAsphalt: adds fine aggregate grain & subtle tire tracks
function enhanceAsphaltCanvas(ctx: CanvasRenderingContext2D, w: number, h: number) {
  const img = ctx.getImageData(0, 0, w, h);
  const d = img.data;
  for (let i = 0; i < d.length; i += 4) {
    const n = (Math.random() - 0.5) * 26;
    d[i] = Math.max(0, Math.min(255, d[i] + n));
    d[i + 1] = Math.max(0, Math.min(255, d[i + 1] + n));
    d[i + 2] = Math.max(0, Math.min(255, d[i + 2] + n));
  }
  ctx.putImageData(img, 0, 0);
  // Subtle dark tire wear strips
  ctx.fillStyle = "rgba(0,0,0,0.09)";
  ctx.fillRect(w * 0.22, 0, w * 0.14, h);
  ctx.fillRect(w * 0.64, 0, w * 0.14, h);
}
import * as THREE from "three";

export function randomGenerator(seed: number): () => number {
  let state = Math.abs(Math.floor(seed)) || 1;
  return () => {
    state = (state * 16807) % 2147483647;
    return state / 2147483647;
  };
}

function canvasMap(width: number, height: number, draw: (ctx: CanvasRenderingContext2D) => void): THREE.CanvasTexture {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d")!;
  draw(ctx);
  const map = new THREE.CanvasTexture(canvas);
  map.colorSpace = THREE.SRGBColorSpace;
  map.wrapS = THREE.RepeatWrapping;
  map.wrapT = THREE.RepeatWrapping;
  map.anisotropy = 4;
  return map;
}

export function asphalt(): THREE.CanvasTexture {
  return canvasMap(512, 512, ctx => {
    const rng = randomGenerator(551);
    ctx.fillStyle = "#555859";
    ctx.fillRect(0, 0, 512, 512);
    for (let i = 0; i < 55000; i++) {
      const shade = 51 + Math.floor(rng() * 77);
      ctx.fillStyle = `rgba(${shade},${shade},${shade + 2},0.43)`;
      ctx.fillRect(rng() * 512, rng() * 512, 0.45 + rng() * 2.5, 0.5 + rng() * 1.8);
    }
    for (let i = 0; i < 14; i++) {
      ctx.strokeStyle = "rgba(25,27,27,0.18)";
      ctx.lineWidth = 0.5 + rng();
      let x = rng() * 512;
      let y = rng() * 512;
      ctx.beginPath();
      ctx.moveTo(x, y);
      for (let j = 0; j < 8; j++) {
        x += rng() * 9 - 4.5;
        y += rng() * 8;
        ctx.lineTo(x, y);
      }
      ctx.stroke();
    }
    for (const x of [105, 390]) {
      ctx.fillStyle = "rgba(24,27,27,0.07)";
      ctx.fillRect(x, 0, 29, 512);
    }
  });
}

export function grass(): THREE.CanvasTexture {
  return canvasMap(256, 256, ctx => {
    const rng = randomGenerator(77);
    ctx.fillStyle = "#77954b";
    ctx.fillRect(0, 0, 256, 256);
    for (let i = 0; i < 17000; i++) {
      const green = 83 + Math.floor(rng() * 93);
      ctx.fillStyle = `rgba(${green - 34},${green},${green / 2},0.62)`;
      ctx.fillRect(rng() * 256, rng() * 256, 1 + rng(), 1 + rng() * 4);
    }
  });
}

export function concrete(): THREE.CanvasTexture {
  return canvasMap(256, 128, ctx => {
    const rng = randomGenerator(122);
    ctx.fillStyle = "#b9b9ae";
    ctx.fillRect(0, 0, 256, 128);
    for (let i = 0; i < 2600; i++) {
      ctx.fillStyle = rng() > 0.5 ? "#a8a99f" : "#ccccc3";
      ctx.fillRect(rng() * 256, rng() * 128, 1.4, 1.4);
    }
    for (let i = 0; i < 4; i++) {
      ctx.fillStyle = i % 2 ? "#e7e6db" : "#272b2b";
      ctx.fillRect(i * 64, 44, 64, 45);
    }
  });
}

export function signTexture(top: string, bottom: string, background = "#075d40"): THREE.CanvasTexture {
  return canvasMap(768, 256, ctx => {
    ctx.fillStyle = background;
    ctx.fillRect(0, 0, 768, 256);
    ctx.strokeStyle = "#f5f4e9";
    ctx.lineWidth = 7;
    ctx.strokeRect(8, 8, 752, 240);
    ctx.textAlign = "center";
    ctx.fillStyle = "#ffffff";
    ctx.font = "bold 54px Arial";
    ctx.fillText(top, 384, 100, 714);
    ctx.font = "bold 48px sans-serif";
    ctx.fillText(bottom, 384, 189, 712);
  });
}

export function skyTexture(mode: number): THREE.CanvasTexture {
  return canvasMap(16, 512, ctx => {
    const g = ctx.createLinearGradient(0, 0, 0, 512);
    if (mode === 2) {
      g.addColorStop(0, "#030b1d");
      g.addColorStop(0.58, "#122a48");
      g.addColorStop(1, "#59677b");
    } else if (mode === 1) {
      g.addColorStop(0, "#445b83");
      g.addColorStop(0.55, "#bf8e7d");
      g.addColorStop(1, "#f2c58c");
    } else {
      g.addColorStop(0, "#5594c6");
      g.addColorStop(0.58, "#9ac7df");
      g.addColorStop(1, "#d8e4e5");
    }
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 16, 512);
  });
}
