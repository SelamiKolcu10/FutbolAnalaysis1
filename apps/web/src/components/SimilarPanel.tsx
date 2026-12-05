import type { PhaseGroup } from "@nf/api-client";
import { SIMILARITY_CHECK, formatPercent, phaseLabel, similarView, usePlayerSimilar, useTeams } from "@nf/domain";
import { useId } from "react";
import { Link } from "react-router";
import { playerHref } from "../app/links";
import { Skeleton } from "./States";

/**
 * "Benzer roller": aynı ligde rol profili en çok benzeyen oyuncular (SimRank). Tanımlayıcıdır;
 * transfer önerisi değildir. Güven düzeyi faza göre doğrulamadan gelir (savunma zayıf).
 */
export function SimilarPanel({
  playerId,
  phase,
  competitionId,
}: {
  playerId: string;
  phase: PhaseGroup;
  competitionId?: string; // seçili takımın ligi (lig değiştiren oyuncunun iki sıralaması var)
}) {
  const titleId = useId();
  const similar = usePlayerSimilar(playerId);
  const teams = useTeams();
  const view = similarView(similar.data, phase, teams.data ?? [], 5, competitionId);
  const phaseName = phaseLabel(phase).toLocaleLowerCase("tr-TR");

  return (
    <section className="panel similar" aria-labelledby={titleId}>
      <div className="roster__head">
        <h2 className="section-title" id={titleId}>
          Benzer roller
        </h2>
        {view && <span className="similar__level">Güven: {view.level}</span>}
      </div>

      {similar.isPending && (
        <div aria-busy="true" style={{ display: "grid", gap: 12, marginTop: 12 }}>
          <span className="visually-hidden" role="status">
            Benzer roller yükleniyor…
          </span>
          {Array.from({ length: 3 }, (_, i) => (
            <Skeleton key={i} height={20} width={`${60 - i * 10}%`} />
          ))}
        </div>
      )}

      {similar.isError && (
        <p className="meta" style={{ marginTop: 8 }}>
          Benzer roller yüklenemedi.{" "}
          <button type="button" className="btn btn--secondary" onClick={() => similar.refetch()}>
            Tekrar dene
          </button>
        </p>
      )}

      {similar.isSuccess && !view && (
        <p className="meta" style={{ marginTop: 8 }}>
          Bu oyuncu {phaseName} fazında karşılaştırmaya girmiyor: sezonda en az{" "}
          {SIMILARITY_CHECK.minMinutes} dakika oynamış saha oyuncuları karşılaştırılır.
        </p>
      )}

      {view && (
        <div className="similar__body">
          <ol className="successors__list">
            {view.items.map((s) => (
              <li key={s.playerId} className="successor">
                <span className="successor__rank num">{s.rank}</span>
                <Link className="successor__name" to={playerHref(s.playerId, s.teamId, phase)} title={s.name} lang="en">
                  {s.label}
                </Link>
                <span className="successor__detail" lang="en">
                  {s.teamName}
                </span>
              </li>
            ))}
          </ol>
          <p className="successors__note">
            Aynı ligde, {phaseName} fazındaki rol profili (bölge payı ve pas ağındaki yeri) en çok
            benzeyen oyuncular; en az {SIMILARITY_CHECK.minMinutes} dk, kaleci hariç. Sezonun iki yarısı
            karşılaştırıldığında bir oyuncu bu fazda ilk 10 benzerde kendini {formatPercent(view.hit10)}{" "}
            oranında buluyor ({SIMILARITY_CHECK.leagues} lig)
            {view.level === "zayıf" ? "; bu fazda olay verisi seyrek, sıralamaya temkinli bakın" : ""}. Benzer
            rol, transfer önerisi değildir.
          </p>
        </div>
      )}
    </section>
  );
}
