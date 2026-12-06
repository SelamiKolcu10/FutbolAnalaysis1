import { glossaryEntry, parseRichText } from "@nf/domain";
import { useEffect, useId, useRef, useState, type ReactNode } from "react";
import { Link } from "react-router";
import { glossaryHref } from "../app/links";

/**
 * Sözlük terimi: kesikli alt çizgili düğme; tıklama/dokunma ya da klavyeyle açılan kısa tanım.
 * Esc veya dışarı tıklama kapatır. Bilinmeyen terim düz metin olarak kalır.
 */
export function Term({ id, children }: { id: string; children?: ReactNode }) {
  const entry = glossaryEntry(id);
  const [open, setOpen] = useState(false);
  const popId = useId();
  const ref = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    const onDown = (e: PointerEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("keydown", onKey);
    document.addEventListener("pointerdown", onDown);
    return () => {
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("pointerdown", onDown);
    };
  }, [open]);

  if (!entry) return <>{children}</>;
  return (
    <span className="term" ref={ref}>
      <button
        type="button"
        className="term__button"
        aria-expanded={open}
        aria-controls={popId}
        onClick={() => setOpen((v) => !v)}
      >
        {children ?? entry.term}
      </button>
      {open && (
        <span className="term__pop" id={popId} role="note">
          <strong>{entry.term}</strong>
          {entry.short}
          <br />
          <Link to={glossaryHref(entry.id)} onClick={() => setOpen(false)}>
            Sözlükte aç
          </Link>
        </span>
      )}
    </span>
  );
}

/** `[[kimlik|metin]]` işaretli içerik metnini terimlerle birlikte çizer. */
export function RichText({ text }: { text: string }) {
  return (
    <>
      {parseRichText(text, (id) => glossaryEntry(id)?.term ?? id).map((part, i) =>
        "term" in part ? (
          <Term key={i} id={part.term}>
            {part.text}
          </Term>
        ) : (
          <span key={i}>{part.text}</span>
        ),
      )}
    </>
  );
}
