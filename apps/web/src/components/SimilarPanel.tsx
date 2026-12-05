import type { PhaseGroup } from "@nf/api-client";
import {
  OTHER_LEAGUES_CHECK,
  SIMILARITY_CHECK,
  formatPercent,
  otherLeaguesView,
  phaseLabel,
  similarView,
  usePlayerSimilar,
  usePlayerSimilarOtherLeagues,
  useTeams,
} from "@nf/domain";
import { useId } from "react";
import { Link } from "react-router";
import { playerHref } from "../app/links";
import { Skeleton } from "./States";

/**
 * "Benzer roller": rol profili en çok benzeyen oyuncular (SimRank), önce kendi liginde, sonra diğer
 * liglerde (birleşik havuz, Faz 5i). Tanımlayıcıdır; transfer önerisi değildir. Güven düzeyi her
 * liste ve faz için doğrulamadan gelir (savunma zayıf).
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
  const ownId = useId();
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
        <section className="similar__group" aria-labelledby={ownId}>
          <div className="successors__head">
            <h3 className="successors__title" id={ownId}>
              Kendi liginde
            </h3>
            <span className="similar__level">Güven: {view.level}</span>
          </div>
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
        </section>
      )}

      {view && <OtherLeagues playerId={playerId} phase={phase} competitionId={competitionId} />}
    </section>
  );
}

/** Diğer liglerde benzer roller; sonuç yoksa (tek lig yayınlandı) hiç görünmez. */
function OtherLeagues({
  playerId,
  phase,
  competitionId,
}: {
  playerId: string;
  phase: PhaseGroup;
  competitionId?: string;
}) {
  const titleId = useId();
  const other = usePlayerSimilarOtherLeagues(playerId);
  const teams = useTeams();
  const view = otherLeaguesView(other.data, phase, teams.data ?? [], 5, competitionId);

  if (other.isError) {
    return (
      <p className="meta similar__group">
        Diğer liglerdeki benzerler yüklenemedi.{" "}
        <button type="button" className="btn btn--secondary" onClick={() => other.refetch()}>
          Tekrar dene
        </button>
      </p>
    );
  }
  if (!view) return null;

  return (
    <section className="similar__group" aria-labelledby={titleId}>
      <div className="successors__head">
        <h3 className="successors__title" id={titleId}>
          Diğer liglerde
        </h3>
        <span className="similar__level">Güven: {view.level}</span>
      </div>
      <div className="similar__body">
        <ol className="successors__list">
          {view.items.map((s) => (
            <li key={s.playerId} className="successor">
              <span className="successor__rank num">{s.rank}</span>
              <Link className="successor__name" to={playerHref(s.playerId, s.teamId, phase)} title={s.name} lang="en">
                {s.label}
              </Link>
              <span className="successor__detail">
                <span lang="en">{s.teamName}</span>
                {s.league ? ` · ${s.league}` : ""}
              </span>
            </li>
          ))}
        </ol>
        <p className="successors__note">
          Üç ligin birleşik havuzunda ({OTHER_LEAGUES_CHECK.candidates} oyuncu) kendi ligi dışından, aynı
          yöntemle en çok benzeyen oyuncular. Havuz lig içinin üç katı olduğundan doğrulama ilk{" "}
          {OTHER_LEAGUES_CHECK.k}'a bakar: bir oyuncu bu fazda kendini {formatPercent(view.hitK)} oranında
          buluyor. İlk 5 benzerde sorguyla aynı mevkideki oyuncu payı {formatPercent(view.samePosition)}{" "}
          (kendi liginde {formatPercent(view.samePositionOwn)})
          {view.level === "zayıf" ? "; bu fazda olay verisi seyrek, sıralamaya temkinli bakın" : ""}.
        </p>
      </div>
    </section>
  );
}
