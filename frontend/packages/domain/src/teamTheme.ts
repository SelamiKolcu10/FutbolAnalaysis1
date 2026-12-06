import type { TeamOut } from "@nf/api-client";

/**
 * Kulüp rengini temanın zeminine göre kullanılabilir hale getirir (saf; web ve RN).
 *
 * Kulüp renkleri ham haliyle zeminde kaybolabilir (Tottenham laciverti gece zemininde, Man City
 * açık mavisi beyaz zeminde). Burada renk tonu korunur, yalnız açıklığı kontrast eşiğine kadar
 * kaydırılır: çizgi/grafik ≥ 3:1, metin ≥ 4.5:1 (WCAG AA). Başlık şeridi kulüp renginin zemine
 * karıştırılmış iki tonudur; temanın mürekkebi her iki uçta da ≥ 4.5:1 okunur.
 */

export type TeamIdentityFields = Pick<TeamOut, "name" | "code" | "primary_color" | "secondary_color">;

export interface TeamTheme {
  code: string;
  primary: string; // ham kulüp rengi (rozet dolgusu)
  secondary: string;
  accent: string; // zeminde ≥ 3:1 (çizgi, düğüm, çubuk)
  accentText: string; // zeminde ≥ 4.5:1 (metin)
  crestFg: string; // rozet yazısı, primary üzerinde ≥ 4.5:1
  crestEdge: string; // rozet kenarı; dolgu zeminden ayrışmıyorsa görünür kenar
  heroFrom: string; // başlık şeridi (sol), mürekkep üzerinde ≥ 4.5:1
  heroTo: string;
}

type Rgb = [number, number, number];

function parseHex(hex: string): Rgb {
  const h = hex.replace("#", "");
  const full = h.length === 3 ? [...h].map((c) => c + c).join("") : h;
  return [0, 2, 4].map((i) => parseInt(full.slice(i, i + 2), 16)) as Rgb;
}

function toHex([r, g, b]: Rgb): string {
  return `#${[r, g, b].map((v) => Math.round(Math.min(255, Math.max(0, v))).toString(16).padStart(2, "0")).join("")}`;
}

function luminance(hex: string): number {
  const [r, g, b] = parseHex(hex).map((v) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  }) as Rgb;
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

export function contrastRatio(a: string, b: string): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x) as [number, number];
  return (hi + 0.05) / (lo + 0.05);
}

function rgbToHsl([r, g, b]: Rgb): Rgb {
  const [rn, gn, bn] = [r / 255, g / 255, b / 255];
  const max = Math.max(rn, gn, bn);
  const min = Math.min(rn, gn, bn);
  const l = (max + min) / 2;
  if (max === min) return [0, 0, l];
  const d = max - min;
  const s = l > 0.5 ? d / (2 - max - min) : d / (max + min);
  const h =
    max === rn ? (gn - bn) / d + (gn < bn ? 6 : 0) : max === gn ? (bn - rn) / d + 2 : (rn - gn) / d + 4;
  return [h / 6, s, l];
}

function hslToRgb([h, s, l]: Rgb): Rgb {
  if (s === 0) return [l * 255, l * 255, l * 255];
  const hue = (p: number, q: number, t: number) => {
    const tt = t < 0 ? t + 1 : t > 1 ? t - 1 : t;
    if (tt < 1 / 6) return p + (q - p) * 6 * tt;
    if (tt < 1 / 2) return q;
    if (tt < 2 / 3) return p + (q - p) * (2 / 3 - tt) * 6;
    return p;
  };
  const q = l < 0.5 ? l * (1 + s) : l + s - l * s;
  const p = 2 * l - q;
  return [hue(p, q, h + 1 / 3) * 255, hue(p, q, h) * 255, hue(p, q, h - 1 / 3) * 255];
}

/** Tonu koruyarak açıklığı zeminden uzaklaştırır; eşik sağlanınca durur. */
export function ensureContrast(color: string, ground: string, min: number): string {
  if (contrastRatio(color, ground) >= min) return color;
  const lighten = luminance(ground) < 0.18;
  const [h, s, l0] = rgbToHsl(parseHex(color));
  for (let i = 1; i <= 50; i++) {
    const l = lighten ? l0 + ((1 - l0) * i) / 50 : l0 - (l0 * i) / 50;
    const c = toHex(hslToRgb([h, s, l]));
    if (contrastRatio(c, ground) >= min) return c;
  }
  return lighten ? "#ffffff" : "#000000";
}

/** a'dan b'ye doğrusal karışım (t = 0 → a, t = 1 → b). */
export function mix(a: string, b: string, t: number): string {
  const [x, y] = [parseHex(a), parseHex(b)];
  return toHex([0, 1, 2].map((i) => x[i]! + (y[i]! - x[i]!) * t) as Rgb);
}

/** Kimliği olmayan takım için addan deterministik ton (sunucudaki yedekle aynı amaç). */
function fallbackColor(name: string): string {
  let h = 0;
  for (const ch of name) h = (h * 31 + ch.codePointAt(0)!) >>> 0;
  return toHex(hslToRgb([(h % 360) / 360, 0.55, 0.42]));
}

export function teamCode(team: Pick<TeamOut, "name" | "code">): string {
  if (team.code) return team.code;
  const letters = team.name.normalize("NFKD").replace(/[^A-Za-z0-9]/g, "").toUpperCase();
  return letters.slice(0, 3) || "---";
}

/**
 * @param ground temanın zemin rengi (ör. `surface`)
 * @param ink temanın ana metin rengi (başlık şeridindeki yazı)
 */
export function teamTheme(team: TeamIdentityFields, ground: string, ink: string): TeamTheme {
  const primary = team.primary_color ?? fallbackColor(team.name);
  const secondary = team.secondary_color ?? "#ffffff";
  const fgCandidates = [secondary, "#ffffff", "#0b1020"];
  const crestFg =
    fgCandidates.find((c) => contrastRatio(c, primary) >= 4.5) ??
    fgCandidates.reduce((a, b) => (contrastRatio(b, primary) > contrastRatio(a, primary) ? b : a));
  const crestEdge = contrastRatio(primary, ground) >= 1.5 ? primary : ensureContrast(secondary, ground, 1.5);

  // Başlık şeridi: kulüp rengi zemine karıştırılır; mürekkep iki uçta da okunur kalana kadar.
  let t = 0.35;
  while (t < 0.95 && contrastRatio(ink, mix(primary, ground, t)) < 4.5) t += 0.05;
  const heroFrom = mix(primary, ground, t);
  const heroTo = mix(primary, ground, Math.min(0.97, t + 0.4));

  return {
    code: teamCode(team),
    primary,
    secondary,
    accent: ensureContrast(primary, ground, 3),
    accentText: ensureContrast(primary, ground, 4.5),
    crestFg,
    crestEdge,
    heroFrom,
    heroTo,
  };
}
