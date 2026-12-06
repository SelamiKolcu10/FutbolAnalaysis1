import type { TeamOut } from "@nf/api-client";
import { analysisPaths, findLeague, findPath, leaguesOf, useTeams, type PathId } from "@nf/domain";
import { ArrowRight, CalendarDays, Crosshair, UserX, Users, type LucideIcon } from "lucide-react";
import { useEffect, useId, useMemo, useRef } from "react";
import { Link, useSearchParams } from "react-router";
import { screenHref, teamHref, teamsHref } from "../app/links";
import { LeagueTabs } from "../components/LeagueTabs";
import { ErrorState, Skeleton } from "../components/States";
import { TeamCrest } from "../components/TeamCrest";
import { useDocumentTitle } from "../platform/hooks";

const ICONS: Record<PathId, LucideIcon> = { rakip: Crosshair, senaryo: UserX, mac: CalendarDays, benzer: Users };

function CrestGrid({ teams, href }: { teams: TeamOut[]; href: (t: TeamOut) => string }) {
  return (
    <ul className="crest-grid">
      {teams.map((t) => (
        <li key={t.team_id}>
          <Link className="crest-tile" to={href(t)}>
            <TeamCrest team={t} size={40} decorative />
            <span className="crest-tile__name" lang="en">
              {t.name}
            </span>
          </Link>
        </li>
      ))}
    </ul>
  );
}

/**
 * Ana sayfa "önce soru": analist ne yapmak istediğini seçer (`?yol=`), sonra takımı. Yol seçilmeden
 * de altta lig lig rozet ızgarasından doğrudan takıma gidilebilir.
 */
export function HomePage() {
  useDocumentTitle(undefined);
  const teams = useTeams();
  const [params, setParams] = useSearchParams();
  const path = findPath(params.get("yol"));
  const all = useMemo(() => teams.data ?? [], [teams.data]);
  const leagues = useMemo(() => leaguesOf(all), [all]);
  const league = findLeague(leagues, params.get("lig"));
  const pickerRef = useRef<HTMLElement>(null);
  const listId = useId();

  const set = (patch: Record<string, string | null>) =>
    setParams(
      (prev) => {
        const next = new URLSearchParams(prev);
        for (const [k, v] of Object.entries(patch)) {
          if (v === null) next.delete(k);
          else next.set(k, v);
        }
        return next;
      },
      { replace: true, preventScrollReset: true },
    );

  // Yol seçilince takım seçimi görünür olsun (telefonda kartların altında kalır).
  useEffect(() => {
    if (path) pickerRef.current?.scrollIntoView?.({ behavior: "smooth", block: "start" });
  }, [path]);

  const scope = league ? league.teams : all;

  return (
    <>
      <div className="home-hero">
        <p className="eyebrow">Analiz paneli · {leagues.length > 0 ? `${leagues.length} lig, ${all.length} takım` : "yükleniyor"}</p>
        <h1 className="display">Bugün neyi analiz ediyorsun?</h1>
        <p className="home-hero__lead">
          Bir soru seçin, ardından takımı. Her ekranın başında ne gösterdiği ve nasıl okunacağı yazar; altı kesikli
          çizili terimlere dokunarak tanımını görebilirsiniz.
        </p>
      </div>

      <ul className="paths" aria-label="Analiz yolları">
        {analysisPaths.map((p) => {
          const Icon = ICONS[p.id];
          const active = path?.id === p.id;
          return (
            <li key={p.id}>
              <button
                type="button"
                className="path-card"
                aria-pressed={active}
                onClick={() => set({ yol: active ? null : p.id })}
              >
                <span className="path-card__icon" aria-hidden="true">
                  <Icon />
                </span>
                <span className="path-card__title">{p.title}</span>
                <span className="path-card__question">{p.question}</span>
                <ol className="path-card__steps" aria-label="Adımlar">
                  {p.steps.map((s) => (
                    <li key={s}>{s}</li>
                  ))}
                </ol>
              </button>
            </li>
          );
        })}
      </ul>

      {teams.isError && <ErrorState error={teams.error} onRetry={() => teams.refetch()} />}
      {teams.isPending && (
        <div className="crest-grid" aria-busy="true">
          <span className="visually-hidden" role="status">
            Takımlar yükleniyor…
          </span>
          {Array.from({ length: 12 }, (_, i) => (
            <Skeleton key={i} height={88} />
          ))}
        </div>
      )}

      {teams.isSuccess && path && (
        <section className="picker" ref={pickerRef} aria-labelledby="picker-title" style={{ scrollMarginTop: 72 }}>
          <div className="picker__head">
            <h2 className="section-title" id="picker-title">
              <span className="step-badge" aria-hidden="true">
                2
              </span>
              {path.title}: hangi takım?
            </h2>
            {leagues.length > 1 && (
              <LeagueTabs
                leagues={leagues}
                value={league?.competition_id ?? null}
                onChange={(id) => set({ lig: id })}
                controls={listId}
              />
            )}
          </div>
          <div id={listId}>
            <CrestGrid teams={scope} href={(t) => screenHref(path.screen, { teamId: t.team_id }) ?? teamHref(t.team_id)} />
          </div>
        </section>
      )}

      {teams.isSuccess && !path && (
        <section aria-labelledby="direct-title">
          <div className="home-section-title">
            <h2 className="section-title" id="direct-title">
              Ya da doğrudan takıma git
            </h2>
            <Link className="chip-link" to={teamsHref()}>
              Liste görünümü <ArrowRight aria-hidden="true" />
            </Link>
          </div>
          {leagues.map((l) => (
            <div key={l.competition_id} className="league-group">
              <div className="league-group__head">
                <h3 className="eyebrow">{l.label}</h3>
                <p className="meta">
                  <span lang="en">{l.name}</span> · {l.season}
                </p>
              </div>
              <CrestGrid teams={l.teams} href={(t) => teamHref(t.team_id)} />
            </div>
          ))}
        </section>
      )}
    </>
  );
}
