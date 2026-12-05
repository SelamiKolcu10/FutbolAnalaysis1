import type { PhaseGroup, PlayerImpactOut } from "@nf/api-client";
import { REPLACEMENT_RULE, formatPercent, replacementView } from "@nf/domain";
import { useId } from "react";
import { Link } from "react-router";
import { playerHref } from "../app/links";

/**
 * "Yerine kim oynar?": kurala göre olası yedek (aynı mevki, sonra dakika) ve oyuncu yokken
 * gerçekte ilk 11'e girenler. Yedek sonucu olmayan eski satırlarda hiç çizilmez.
 */
export function ReplacementPanel({
  player,
  position,
  teamId,
  phase,
}: {
  player: PlayerImpactOut;
  position: string | null | undefined;
  teamId: string;
  phase: PhaseGroup;
}) {
  const titleId = useId();
  const view = replacementView(player, position);
  if (!view) return null;
  const { recentMatches, hit1, hit3, leagues } = REPLACEMENT_RULE;
  return (
    <section className="successors" aria-labelledby={titleId}>
      <div className="successors__head">
        <h3 className="successors__title" id={titleId}>
          Yerine kim oynar?
        </h3>
        <span className="meta">İlk 11 dışından · aynı mevki, sonra dakika</span>
      </div>
      {view.likely.length === 0 ? (
        <p className="impact__basis">Kurala uyan aday yok.</p>
      ) : (
        <ol className="successors__list">
          {view.likely.map((c) => (
            <li key={c.playerId} className="successor" data-same={c.samePosition}>
              <span className="successor__rank num">{c.rank}</span>
              <Link className="successor__name" to={playerHref(c.playerId, teamId, phase)} title={c.name} lang="en">
                {c.label}
              </Link>
              <span className="successor__detail num">{c.detail}</span>
              {c.observedMatches > 0 && (
                <span className="successor__seen num" title="Oyuncu yokken ilk 11'e girdiği maç sayısı">
                  Gerçekte {c.observedMatches} maç
                </span>
              )}
            </li>
          ))}
        </ol>
      )}
      <div className="successors__observed">
        <p className="impact__kind">Yokken gerçekte</p>
        {view.observed.length > 0 && (
          <p className="successors__names num">
            {view.observed.map((o, i) => (
              <span key={o.playerId} title={o.name} lang="en">
                {i > 0 ? ", " : ""}
                {o.label} ({o.matches} maç)
              </span>
            ))}
          </p>
        )}
        <p className="impact__basis">{view.observedNote}</p>
      </div>
      <p className="successors__note">
        Oyuncunun son ilk 11'indeki oyuncular zaten sahada olduğu için listede yok; son {recentMatches} maçta
        oynamayan (ayrılmış ya da sakat) saha oyuncusu da dışarıda. Kaleciye yalnızca kaleci önerilir.
        Bu kural geçmiş maçlarda hocanın gerçek tercihini ilk sırada {formatPercent(hit1)}, ilk üçte{" "}
        {formatPercent(hit3)} oranında bildi ({leagues} lig).
      </p>
    </section>
  );
}
