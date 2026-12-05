import { matchesQuery, useTeams } from "@nf/domain";
import { ChevronRight, Search } from "lucide-react";
import { useId, useState } from "react";
import { Link } from "react-router";
import { EmptyState, ErrorState, Skeleton } from "../components/States";
import { useDocumentTitle } from "../platform/hooks";

export function TeamsPage() {
  useDocumentTitle("Takımlar");
  const teams = useTeams();
  const [query, setQuery] = useState("");
  const inputId = useId();

  const all = teams.data ?? [];
  const shown = query ? all.filter((t) => matchesQuery(t.name, query)) : all;
  const league = all[0];

  return (
    <>
      <div className="page-head">
        <div>
          <p className="eyebrow" lang="en">{league ? `${league.competition_name} · ${league.season}` : "Lig"}</p>
          <h1 className="display">Takımlar</h1>
          <p className="meta" style={{ marginTop: 8, maxWidth: "60ch" }}>
            Bir takım seçin: pas ağını, oyuncuların ağdaki rolünü ve faza göre değişimini görün.
          </p>
        </div>
      </div>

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
            <p className="meta num" aria-live="polite">
              {shown.length} / {all.length} takım
            </p>
          </div>

          {shown.length === 0 ? (
            <EmptyState title="Eşleşen takım yok">
              <button type="button" className="btn btn--secondary" onClick={() => setQuery("")}>
                Aramayı temizle
              </button>
            </EmptyState>
          ) : (
            <ul className="team-grid">
              {shown.map((t) => (
                <li key={t.team_id}>
                  <Link className="team-row" to={`/teams/${encodeURIComponent(t.team_id)}`}>
                    <span className="team-row__name" lang="en">{t.name}</span>
                    <span className="team-row__meta num">{t.players} oyuncu</span>
                    <ChevronRight aria-hidden="true" />
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </>
      )}
    </>
  );
}
