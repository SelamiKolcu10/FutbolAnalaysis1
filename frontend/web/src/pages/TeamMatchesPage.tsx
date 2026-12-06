import { OUTCOME_LABEL, formatMatchDate, matchOutcome, useTeamMatches, useTeams } from "@nf/domain";
import { Link, useParams } from "react-router";
import { Crumbs } from "../components/Crumbs";
import { TeamCrest } from "../components/TeamCrest";
import { TeamHero } from "../components/TeamHero";
import { EmptyState, ErrorState, PageSkeleton } from "../components/States";
import { GuideBox } from "../components/GuideBox";
import { useDocumentTitle } from "../platform/hooks";
import { matchHref, teamHref, teamsHref } from "../app/links";

/** Takımın maç sonrası raporu olan maçları, yeniden eskiye. */
export function TeamMatchesPage() {
  const { teamId = "" } = useParams();
  const teams = useTeams();
  const matches = useTeamMatches(teamId);
  const team = teams.data?.find((t) => t.team_id === teamId);
  const name = team?.name ?? teamId;
  useDocumentTitle(team ? `${team.name} · Maçlar` : undefined);
  const crumbs = [
    { label: "Takımlar", to: teamsHref(team?.competition_id) },
    { label: name, to: teamHref(teamId) },
    { label: "Maçlar" },
  ];

  if (matches.isError) {
    return (
      <>
        <Crumbs items={crumbs} />
        <ErrorState error={matches.error} onRetry={() => void matches.refetch()} />
      </>
    );
  }
  if (!matches.data) return <PageSkeleton />;

  return (
    <>
      <Crumbs items={crumbs} />
      <TeamHero team={team}>
          <p className="eyebrow">Maç sonrası raporları</p>
          <h1 className="display" lang="en">
            {name}
          </h1>
          <div className="page-head__meta meta">
            <span className="num">{matches.data.length} maç</span>
            <span>Göstergeler takımın kendi sezon ortalamasına göre</span>
          </div>
      </TeamHero>
      <GuideBox screen="matches" teamId={teamId} />
      {matches.data.length === 0 ? (
        <EmptyState title="Raporlu maç yok">
          <p>Bu takım için maç sonrası raporu henüz üretilmedi.</p>
        </EmptyState>
      ) : (
        <ol className="panel match-list">
          {matches.data.map((m) => {
            const opponent = teams.data?.find((t) => t.team_id === m.opponent_id);
            const outcome = matchOutcome(m);
            return (
            <li key={m.match_id}>
              <Link className="match-list__row" to={matchHref(m.match_id, teamId)}>
                <span className="meta num match-list__date">{formatMatchDate(m.kickoff)}</span>
                <span className="match-list__opp">
                  {opponent && <TeamCrest team={opponent} size={28} decorative />}
                  <span className="match-list__opp-text">
                    <span className="meta">{m.home ? "İç saha" : "Deplasman"}</span>
                    <span lang="en">{m.opponent_name}</span>
                  </span>
                </span>
                <span className="num match-list__score">
                  {m.goals_for != null && m.goals_against != null ? `${m.goals_for}–${m.goals_against}` : "–"}
                  {outcome && (
                    <span className="outcome" data-outcome={outcome} title={OUTCOME_LABEL[outcome]}>
                      <span aria-hidden="true">{outcome}</span>
                      <span className="visually-hidden">{OUTCOME_LABEL[outcome]}</span>
                    </span>
                  )}
                </span>
                <span className="meta num match-list__flags">
                  {m.notable_count > 0 ? `${m.notable_count} dikkat çeken` : "—"}
                </span>
              </Link>
            </li>
            );
          })}
        </ol>
      )}
    </>
  );
}
