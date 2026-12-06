import type { PhaseGroup, RoleProfileOut } from "@nf/api-client";
import {
  buildNetwork,
  formatMinutes,
  formatNumber,
  labelName,
  geometry,
  phaseLabel,
  positionLabel,
  teamRank,
  useMeta,
  useTeamProfiles,
  useTeams,
} from "@nf/domain";
import { ArrowRight, ArrowUp, CalendarDays, FileText, IdCard, Unlink } from "lucide-react";
import { useMemo } from "react";
import { Link, useParams, useSearchParams } from "react-router";
import { playerHref, reportHref, scenarioHref, teamMatchesHref, teamsHref } from "../app/links";
import { Crumbs } from "../components/Crumbs";
import { TeamHero } from "../components/TeamHero";
import { PassNetworkChart } from "../components/PassNetworkChart";
import { parsePhase, PhaseTabs } from "../components/PhaseTabs";
import { EmptyState, ErrorState, PageSkeleton } from "../components/States";
import { GuideBox } from "../components/GuideBox";
import { StatTile, StatTiles } from "../components/StatTile";
import { Term } from "../components/Term";
import { useDocumentTitle, useMediaQuery } from "../platform/hooks";

const STARTERS = 11;

export function TeamPage() {
  const { teamId = "" } = useParams();
  const [params, setParams] = useSearchParams();
  const phase = parsePhase(params.get("faz"));
  const selectedId = params.get("oyuncu") ?? undefined;
  const fullSquad = params.get("kadro") === "tum";

  const meta = useMeta();
  const teams = useTeams();
  const profiles = useTeamProfiles(teamId);
  const team = teams.data?.find((t) => t.team_id === teamId);
  useDocumentTitle(team?.name);

  const wide = useMediaQuery("(min-width: 768px)");
  const g = meta.data ? geometry(meta.data) : null;

  const update = (patch: Record<string, string | null>) =>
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

  const rows = useMemo(
    () => (profiles.data ?? []).filter((p) => p.phase_group === phase).sort((a, b) => b.pagerank - a.pagerank),
    [profiles.data, phase],
  );
  const network = useMemo(
    () =>
      g && profiles.data
        ? buildNetwork(profiles.data, g, phase, { limit: fullSquad ? undefined : STARTERS, include: selectedId })
        : null,
    [g, profiles.data, phase, fullSquad, selectedId],
  );

  if (meta.isError || profiles.isError) {
    const error = meta.error ?? profiles.error;
    return (
      <>
        <Crumbs items={[{ label: "Takımlar", to: teamsHref(team?.competition_id) }, { label: team?.name ?? teamId }]} />
        <ErrorState error={error} onRetry={() => (meta.isError ? meta.refetch() : profiles.refetch())} />
      </>
    );
  }
  if (!g || !network || profiles.isPending) return <PageSkeleton />;

  const name = team?.name ?? teamId;
  const selected = rows.find((p) => p.player_id === selectedId);
  const maxPr = rows[0]?.pagerank ?? 1;

  return (
    <>
      <Crumbs items={[{ label: "Takımlar", to: teamsHref(team?.competition_id) }, { label: name }]} />
      <TeamHero team={team}
        aside={
          <>
            <PhaseTabs value={phase} onChange={(p) => update({ faz: p })} controls="team-content" />
          </>
        }
      >
          <p className="eyebrow" lang={team ? "en" : undefined}>
            {team ? `${team.competition_name} · ${team.season}` : "Takım"}
          </p>
          <h1 className="display" lang="en">
            {name}
          </h1>
          <div className="page-head__meta meta">
            <span className="num">{team?.players ?? rows.length} oyuncu</span>
            <span>Pas ağı ve rol profilleri</span>
            <Link className="inline-link" to={scenarioHref(teamId)}>
              <Unlink aria-hidden="true" /> Senaryo
            </Link>
            <Link className="inline-link" to={reportHref(teamId)}>
              <FileText aria-hidden="true" /> Rakip raporu
            </Link>
            <Link className="inline-link" to={teamMatchesHref(teamId)}>
              <CalendarDays aria-hidden="true" /> Maçlar
            </Link>
          </div>
      </TeamHero>
      <GuideBox screen="team" teamId={teamId} />
      {rows.length > 0 && <TeamTiles rows={rows} />}

      {rows.length === 0 ? (
        <EmptyState title={`${phaseLabel(phase)} fazında profil yok`}>
          <p>Bu takım için seçili fazda yeterli aksiyon bulunamadı. Başka bir faz seçin.</p>
        </EmptyState>
      ) : (
        <div className="split" id="team-content" role="tabpanel" aria-label={`${phaseLabel(phase)} fazı`}>
          <section className="panel figure" aria-labelledby="net-title">
            <div className="figure__head">
              <h2 className="section-title" id="net-title">
                Pas ağı · {phaseLabel(phase)}
              </h2>
              <button
                type="button"
                className="btn btn--secondary"
                onClick={() => update({ kadro: fullSquad ? null : "tum" })}
                aria-pressed={fullSquad}
              >
                {fullSquad ? `En çok süre alan ${STARTERS}` : `Tüm kadro (${network.total})`}
              </button>
            </div>
            <PassNetworkChart
              network={network}
              g={g}
              orientation={wide ? "horizontal" : "vertical"}
              label={`${name} ${phaseLabel(phase).toLocaleLowerCase("tr-TR")} pas ağı, ${network.nodes.length} oyuncu`}
              selectedId={selectedId}
              onSelect={(id) => update({ oyuncu: id === selectedId ? null : id })}
            />
            <div className="legend">
              <span className="legend__item">
                {wide ? <ArrowRight size={14} aria-hidden="true" /> : <ArrowUp size={14} aria-hidden="true" />}
                Hücum yönü
              </span>
              <span className="legend__item">
                <svg className="legend__swatch" width="28" height="14" aria-hidden="true">
                  <circle cx="5" cy="7" r="3" style={{ fill: "var(--color-accent)" }} />
                  <circle cx="19" cy="7" r="6" style={{ fill: "var(--color-accent)" }} />
                </svg>
                Boyut: pas ağı merkeziyeti
              </span>
              <span className="legend__item">
                <svg className="legend__swatch" width="28" height="14" aria-hidden="true">
                  <line x1="2" y1="4" x2="26" y2="4" style={{ stroke: "var(--seq-4)", strokeWidth: 1.5 }} />
                  <line x1="2" y1="11" x2="26" y2="11" style={{ stroke: "var(--seq-11)", strokeWidth: 4 }} />
                </svg>
                Çizgi: iki oyuncu arası pas sayısı
              </span>
              <span className="legend__item">Konum: ortalama temas konumu</span>
            </div>
          </section>

          <aside className="panel" aria-label="Oyuncular">
            {selected ? (
              <Spotlight profile={selected} team={profiles.data ?? []} teamId={teamId} phase={phase} />
            ) : (
              <p className="meta" style={{ padding: "16px 16px 0" }}>
                Sahada ya da listede bir oyuncu seçin; bağlantıları vurgulanır.
              </p>
            )}
            <div className="roster__head">
              <h2 className="section-title">Oyuncular</h2>
              <span className="meta">PageRank sırası</span>
            </div>
            <div className="roster__cols" aria-hidden="true">
              <span>#</span>
              <span>Oyuncu</span>
              <span>PageRank</span>
            </div>
            <ol className="roster">
              {rows.map((p, i) => (
                <li key={p.player_id} data-selected={p.player_id === selectedId}>
                  <button
                    type="button"
                    className="roster__pick"
                    aria-pressed={p.player_id === selectedId}
                    onClick={() => update({ oyuncu: p.player_id === selectedId ? null : p.player_id })}
                  >
                    <span className="roster__rank num">{i + 1}</span>
                    <span>
                      <span className="roster__name" title={p.player_name}>
                        {p.player_name}
                      </span>
                      <span className="roster__pos">
                        {positionLabel(p.position)} · {formatMinutes(p.minutes)}
                      </span>
                    </span>
                    <span className="bar">
                      <span className="num">{formatNumber(p.pagerank, 3)}</span>
                      <span className="bar__track" aria-hidden="true">
                        <span className="bar__fill" style={{ display: "block", width: `${(p.pagerank / maxPr) * 100}%` }} />
                      </span>
                    </span>
                  </button>
                  <Link
                    className="roster__open"
                    to={playerHref(p.player_id, teamId, phase)}
                    aria-label={`${p.player_name} rol kartı`}
                  >
                    <IdCard aria-hidden="true" />
                  </Link>
                </li>
              ))}
            </ol>
          </aside>
        </div>
      )}
    </>
  );
}

function Spotlight({
  profile,
  team,
  teamId,
  phase,
}: {
  profile: RoleProfileOut;
  team: RoleProfileOut[];
  teamId: string;
  phase: PhaseGroup;
}) {
  const rank = (key: "pagerank" | "xt_per90" | "betweenness") => teamRank(team, profile.player_id, phase, key);
  const stats = [
    { label: "PageRank", value: formatNumber(profile.pagerank, 3), r: rank("pagerank") },
    { label: "xT / 90", value: formatNumber(profile.xt_per90, 3), r: rank("xt_per90") },
    { label: "Köprü", value: formatNumber(profile.betweenness, 3), r: rank("betweenness") },
  ];
  return (
    <div className="spotlight" aria-live="polite">
      <div>
        <p className="eyebrow">Seçili oyuncu</p>
        <p className="spotlight__name" lang="en">{profile.player_name}</p>
        <p className="meta">
          {positionLabel(profile.position)} · {formatMinutes(profile.minutes)}
        </p>
      </div>
      <dl className="stats">
        {stats.map((s) => (
          <div className="stat" key={s.label}>
            <dt>{s.label}</dt>
            <dd className="num">{s.value}</dd>
            {s.r && <dd className="stat__rank num">{`takımda ${s.r.rank}. / ${s.r.of}`}</dd>}
          </div>
        ))}
      </dl>
      <div className="actions">
        <Link className="btn btn--primary" to={playerHref(profile.player_id, teamId, phase)}>
          Rol kartını aç <ArrowRight aria-hidden="true" />
        </Link>
        <Link className="btn btn--secondary" to={scenarioHref(teamId, profile.player_id)}>
          <Unlink aria-hidden="true" /> Giderse ne olur?
        </Link>
      </div>
    </div>
  );
}

/** Fazın özeti: oyun kurucu, köprü, tehlike üreten (aynı profillerden; yeni hesap yok). */
function TeamTiles({ rows }: { rows: RoleProfileOut[] }) {
  const top = (key: "pagerank" | "betweenness" | "xt_per90") =>
    rows.reduce((a, b) => ((b[key] ?? 0) > (a[key] ?? 0) ? b : a));
  const playmaker = top("pagerank");
  const bridge = top("betweenness");
  const threat = top("xt_per90");
  return (
    <StatTiles label="Faz özeti">
      <StatTile
        label={<Term id="pagerank">Oyun kurucu</Term>}
        value={labelName(playmaker)}
        lang="en"
        tone="team"
        hint={`Ağdaki pay %${Math.round(playmaker.pagerank * 100)}`}
      />
      <StatTile
        label={<Term id="betweenness">Köprü oyuncu</Term>}
        value={labelName(bridge)}
        lang="en"
        tone="team"
        hint="Hatları birbirine en çok bağlayan"
      />
      <StatTile
        label={<Term id="xt">Tehlike üreten</Term>}
        value={labelName(threat)}
        lang="en"
        tone="accent"
        hint={`${formatNumber(threat.xt_per90 ?? 0, 2)} xT / 90 dk`}
      />
      <StatTile label="Profilli oyuncu" value={rows.length} hint="Bu fazda yeterli süre alan" />
    </StatTiles>
  );
}
