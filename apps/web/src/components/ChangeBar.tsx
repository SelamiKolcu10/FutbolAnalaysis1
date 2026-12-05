import { barGeometry } from "@nf/domain";

interface Props {
  /** Göreli düşüş (0.12 = %12 düşüş); negatif = metrik yükselir. */
  value: number;
  /** Ortak ölçek (`changeDomain`); aynı grafikteki tüm çubuklar aynı değeri kullanır (tek eksen). */
  domain: { lo: number; hi: number };
  tone?: "accent" | "neutral";
}

/**
 * Sıfırdan başlayan ince çubuk. Düşüş sıfırın sağına, yükseliş soluna uzanır; yön ayrıca metinde
 * işaretle yazılır (renk tek başına anlam taşımaz). Ölçek dışındaki değer kenarda kesilir.
 */
export function ChangeBar({ value, domain, tone = "accent" }: Props) {
  const { zero, start, end, clipped } = barGeometry(value, domain);
  return (
    <span className="change-bar" aria-hidden="true">
      <span
        className="change-bar__fill"
        data-tone={tone}
        data-sign={value >= 0 ? "drop" : "rise"}
        data-clipped={clipped || undefined}
        style={{ left: `${start * 100}%`, width: `${(end - start) * 100}%` }}
      />
      {domain.lo < 0 && <span className="change-bar__zero" style={{ left: `${zero * 100}%` }} />}
    </span>
  );
}
