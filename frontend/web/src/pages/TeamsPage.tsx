import type { TeamOut } from "@nf/api-client";
import { findLeague, leaguesOf, matchesQuery, useTeams, type League } from "@nf/domain";
import { ChevronRight, Search } from "lucide-react";
import { useId, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router";
import { LeagueTabs } from "../components/LeagueTabs";
import { TeamCrest } from "../components/TeamCrest";
import { EmptyState, ErrorState, Skeleton } from "../components/States";
import { teamHref } from "../app/links";
import { GuideBox } from "../components/GuideBox";
import { useDocumentTitle } from "../platform/hooks";

/** Sayfa üstü satır: seçili lig, tek lig ya da "N lig · sezon". */
function eyebrow(leagues: League[], selected: League | null): { text: string; english: boolean } {
  const one = selected ?? (leagues.length === 1 ? leagues[0] : undefined);
  if (one) return { text: `${one.name} · ${one.season}`, english: true };
  if (leagues.length === 0) return { text: "Lig", english: false };
  const seasons = [...new Set(leagues.map((l) => l.season))].join(", ");
  return { text: `${leagues.length} lig · ${seasons}`, english: false };
}

function TeamList({ teams }: { teams: TeamOut[] }) {
  return (
    <ul className="team-grid">
      {teams.map((t) => (
        <li key={t.team_id}>
          <Link className="team-row" to={teamHref(t.team_id)}>
            <TeamCrest team={t} size={32} decorative />
            <span className="team-row__name" lang="en">
              {t.name}
            </span>
            <span className="team-row__meta num">{t.players} oyuncu</span>
            <ChevronRight aria-hidden="true" />
          </Link>
        </li>
      ))}
    </ul>
  );
}

export function TeamsPage() {
  useDocumentTitle("Takımlar");
  const teams = useTeams();
  const [params, setParams] = useSearchParams();
  const [query, setQuery] = useState("");
  const inputId = useId();
  const listId = useId();

  const all = useMemo(() => teams.data ?? [], [teams.data]);
  const leagues = useMemo(() => leaguesOf(all), [all]);
  const selected = findLeague(leagues, params.get("lig"));
  const showTabs = leagues.length > 1;
  const scope = selected ? selected.teams : all;
  const matches = (t: TeamOut) => !query || matchesQuery(t.name, query);
  const shown = scope.filter(matches);
  // Tüm ligler görünümünde lig başlıklı gruplar; eşleşmesi kalmayan lig gizlenir.
  const groups =
    showTabs && !selected
      ? leagues.map((l) => ({ league: l, teams: l.teams.filter(matches) })).filter((g) => g.teams.length > 0)
      : null;
  const elsewhere = selected && shown.length === 0 && all.some(matches);

  const setLeague = (id: string | null) =>
    setParams(
      (prev) => {
        const next = new URLSearchParams(prev);
        if (id === null) next.delete("lig");
        else next.set("lig", id);
        return next;
      },
      { replace: true, preventScrollReset: true },
    );

  const head = eyebrow(leagues, selected);

  return (
    <>
      <div className="page-head">
        <div>
          <p className="eyebrow" lang={head.english ? "en" : undefined}>
            {head.text}
          </p>
          <h1 className="display">Takımlar</h1>
          <p className="meta" style={{ marginTop: 8, maxWidth: "60ch" }}>
            Bir takım seçin: pas ağını, oyuncuların ağdaki rolünü ve faza göre değişimini görün.
          </p>
        </div>
      </div>
      <GuideBox screen="teams" />

      {teams.isPending && (
        <div className="team-grid" aria-busy="true">
          <span className="visually-hidden" role="status">
            Takımlar yükleniyor…
          </span>
          {Array.from({ length: 8 }, (_, i) => (
            <div key={i} className="team-row">
              <Skeleton height={24} width={`${50 + ((i * 17) % 35)}%`} />
            </div>
          ))}
        </div>
      )}

      {teams.isError && <ErrorState error={teams.error} onRetry={() => teams.refetch()} />}

      {teams.isSuccess && all.length === 0 && (
        <EmptyState title="Henüz sonuç yayınlanmadı">
          <p>
            Bu kiracı için takım listesi yok. Profilleri üretmek için{" "}
            <code>uv run python -m nf_pipelines.build_profiles</code> çalıştırın.
          </p>
        </EmptyState>
      )}

      {teams.isSuccess && all.length > 0 && (
        <>
          <div className="toolbar">
            <div className="toolbar__group">
              {showTabs && (
                <LeagueTabs
                  leagues={leagues}
                  value={selected?.competition_id ?? null}
                  onChange={setLeague}
                  controls={listId}
                />
              )}
              <div className="field">
                <label htmlFor={inputId}>Takım ara</label>
                <div className="input">
                  <Search aria-hidden="true" />
                  <input
                    id={inputId}
                    type="search"
                    autoComplete="off"
                    placeholder="Örn. Liverpool"
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                  />
                </div>
              </div>
            </div>
            <p className="meta num" aria-live="polite">
              {shown.length} / {scope.length} takım
            </p>
          </div>

          <div id={listId} role={showTabs ? "tabpanel" : undefined} aria-label={showTabs ? "Takımlar" : undefined}>
            {shown.length === 0 ? (
              <EmptyState title="Eşleşen takım yok">
                <div style={{ display: "flex", flexWrap: "wrap", gap: 8, justifyContent: "center" }}>
                  {elsewhere && (
                    <button type="button" className="btn btn--primary" onClick={() => setLeague(null)}>
                      Tüm liglerde ara
                    </button>
                  )}
                  <button type="button" className="btn btn--secondary" onClick={() => setQuery("")}>
                    Aramayı temizle
                  </button>
                </div>
              </EmptyState>
            ) : groups ? (
              groups.map(({ league, teams: members }) => (
                <section
                  key={league.competition_id}
                  className="league-group"
                  aria-labelledby={`${listId}-${league.competition_id}`}
                >
                  <div className="league-group__head">
                    <h2 className="section-title" id={`${listId}-${league.competition_id}`}>
                      {league.label}
                    </h2>
                    <p className="meta">
                      <span lang="en">{league.name}</span> · <span className="num">{members.length} takım</span>
                    </p>
                  </div>
                  <TeamList teams={members} />
                </section>
              ))
            ) : (
              <TeamList teams={shown} />
            )}
          </div>
        </>
      )}
    </>
  );
}
