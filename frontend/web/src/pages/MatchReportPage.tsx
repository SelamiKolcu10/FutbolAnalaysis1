import { ApiError, type TeamMatchReportOut } from "@nf/api-client";
import {
  NOTABLE_Z,
  flowRows,
  formatIndicator,
  formatMatchDate,
  formatZ,
  indicatorLabel,
  isNotable,
  labelName,
  useMatchReport,
  useTeams,
} from "@nf/domain";
import { useParams, useSearchParams } from "react-router";
import { Crumbs } from "../components/Crumbs";
import { EmptyState, ErrorState, PageSkeleton } from "../components/States";
import { GuideBox } from "../components/GuideBox";
import { useDocumentTitle } from "../platform/hooks";
import { teamHref, teamMatchesHref, teamsHref } from "../app/links";

/** Maç sonrası raporu: iki takımın göstergeleri, kendi sezon tabanlarına göre (betimsel). */
export function MatchReportPage() {
  const { matchId = "" } = useParams();
  const [params] = useSearchParams();
  const teamId = params.get("takim");
  const teams = useTeams();
  const report = useMatchReport(matchId);
  const team = teams.data?.find((t) => t.team_id === teamId);
  const data = report.data;
  const title = data ? `${data.home.team_name} – ${data.away.team_name}` : "Maç raporu";
  useDocumentTitle(data ? `${title} · Maç raporu` : undefined);

  const crumbs = [
    { label: "Takımlar", to: teamsHref(team?.competition_id) },
    ...(teamId
      ? [
          { label: team?.name ?? teamId, to: teamHref(teamId) },
          { label: "Maçlar", to: teamMatchesHref(teamId) },
        ]
      : []),
    { label: "Maç raporu" },
  ];

  if (report.error instanceof ApiError && report.error.status === 404) {
    return (
      <>
        <Crumbs items={crumbs} />
        <EmptyState title="Bu maç için rapor yok">
          <p>Maç sonrası raporu henüz üretilmedi.</p>
        </EmptyState>
      </>
    );
  }
  if (report.isError) {
    return (
      <>
        <Crumbs items={crumbs} />
        <ErrorState error={report.error} onRetry={() => void report.refetch()} />
      </>
    );
  }
  if (!data) return <PageSkeleton />;

  const score =
    data.home.goals_for != null && data.away.goals_for != null ? `${data.home.goals_for}–${data.away.goals_for}` : "–";

  return (
    <>
      <Crumbs items={crumbs} />
      <div className="page-head">
        <div>
          <p className="eyebrow">Maç sonrası raporu · {formatMatchDate(data.kickoff)}</p>
          <h1 className="display">
            <span lang="en">{data.home.team_name}</span> <span className="num">{score}</span>{" "}
            <span lang="en">{data.away.team_name}</span>
          </h1>
          <div className="page-head__meta meta">
            <span>Her takım kendi sezon ortalamasıyla karşılaştırılır</span>
            <span>|z| ≥ {NOTABLE_Z.toLocaleString("tr-TR")} dikkat çeken</span>
          </div>
        </div>
      </div>
      <GuideBox screen="match" teamId={teamId} />
      <div className="match-sides">
        <TeamSide side={data.home} />
        <TeamSide side={data.away} />
      </div>
      {data.home.windows.length > 0 && <Flow home={data.home} away={data.away} />}
      <p className="provenance">
        Betimseldir: z, bu maçtaki değerin takımın aynı ligdeki diğer maçlarına göre kaç standart sapma
        uzakta olduğunu gösterir. Dikkat çeken değer sık görülür (bu veride takım-maçların yaklaşık
        yarısında en az biri); tek başına olağanüstülük ya da neden göstermez. xT yalnız başarılı
        hareketlerden.
        <br />
        Maç raporu algoritması {data.algorithm_version} · veri sürümü {data.data_version}
      </p>
    </>
  );
}

function TeamSide({ side }: { side: TeamMatchReportOut }) {
  const titleId = `side-${side.team_id}`;
  return (
    <section className="panel report-card" aria-labelledby={titleId}>
      <div className="report-card__head">
        <h2 className="section-title" id={titleId} lang="en">
          {side.team_name}
        </h2>
        <span className="meta">{side.home ? "İç saha" : "Deplasman"}</span>
      </div>
      <table className="indicator-table">
        <thead>
          <tr>
            <th scope="col">Gösterge</th>
            <th scope="col" className="num">
              Bu maç
            </th>
            <th scope="col" className="num">
              Sezon ort.
            </th>
            <th scope="col" className="num">
              z
            </th>
          </tr>
        </thead>
        <tbody>
          {side.indicators.map((i) => {
            const notable = isNotable(i);
            return (
              <tr key={i.key} className={notable ? "is-notable" : undefined}>
                <th scope="row">
                  {indicatorLabel(i.key)}
                  {notable && <span className="badge">dikkat</span>}
                </th>
                <td className="num">{formatIndicator(i.key, i.value)}</td>
                <td className="num">{formatIndicator(i.key, i.season_mean)}</td>
                <td className="num">{formatZ(i.z)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <div>
        <h3 className="report-card__sub">Öne çıkanlar (xT)</h3>
        {side.standouts.length === 0 ? (
          <p className="meta">—</p>
        ) : (
          <ol className="report-list">
            {side.standouts.map((s, n) => (
              <li key={s.player_id}>
                <span className="num report-list__rank">{n + 1}</span>
                <span className="report-list__who">
                  <span lang="en">{labelName(s)}</span>
                  <span className="meta num">{s.passes} başarılı pas</span>
                </span>
                <span className="num report-list__value">{formatIndicator("xt", s.xt)}</span>
              </li>
            ))}
          </ol>
        )}
      </div>
      {side.hub_player_name && (
        <p className="meta">
          Pas ağının merkezi: <span lang="en">{side.hub_player_name}</span>
        </p>
      )}
    </section>
  );
}

function Flow({ home, away }: { home: TeamMatchReportOut; away: TeamMatchReportOut }) {
  const rows = flowRows(home.windows, away.windows);
  return (
    <section className="panel report-card match-flow" aria-labelledby="match-flow-title">
      <div className="report-card__head">
        <h2 className="section-title" id="match-flow-title">
          Maç içi akış
        </h2>
        <span className="meta">15 dakikalık dönemler</span>
      </div>
      <p className="report-card__help">
        Dönemin xT'si büyük olan taraf vurgulu. Birinci yarı uzatması 45–60 dönemine düşer.
      </p>
      <div className="table-scroll">
        <table className="indicator-table">
          <thead>
            <tr>
              <th scope="col">Dakika</th>
              <th scope="col" className="num" lang="en">
                {home.team_name} xT
              </th>
              <th scope="col" className="num" lang="en">
                {away.team_name} xT
              </th>
              <th scope="col" className="num">
                Pas (ev / dep.)
              </th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.label}>
                <th scope="row" className="num">
                  {r.label}
                </th>
                <td className={`num${r.leader === "home" ? " is-lead" : ""}`}>{formatIndicator("xt", r.homeXt)}</td>
                <td className={`num${r.leader === "away" ? " is-lead" : ""}`}>{formatIndicator("xt", r.awayXt)}</td>
                <td className="num">
                  {r.homePasses} / {r.awayPasses}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
