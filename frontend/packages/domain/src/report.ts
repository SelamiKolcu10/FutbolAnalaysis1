import type { ReportPlayer, ReportSection } from "@nf/api-client";
import { formatChange } from "./impact";

/**
 * Rakip raporu: mevcut, doğrulanmış sonuçların özeti — yeni bir model değil. Her bölüm bir soruya
 * cevap verir; değer biçimi bölüme göredir.
 */
export type ReportSectionKey = "build_up" | "threat" | "press" | "dependency_attack" | "dependency_defence";

export interface ReportSectionDef {
  key: ReportSectionKey;
  title: string;
  help: string;
  unit: string;
  format: (value: number) => string;
}

const DEFS: Record<ReportSectionKey, ReportSectionDef> = {
  build_up: {
    key: "build_up",
    title: "Oyunu kuranlar",
    help: "Hücum pas ağındaki pay (PageRank): top en çok bu oyuncular üzerinden dolaşır.",
    unit: "ağ payı",
    format: (v) => `%${Math.round(v * 100)}`,
  },
  threat: {
    key: "threat",
    title: "Tehlike yaratanlar",
    help: "Beklenen tehdit (xT) katkısı, 90 dakikada: topu gol olasılığı daha yüksek bölgelere taşıma.",
    unit: "xT / 90",
    format: (v) => v.toLocaleString("tr-TR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }),
  },
  press: {
    key: "press",
    title: "Baskıyı başlatanlar",
    help: "Savunma fazında baskı sonrası takım arkadaşının topu kazandığı durumlar, 90 dakikada.",
    unit: "pres / 90",
    format: (v) => v.toLocaleString("tr-TR", { minimumFractionDigits: 1, maximumFractionDigits: 1 }),
  },
  dependency_attack: {
    key: "dependency_attack",
    title: "Hücumda bağımlılık",
    help: "Oyuncu çıkarılınca topun takım içindeki dolaşımı ne kadar düşer (yapısal); gerçekte yokken ne oldu. Doğrulamada uyum zayıf (Spearman ≈ 0,16).",
    unit: "yapısal düşüş",
    format: formatChange,
  },
  dependency_defence: {
    key: "dependency_defence",
    title: "Preste bağımlılık",
    help: "Oyuncu çıkarılınca pres zinciri ne kadar zayıflar. Olay verisinde zincir seyrek; doğrulamada uyum zayıf (Spearman ≈ 0,15).",
    unit: "yapısal düşüş",
    format: formatChange,
  },
};

export function isReportSection(key: string): key is ReportSectionKey {
  return key in DEFS;
}

export function reportSection(section: Pick<ReportSection, "key">): ReportSectionDef | null {
  return isReportSection(section.key) ? DEFS[section.key] : null;
}

/** Bağımlılık satırının gözlenen etki ve yedek notu; diğer bölümlerde boş. */
export function dependencyNote(player: ReportPlayer): string | null {
  const parts: string[] = [];
  if (player.observed != null && player.observed_absent != null) {
    parts.push(`Gerçekte ${formatChange(player.observed)} (${player.observed_absent} maç yokken)`);
  }
  if (player.replacement_name) parts.push(`Olası yedek: ${player.replacement_name}`);
  return parts.length ? parts.join(" · ") : null;
}
