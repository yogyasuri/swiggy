// A slow swell of 3D hexagon tiles behind the title, kept low and faint where the words are.
const R = 58, W = R * Math.sqrt(3), COS = Math.cos(.98), SIN = Math.sin(.98), DOWN = [0, 1, 2];
export function tiles(cv) {
  const g = cv.getContext('2d');
  return t => {
    const w = cv.clientWidth, h = cv.clientHeight, d = Math.min(2, devicePixelRatio || 1); if (!w) return; if (cv.width !== Math.round(w * d) || cv.height !== Math.round(h * d)) { cv.width = Math.round(w * d); cv.height = Math.round(h * d); }
    g.setTransform(d, 0, 0, d, 0, 0); g.clearRect(0, 0, w, h); const rows = Math.ceil(h / COS / (R * 1.5) / 2) + 2, cols = Math.ceil(w / W / 2) + 1;
    for (let r = -rows; r <= rows; r++) for (let c = -cols; c <= cols; c++) {
      const x = w / 2 + (c + (r & 1) / 2) * W, y = h / 2 + r * R * 1.5 * COS, far = Math.min(1, Math.max(0, Math.hypot((x - w / 2) / (w * .56), (y - h * .5) / (h * .56)) - .42) / .5); if (!far) continue;
      const wave = .5 + .5 * Math.sin(c * .55 + r * .8 + t / 900), z = (6 + 40 * wave) * far * SIN, p = Array.from({length: 6}, (_, i) => { const a = Math.PI / 3 * i + Math.PI / 6; return [x + R * .95 * Math.cos(a), y + R * .95 * Math.sin(a) * COS]; });
      g.globalAlpha = far; DOWN.forEach(i => { const a = p[i === 2 ? 5 : i], b = p[i === 2 ? 0 : i + 1]; g.fillStyle = ['#D94600', '#C93F00', '#E84B00'][i]; g.beginPath(); g.moveTo(...a); g.lineTo(...b); g.lineTo(b[0], b[1] - z); g.lineTo(a[0], a[1] - z); g.fill(); });
      g.fillStyle = `rgb(255 ${Math.round(88 + 34 * wave)} ${Math.round(8 + 50 * wave)})`; g.beginPath(); p.forEach(([a, b], i) => i ? g.lineTo(a, b - z) : g.moveTo(a, b - z)); g.closePath(); g.fill();
    }
    g.globalAlpha = 1;
  };
}
