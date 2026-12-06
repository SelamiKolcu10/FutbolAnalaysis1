import type { PhaseGroup, RoleProfileOut } from "@nf/api-client";
import {
  formatMinutes,
  formatNumber,
  geometry,
  labelName,
  metricsFor,
  phaseLabel,
  positionLabel,
  teamRank,
  useMeta,
  usePlayerProfiles,
  useTeamProfiles,
  useTeams,
  type MetricDef,
} from "@nf/domain";
import { useId, useMemo } from "react";
import { Link, useParams, useSearchParams } from "react-router";
import { Crumbs } from "../components/Crumbs";
import { TeamHero } from "../components/TeamHero";
import { parsePhase, PhaseTabs } from "../components/PhaseTabs";
import { SimilarPanel } from "../components/SimilarPanel";
import { EmptyState, ErrorState, PageSkeleton } from "../components/States";
import { ZoneHeatmap } from "../components/ZoneHeatmap";
import { GuideBox } from "../components/GuideBox";
import { useDocumentTitle, useMediaQuery } from "../platform/hooks";
import { playerHref, teamsHref } from "../app/links";

export function PlayerPage() {
  const { playerId = "" } = useParams();
  const [params, setParams] = useSearchParams();
  const phase = parsePhase(params.get("faz"));
  const teamSelectId = useId();

  const meta = useMeta();
  const teams = useTeams();
  const player = usePlayerProfiles(playerId);
  const teamIds = useMemo(() => [...new Set((player.data ?? []).map((p) => p.team_id))], [player.data]);
  const teamId = teamIds.includes(params.get("takim") ?? "") ? params.get("takim")! : teamIds[0];
  const team = useTeamProfiles(teamId);
  const heroTeam = teams.data?.find((t) => t.team_id === teamId);
  const wide = useMediaQuery("(min-width: 768px)");

  const profile = player.data?.find((p) => p.team_id === teamId && p.phase_group === phase);
  const anyProfile = player.data?.[0];
  const teamName = (id: string | undefined) => teams.data?.find((t) => t.team_id === id)?.name ?? id ?? "";
  useDocumentTitle(anyProfile?.player_name);

  const set = (key: string, value: string) =>
    setParams(
      (prev) => {
        const next = new URLSearchParams(prev);
        next.set(key, value);
        return next;
      },
      { replace: true, preventScrollReset: true },
    );

  if (player.isError || meta.isError) {
    return (
      <>
        <Crumbs items={[{ label: "Takımlar", to: "/" }, { label: "Oyuncu" }]} />
        <ErrorState error={player.error ?? meta.error} onRetry={() => (player.isError ? player.refetch() : meta.refetch())} />
      </>
    );
  }
  if (!meta.data || !anyProfile || !teamId) return <PageSkeleton />;

  const g = geometry(meta.data);
  const name = anyProfile.player_name;

  return (
    <>
      <Crumbs
        items={[
          { label: "Takımlar", to: teamsHref(teams.data?.find((t) => t.team_id === teamId)?.competition_id) },
          { label: teamName(teamId), to: `/teams/${encodeURIComponent(teamId)}?faz=${phase}&oyuncu=${encodeURIComponent(playerId)}` },
          { label: name },
        ]}
      />
      <TeamHero team={heroTeam}
        aside={
          <>
            <PhaseTabs value={phase} onChange={(p) => set("faz", p)} controls="player-content" />
          </>
        }
      >
          <p className="eyebrow">
            {positionLabel(anyProfile.position)} · <span lang="en">{teamName(teamId)}</span>
          </p>
          <h1 className="display" lang="en">
            {name}
          </h1>
          <div className="page-head__meta meta">
            <span className="num">{formatMinutes(anyProfile.minutes)}</span>
            {teamIds.length > 1 && (
              <span>
                <label htmlFor={teamSelectId} className="visually-hidden">
                  Takım
                </label>
                <select
                  id={teamSelectId}
                  className="select"
                  value={teamId}
                  onChange={(e) => set("takim", e.target.value)}
                >
                  {teamIds.map((id) => (
                    <option key={id} value={id}>
                      {teamName(id)}
                    </option>
                  ))}
                </select>
              </span>
            )}
          </div>
      </TeamHero>
      <GuideBox screen="player" teamId={teamId} playerId={playerId} />

      {!profile ? (
        <EmptyState title={`${phaseLabel(phase)} fazında profil yok`}>
          <p>Bu oyuncunun seçili fazda yeterli aksiyonu yok. Başka bir faz seçin.</p>
        </EmptyState>
      ) : (
        <div id="player-content" role="tabpanel" aria-label={`${phaseLabel(phase)} fazı`}>
          <div className="split split--even">
            <section className="panel figure" aria-labelledby="zones-title">
              <div className="figure__head">
                <h2 className="section-title" id="zones-title">
                  Nerede oynuyor
                </h2>
                <span className="meta">Aksiyonların bölgelere dağılımı</span>
              </div>
              <ZoneHeatmap
                profile={profile}
                g={g}
                orientation={wide ? "horizontal" : "vertical"}
                label={`${name} ${phaseLabel(phase).toLocaleLowerCase("tr-TR")} fazı bölge payları`}
              />
            </section>
            <section className="panel" aria-labelledby="metrics-title">
              <div className="roster__head">
                <h2 className="section-title" id="metrics-title">
                  Takımdaki rolü
                </h2>
                <span className="meta">Takım arkadaşlarına göre</span>
              </div>
              <ul className="metrics">
                {metricsFor(phase).map((m) => (
                  <MetricRow key={m.key} def={m} profile={profile} team={team.data ?? []} phase={phase} />
                ))}
              </ul>
            </section>
          </div>

          <div className="links">
            <section aria-labelledby="links-title">
              <h2 className="section-title" id="links-title">
                En güçlü pas bağlantıları
              </h2>
              <PeopleList
                items={profile.top_links.map((l) => ({ ids: [l.player_id], value: `${Math.round(l.weight)} pas` }))}
                team={team.data ?? []}
                teamId={teamId}
                phase={phase}
                empty="Bu fazda belirgin pas bağlantısı yok."
              />
            </section>
            <section aria-labelledby="tri-title">
              <h2 className="section-title" id="tri-title">
                Pas üçgenleri
              </h2>
              <p className="meta">Değer: üçgen yoğunluğu (0–1)</p>
              <PeopleList
                items={profile.triangles.map((t) => ({ ids: [...t.players], value: formatNumber(t.intensity, 2) }))}
                team={team.data ?? []}
                teamId={teamId}
                phase={phase}
                empty="Bu fazda belirgin üçgen yok."
              />
            </section>
          </div>

          <SimilarPanel
            playerId={playerId}
            phase={phase}
            competitionId={teams.data?.find((t) => t.team_id === teamId)?.competition_id}
          />

          <p className="provenance">
            Rol profili algoritması {profile.algorithm_version} · veri sürümü {profile.data_version}
          </p>
        </div>
      )}
    </>
  );
}

function MetricRow({ def, profile, team, phase }: { def: MetricDef; profile: RoleProfileOut; team: RoleProfileOut[]; phase: PhaseGroup }) {
  const value = profile[def.key];
  const rank = teamRank(team, profile.player_id, phase, def.key);
  const lo = rank ? Math.min(...rank.values) : 0;
  const hi = rank ? Math.max(...rank.values) : 0;
  const pos = (v: number) => (hi > lo ? ((v - lo) / (hi - lo)) * 100 : 50);
  return (
    <li className="metric">
      <span className="metric__label">{def.label}</span>
      <span className="metric__value num">
        {formatNumber(value, def.digits)}
        {rank && <span className="metric__rank">{`takımda ${rank.rank}. / ${rank.of}`}</span>}
      </span>
      <span className="metric__help">{def.help}</span>
      {rank && (
        <span className="strip" aria-hidden="true">
          {rank.values.map((v, i) => (
            <span key={i} className="strip__tick" style={{ left: `${pos(v)}%` }} />
          ))}
          <span className="strip__me" style={{ left: `${pos(value)}%` }} />
        </span>
      )}
    </li>
  );
}

function PeopleList({
  items,
  team,
  teamId,
  phase,
  empty,
}: {
  items: { ids: string[]; value: string }[];
  team: RoleProfileOut[];
  teamId: string;
  phase: PhaseGroup;
  empty: string;
}) {
  const nameOf = (id: string) => {
    const p = team.find((q) => q.player_id === id);
    return p ? labelName(p) : id;
  };
  if (items.length === 0) return <p className="meta" style={{ marginTop: 8 }}>{empty}</p>;
  return (
    <ul className="link-list" style={{ marginTop: 8 }}>
      {items.map((it) => (
        <li key={it.ids.join("|")}>
          <span>
            {it.ids.map((id, i) => (
              <span key={id}>
                {i > 0 && " · "}
                <Link to={playerHref(id, teamId, phase)}>{nameOf(id)}</Link>
              </span>
            ))}
          </span>
          <span className="num">{it.value}</span>
        </li>
      ))}
    </ul>
  );
}
