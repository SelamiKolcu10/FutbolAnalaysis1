import type { ReactNode } from "react";

/** Özet kutucuğu: küçük büyük harf etiket, iri değer, isteğe bağlı açıklama. */
export function StatTile({
  label,
  value,
  hint,
  tone = "plain",
  lang,
}: {
  label: ReactNode;
  value: ReactNode;
  hint?: ReactNode;
  tone?: "plain" | "team" | "accent";
  lang?: string;
}) {
  return (
    <div className="stat-tile">
      <dt className="stat-tile__label">{label}</dt>
      <dd className={tone === "plain" ? "stat-tile__value" : `stat-tile__value stat-tile__value--${tone}`} lang={lang}>
        {value}
      </dd>
      {hint && <dd className="stat-tile__hint">{hint}</dd>}
    </div>
  );
}

export function StatTiles({ children, label }: { children: ReactNode; label: string }) {
  return (
    <dl className="stat-tiles" aria-label={label}>
      {children}
    </dl>
  );
}
