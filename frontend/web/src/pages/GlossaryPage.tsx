import { glossary } from "@nf/domain";
import { useEffect } from "react";
import { useLocation } from "react-router";
import { useDocumentTitle } from "../platform/hooks";

/** Terim sözlüğü; `#kimlik` ile belirli terime gidilir (açılır tanımdaki "Sözlükte aç"). */
export function GlossaryPage() {
  useDocumentTitle("Sözlük");
  const { hash } = useLocation();

  useEffect(() => {
    if (!hash) return;
    document.getElementById(decodeURIComponent(hash.slice(1)))?.scrollIntoView({ block: "start" });
  }, [hash]);

  return (
    <>
      <div className="page-head">
        <div>
          <p className="eyebrow">Analiz kavramları</p>
          <h1 className="display">Sözlük</h1>
          <p className="meta" style={{ marginTop: 8, maxWidth: "62ch" }}>
            Paneldeki ağ ve analiz terimlerinin futbol dilinde karşılığı: ne ölçer, nasıl yorumlanır, nerede
            yanıltabilir.
          </p>
        </div>
      </div>
      <dl className="glossary">
        {glossary.map((e) => (
          <div key={e.id} id={e.id} className="panel glossary__entry" data-target={hash === `#${e.id}` || undefined}>
            <dt className="glossary__term">{e.term}</dt>
            <dd className="glossary__short">{e.short}</dd>
            <dd className="glossary__long">{e.long}</dd>
          </div>
        ))}
      </dl>
    </>
  );
}
