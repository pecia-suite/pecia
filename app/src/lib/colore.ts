// Conti sul colore per il selettore: RGB, HSB, Lab, CMYK con le tabelle del profilo di stampa
// (calcolate una volta da LittleCMS, `strumenti/colore_lut.py`) e il ritocco istantaneo dell'anteprima.

export type RGB = [number, number, number];
export type CMYK = [number, number, number, number];
export type Tabelle = { profilo: string; nome: string; n: number; m: number; rgb_cmyk: number[]; cmyk_rgb: number[] };

const lim = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v));

export function daHex(h: string | undefined): RGB | null {
  const m = /^#?([0-9a-f]{6})$/i.exec((h ?? '').trim());
  if (!m) return null;
  const n = parseInt(m[1], 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}
export const aHex = (c: RGB) => '#' + c.map((v) => Math.round(lim(v, 0, 255)).toString(16).padStart(2, '0')).join('').toUpperCase();

// ---- HSB (H 0–360, S e B 0–100)
export function aHsb([r, g, b]: RGB): [number, number, number] {
  const R = r / 255, G = g / 255, B = b / 255;
  const mx = Math.max(R, G, B), mn = Math.min(R, G, B), d = mx - mn;
  let h = 0;
  if (d) h = mx === R ? ((G - B) / d) % 6 : mx === G ? (B - R) / d + 2 : (R - G) / d + 4;
  return [(h * 60 + 360) % 360, mx ? (d / mx) * 100 : 0, mx * 100];
}
export function daHsb(h: number, s: number, v: number): RGB {
  const S = s / 100, V = v / 100;
  const f = (n: number) => {
    const k = (n + h / 60) % 6;
    return 255 * (V - V * S * Math.max(0, Math.min(k, 4 - k, 1)));
  };
  return [f(5), f(3), f(1)];
}

// ---- Lab (D65, come lo vede uno schermo sRGB)
const lin = (c: number) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
const gam = (c: number) => (c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055);
export function aLab([r, g, b]: RGB): [number, number, number] {
  const R = lin(r / 255), G = lin(g / 255), B = lin(b / 255);
  const x = (0.4124 * R + 0.3576 * G + 0.1805 * B) / 0.95047;
  const y = 0.2126 * R + 0.7152 * G + 0.0722 * B;
  const z = (0.0193 * R + 0.1192 * G + 0.9505 * B) / 1.08883;
  const f = (t: number) => (t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116);
  return [116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))];
}
/** → [rgb, dentro?]: un Lab fuori dallo schermo sRGB si avvicina al più vicino e lo dice */
export function daLab(L: number, a: number, b: number): [RGB, boolean] {
  const fy = (L + 16) / 116, fx = fy + a / 500, fz = fy - b / 200;
  const inv = (t: number) => (t ** 3 > 0.008856 ? t ** 3 : (t - 16 / 116) / 7.787);
  const X = inv(fx) * 0.95047, Y = inv(fy), Z = inv(fz) * 1.08883;
  const v = [
    3.2406 * X - 1.5372 * Y - 0.4986 * Z,
    -0.9689 * X + 1.8758 * Y + 0.0415 * Z,
    0.0557 * X - 0.204 * Y + 1.057 * Z,
  ].map((c) => gam(c) * 255);
  const dentro = v.every((c) => c > -1 && c < 256);
  return [v.map((c) => lim(c, 0, 255)) as RGB, dentro];
}
export const deltaE = (p: RGB, q: RGB) => {
  const a = aLab(p), b = aLab(q);
  return Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
};

// ---- CMYK dalle tabelle del profilo
/** sRGB → CMYK (0–100), interpolazione trilineare nella griglia N³ */
export function aCmyk(t: Tabelle, c: RGB): CMYK {
  const n = t.n, s = (n - 1) / 255;
  const p = c.map((v) => lim(v, 0, 255) * s);
  const i = p.map((v) => Math.min(n - 2, Math.floor(v)));
  const f = p.map((v, k) => v - i[k]);
  const out: CMYK = [0, 0, 0, 0];
  for (let dr = 0; dr < 2; dr++)
    for (let dg = 0; dg < 2; dg++)
      for (let db = 0; db < 2; db++) {
        const w = (dr ? f[0] : 1 - f[0]) * (dg ? f[1] : 1 - f[1]) * (db ? f[2] : 1 - f[2]);
        if (!w) continue;
        const o = (((i[0] + dr) * n + i[1] + dg) * n + i[2] + db) * 4;
        for (let k = 0; k < 4; k++) out[k] += w * t.rgb_cmyk[o + k];
      }
  return out;
}
/** CMYK (0–100) → sRGB, interpolazione quadrilineare nella griglia M⁴ */
export function daCmyk(t: Tabelle, c: CMYK): RGB {
  const m = t.m, s = (m - 1) / 100;
  const p = c.map((v) => lim(v, 0, 100) * s);
  const i = p.map((v) => Math.min(m - 2, Math.floor(v)));
  const f = p.map((v, k) => v - i[k]);
  const out: RGB = [0, 0, 0];
  for (let q = 0; q < 16; q++) {
    const d = [(q >> 3) & 1, (q >> 2) & 1, (q >> 1) & 1, q & 1];
    let w = 1;
    for (let k = 0; k < 4; k++) w *= d[k] ? f[k] : 1 - f[k];
    if (!w) continue;
    const o = ((((i[0] + d[0]) * m + i[1] + d[1]) * m + i[2] + d[2]) * m + i[3] + d[3]) * 3;
    for (let k = 0; k < 3; k++) out[k] += w * t.cmyk_rgb[o + k];
  }
  return out;
}
/** copertura totale limitata: si toglie dai tre colori, il nero resta (come Crea copertina) */
export function limitaInchiostro(c: CMYK, massimo: number): CMYK {
  const tot = c[0] + c[1] + c[2] + c[3];
  if (tot <= massimo) return c;
  const f = Math.max(0, massimo - c[3]) / Math.max(1e-6, c[0] + c[1] + c[2]);
  return [c[0] * f, c[1] * f, c[2] * f, c[3]];
}
export const tondo = (c: number[]) => c.map((v) => Math.round(v));

// ---- ritocco istantaneo dell'anteprima: i pixel vicini al colore di prima si spostano verso quello nuovo,
// in proporzione alla vicinanza (così anche i bordi sfumati dei testi seguono il colore). È solo un'anticipazione:
// la copertina vera si rifà quando si lascia lo slider.
export function ritocca(sorgente: ImageData, destinazione: ImageData, da: RGB, a: RGB, tolleranza = 96) {
  const s = sorgente.data, d = destinazione.data;
  const dr = a[0] - da[0], dg = a[1] - da[1], db = a[2] - da[2];
  const t2 = tolleranza * tolleranza;
  for (let i = 0; i < s.length; i += 4) {
    const r = s[i], g = s[i + 1], b = s[i + 2];
    const x = r - da[0], y = g - da[1], z = b - da[2];
    const q = x * x + y * y + z * z;
    if (q >= t2) {
      d[i] = r; d[i + 1] = g; d[i + 2] = b;
    } else {
      const w = 1 - Math.sqrt(q) / tolleranza;
      d[i] = r + dr * w; d[i + 1] = g + dg * w; d[i + 2] = b + db * w;
    }
    d[i + 3] = s[i + 3];
  }
}
