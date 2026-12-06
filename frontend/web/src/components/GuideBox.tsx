import { guides, type ScreenId } from "@nf/domain";
import { ArrowRight, Compass, X } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";
import { screenHref } from "../app/links";
import { guideDismissals } from "../platform/dismissals";
import { RichText } from "./Term";

/**
 * "Bu ekran ne söylüyor?" kutusu: açık başlar, kapatılınca o ekran için kapalı kalır ve yerine
 * küçük bir "Nasıl okunur?" düğmesi görünür. Sıradaki adımlar takım bağlamıyla adrese çevrilir.
 */
export function GuideBox({
  screen,
  teamId,
  playerId,
}: {
  screen: ScreenId;
  teamId?: string | null;
  playerId?: string | null;
}) {
  const guide = guides[screen];
  const [dismissed, setDismissed] = useState(() => guideDismissals.isDismissed(screen));
  if (!guide) return null;

  const toggle = (v: boolean) => {
    guideDismissals.set(screen, v);
    setDismissed(v);
  };

  if (dismissed) {
    return (
      <button type="button" className="guide-toggle" onClick={() => toggle(false)} aria-expanded="false">
        <Compass aria-hidden="true" /> Bu ekran nasıl okunur?
      </button>
    );
  }

  const next = guide.next
    .map((n) => ({ ...n, href: screenHref(n.screen, { teamId, playerId }) }))
    .filter((n): n is typeof n & { href: string } => n.href !== null);

  return (
    <section className="guide" aria-labelledby={`guide-${screen}`}>
      <div className="guide__head">
        <h2 className="guide__title" id={`guide-${screen}`}>
          <Compass aria-hidden="true" /> Bu ekran ne söylüyor?
        </h2>
        <button type="button" className="btn btn--ghost" onClick={() => toggle(true)} aria-label="Rehberi gizle">
          <X aria-hidden="true" /> Gizle
        </button>
      </div>
      <p className="guide__says">
        <RichText text={guide.says} />
      </p>
      <ul className="guide__how">
        {guide.howToRead.map((line) => (
          <li key={line}>
            <RichText text={line} />
          </li>
        ))}
      </ul>
      {next.length > 0 && (
        <nav className="guide__next" aria-label="Sıradaki adım">
          <span className="guide__next-label">Sıradaki adım</span>
          {next.map((n) => (
            <Link key={n.screen} className="chip-link" to={n.href}>
              {n.label} <ArrowRight aria-hidden="true" />
            </Link>
          ))}
        </nav>
      )}
    </section>
  );
}
