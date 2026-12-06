/**
 * Veri kaynağı bildirimi: `/v1/sources` özetinden altbilgi metni. Saf; web ve mobilde aynı.
 * Sonuçlar girdi lisanslarının kısıtlarını miras alır (en kısıtlayıcı izin kazanır).
 */
import type { SourcesOut } from "@nf/api-client";

export interface SourceNotice {
  /** Zorunlu atıflar, sıralı ve benzersiz. */
  attributions: string[];
  /** Ticari kullanım kapalıysa kullanıcıya gösterilecek uyarı; açıksa null. */
  restriction: string | null;
}

/** Kaynak bilgisi yoksa (yüklenmedi, boş) null: arayüz genel atfa düşer. */
export function sourceNotice(sources: SourcesOut | undefined): SourceNotice | null {
  if (!sources || sources.datasets.length === 0) return null;
  const { summary } = sources;
  let restriction: string | null = null;
  if (!summary.commercial_use) {
    restriction = summary.license_ids.includes("unknown")
      ? "Ticari kullanım izni yok: bazı veri setlerinin lisans etiketi eksik."
      : "Ticari kullanım izni yok: kaynak lisanslarından en az biri izin vermiyor.";
  }
  return { attributions: summary.attributions, restriction };
}
