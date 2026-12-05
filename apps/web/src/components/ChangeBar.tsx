interface Props {
  /** Göreli düşüş (0.12 = %12 düşüş); negatif = metrik yükselir. */
  value: number;
  /** Ölçeğin mutlak üst sınırı; aynı grafikteki tüm çubuklar aynı değeri kullanır (tek eksen). */
  max: number;
  /** Ölçekte negatif değer varsa sıfır ortada durur (iki yönlü). */
  twoSided: boolean;
  tone?: "accent" | "neutral";
}

/**
 * Sıfırdan başlayan ince çubuk. Düşüş sıfırın sağına, yükseliş soluna uzanır; yön ayrıca metinde
 * işaretle yazılır (renk tek başına anlam taşımaz).
 */
export function ChangeBar({ value, max, twoSided, tone = "accent" }: Props) {
  const scale = max > 0 ? Math.min(1, Math.abs(value) / max) : 0;
  const zero = twoSided ? 50 : 0;
  const span = (twoSided ? 50 : 100) * scale;
  const left = value >= 0 ? zero : zero - span;
  return (
    <span className="change-bar" aria-hidden="true">
      <span
        className="change-bar__fill"
        data-tone={tone}
        data-sign={value >= 0 ? "drop" : "rise"}
        style={{ left: `${left}%`, width: `${span}%` }}
      />
      {twoSided && <span className="change-bar__zero" style={{ left: `${zero}%` }} />}
    </span>
  );
}
