import { ApiError, type PlayerImpactOut, type RoleProfileOut } from "@nf/api-client";
import {
  buildNetwork,
  changeDomain,
  defaultImpactMetric,
  formatChange,
  formatMinutes,
  formatNumber,
  geometry,
  impactMetric,
  impactMetrics,
  impactViewParam,
  impactViewPhase,
  isImpactMetric,
  labelName,
  observedSummary,
  parseImpactView,
  positionLabel,
  rankImpacts,
  splitEdges,
  useMeta,
  useTeamImpact,
  useTeamProfiles,
  useTeams,
  type ImpactMetricDef,
  type ImpactMetricKey,
} from "@nf/domain";
import { ArrowRight, ArrowUp, IdCard } from "lucide-react";
import { useId, useMemo } from "react";
import { Link, useParams, useSearchParams } from "react-router";
import { ChangeBar } from "../components/ChangeBar";
import { Crumbs } from "../components/Crumbs";
import { TeamHero } from "../components/TeamHero";
import { ImpactViewTabs } from "../components/ImpactViewTabs";
import { PassNetworkChart } from "../components/PassNetworkChart";
import { ReplacementPanel } from "../components/ReplacementPanel";
import { EmptyState, ErrorState, PageSkeleton } from "../components/States";
import { GuideBox } from "../components/GuideBox";
import { useDocumentTitle, useMediaQuery } from "../platform/hooks";
import { playerHref, teamHref, teamsHref } from "../app/links";

// Pas ağı, rol profilleri ve yedek paneli hücum fazındadır; savunma görünümü (pres zinciri, Faz 6g)
// yalnız etki değerlerini değiştirir, figür oyuncunun konum bağlamı olarak kalır.
const PHASE = "in_possession" as const;
const STARTERS = 11;

export function ScenarioPage() {
  const { teamId = "" } = useParams();
  const [params, setParams] = useSearchParams();
  const view = parseImpactView(params.get("faz"));
  const defence = view === "defence";
  const metricParam = params.get("metrik");
  const selectId = useId();
  const contentId = useId();

  const meta = useMeta();
  const teams = useTeams();
  const profiles = useTeamProfiles(teamId);
  const impact = useTeamImpact(teamId, impactViewPhase(view));
  const metrics = useMemo(() => (impact.data ? impactMetrics(impact.data) : []), [impact.data]);
  const metric: ImpactMetricKey =
    isImpactMetric(metricParam) && metrics.some((m) => m.key === metricParam)
      ? metricParam
      : defaultImpactMetric(impact.data?.network);
  const team = teams.data?.find((t) => t.team_id === teamId);
  const name = team?.name ?? teamId;
  useDocumentTitle(team ? `${team.name} · Giderse ne olur?` : undefined);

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

  const ranked = useMemo(() => (impact.data ? rankImpacts(impact.data, metric) : []), [impact.data, metric]);
  const requested = params.get("oyuncu");
  // Seçim yoksa ölçütte en büyük yapısal düşüş: ekran ilk açılışta hikâyesini anlatsın.
  const selected = ranked.find((r) => r.player.player_id === requested)?.player ?? ranked[0]?.player;
  const network = useMemo(
    () =>
      g && profiles.data
        ? buildNetwork(profiles.data, g, PHASE, { limit: STARTERS, include: selected?.player_id })
        : null,
    [g, profiles.data, selected?.player_id],
  );
  const profileOf = useMemo(() => {
    const m = new Map<string, RoleProfileOut>();
    for (const p of profiles.data ?? []) if (p.phase_group === PHASE) m.set(p.player_id, p);
    return m;
  }, [profiles.data]);

  const crumbs = [
    { label: "Takımlar", to: teamsHref(team?.competition_id) },
    { label: name, to: teamHref(teamId) },
    { label: "Giderse ne olur?" },
  ];

  const notFound = impact.error instanceof ApiError && impact.error.status === 404;
  if (notFound) {
    return (
      <>
        <Crumbs items={crumbs} />
        <EmptyState title="Bu takım için senaryo yok">
          <p>Bu takımın düzenli oyuncuları için henüz etki hesaplanmadı.</p>
          <Link className="btn btn--secondary" to={teamHref(teamId)}>
            Pas ağına dön
          </Link>
        </EmptyState>
      </>
    );
  }
  if (meta.isError || profiles.isError || impact.isError) {
    const error = meta.error ?? profiles.error ?? impact.error;
    const retry = () => {
      if (meta.isError) void meta.refetch();
      if (profiles.isError) void profiles.refetch();
      if (impact.isError) void impact.refetch();
    };
    return (
      <>
        <Crumbs items={crumbs} />
        <ErrorState error={error} onRetry={retry} />
      </>
    );
  }
  if (!g || !network || !impact.data) return <PageSkeleton />;

  const def = impactMetric(metric, impact.data.network);
  const domain = changeDomain(ranked.map((r) => r.value));
  const cut = selected ? splitEdges(network, selected.player_id).cut : [];
  const selectedLabel = selected ? labelName(selected) : "";

  return (
    <>
      <Crumbs items={crumbs} />
      <TeamHero team={team}
        aside={
          <>
            <div className="metric-pick">
          <label htmlFor={selectId}>Ölçüt</label>
          <select id={selectId} className="select" value={metric} onChange={(e) => update({ metrik: e.target.value })}>
            {metrics.map((m) => (
              <option key={m.key} value={m.key}>
                {m.label}
              </option>
            ))}
          </select>
          <p className="metric-pick__help">{def.help}</p>
        </div>
          </>
        }
      >
          <p className="eyebrow">
            <span lang="en">{name}</span> · {defence ? "Savunma" : "Hücum"} fazı
          </p>
          <h1 className="display">Giderse ne olur?</h1>
          <div className="page-head__meta meta">
            <span className="num">{ranked.length} düzenli oyuncu</span>
            {defence && impact.data.baseline.pass_volume !== undefined ? (
              <span className="num">Sezonda {formatNumber(impact.data.baseline.pass_volume, 0)} pres zinciri</span>
            ) : (
              <span>Yapısal ve gerçekleşen etki</span>
            )}
          </div>
      </TeamHero>
      <GuideBox screen="scenario" teamId={teamId} />
      <ImpactViewTabs
        value={view}
        onChange={(v) => update({ faz: impactViewParam(v), metrik: null })}
        controls={contentId}
      />

      {ranked.length === 0 ? (
        <EmptyState title="Düzenli oyuncu yok">
          <p>Sezonun en az yarısında oynayıp 900 dakikayı geçen oyuncu bulunamadı.</p>
        </EmptyState>
      ) : (
        <div className="split" id={contentId}>
          <section className="panel figure" aria-labelledby="scenario-net-title">
            <div className="figure__head">
              <h2 className="section-title" id="scenario-net-title">
                {defence ? "Pas ağındaki yeri · " : "Pas ağı · "}
                <span lang="en">{selectedLabel}</span>
                {defence ? "" : " olmadan"}
              </h2>
              <span className="meta num">
                {defence ? "Pres zinciri ağı çizilmez" : `${cut.length} bağlantı kopar`}
              </span>
            </div>
            <PassNetworkChart
              network={network}
              g={g}
              orientation={wide ? "horizontal" : "vertical"}
              label={
                defence
                  ? `${name} hücum pas ağı, ${selected?.player_name ?? ""} vurgulu (konum bağlamı)`
                  : `${name} hücum pas ağı, ${selected?.player_name ?? ""} çıkarılmış; ${cut.length} bağlantı kopuyor`
              }
              removedId={defence ? undefined : selected?.player_id}
              onSelect={(id) => {
                if (ranked.some((r) => r.player.player_id === id)) update({ oyuncu: id });
              }}
            />
            <div className="legend">
              <span className="legend__item">
                {wide ? <ArrowRight size={14} aria-hidden="true" /> : <ArrowUp size={14} aria-hidden="true" />}
                Hücum yönü
              </span>
              {!defence && (
                <span className="legend__item">
                  <svg className="legend__swatch" width="28" height="14" aria-hidden="true">
                    <line x1="2" y1="7" x2="26" y2="7" strokeDasharray="2 6" strokeLinecap="round" style={{ stroke: "var(--color-highlight)", strokeWidth: 3 }} />
                  </svg>
                  Kopan bağlantı
                </span>
              )}
              <span className="legend__item">Konum: ortalama temas konumu</span>
              <span className="legend__item">Yalnızca düzenli oyuncular seçilebilir</span>
            </div>
          </section>

          <aside className="panel" aria-label="Senaryo">
            {selected && (
              <ImpactCard
                player={selected}
                profile={profileOf.get(selected.player_id)}
                metrics={metrics}
                active={metric}
                teamId={teamId}
              />
            )}
            <div className="roster__head">
              <h2 className="section-title">Düzenli oyuncular</h2>
              <span className="meta">{def.label}</span>
            </div>
            <div className="roster__cols" aria-hidden="true">
              <span>#</span>
              <span>Oyuncu</span>
              <span>Yapısal</span>
            </div>
            <ol className="roster">
              {ranked.map((r) => {
                const p = profileOf.get(r.player.player_id);
                const isSelected = r.player.player_id === selected?.player_id;
                return (
                  <li key={r.player.player_id} data-selected={isSelected}>
                    <button
                      type="button"
                      className="roster__pick"
                      aria-pressed={isSelected}
                      onClick={() => update({ oyuncu: r.player.player_id })}
                    >
                      <span className="roster__rank num">{r.rank}</span>
                      <span>
                        <span className="roster__name" title={r.player.player_name} lang="en">
                          {r.player.player_name}
                        </span>
                        <span className="roster__pos">
                          {positionLabel(p?.position)}
                          {p ? ` · ${formatMinutes(p.minutes)}` : ""}
                        </span>
                      </span>
                      <span className="bar">
                        <span className="num">{formatChange(r.value)}</span>
                        <ChangeBar value={r.value} domain={domain} />
                      </span>
                    </button>
                    <Link
                      className="roster__open"
                      to={playerHref(r.player.player_id, teamId, PHASE)}
                      aria-label={`${r.player.player_name} rol kartı`}
                    >
                      <IdCard aria-hidden="true" />
                    </Link>
                  </li>
                );
              })}
            </ol>
          </aside>
        </div>
      )}

      <p className="provenance">
        Yapısal: oyuncu sezonun {defence ? "pres zinciri ağından" : "hücum pas ağından"} çıkarılır, yerine
        kimse konmaz; metriğin göreli değişimi. Gerçekte: oyuncunun oynamadığı maçlarda takımın aynı
        metriği (iç saha ve rakip gücü dengelenmiş). İkisi sık ayrışır: doğrulamada uyum zayıftı
        (Spearman ≈ {defence ? "0,15; pres zinciri, üç lig" : "0,16; pas ağı"}).
        Yapısal değer bir bağımlılık göstergesidir, kesin tahmin değildir.
        <br />
        Vazgeçilmezlik algoritması {impact.data.algorithm_version} · veri sürümü {impact.data.data_version}
      </p>
    </>
  );
}

function ImpactCard({
  player,
  profile,
  metrics,
  active,
  teamId,
}: {
  player: PlayerImpactOut;
  profile: RoleProfileOut | undefined;
  metrics: ImpactMetricDef[];
  active: ImpactMetricKey;
  teamId: string;
}) {
  const titleId = useId();
  // Tek eksen: kartın tüm çubukları aynı ölçekte (hepsi göreli değişim, %).
  const domain = changeDomain(
    metrics.flatMap((m) => [player.simulated[m.key] ?? 0, player.observed?.effect[m.key] ?? 0]),
  );
  return (
    <section className="spotlight" aria-labelledby={titleId} aria-live="polite">
      <div>
        <p className="eyebrow">Giderse</p>
        <h2 className="spotlight__name" id={titleId} lang="en">
          {player.player_name}
          <span className="visually-hidden"> giderse</span>
        </h2>
        <p className="meta">
          {positionLabel(profile?.position)}
          {profile ? ` · ${formatMinutes(profile.minutes)}` : ""}
        </p>
      </div>
      <div className="impact-legend meta" aria-hidden="true">
        <span>
          <i data-tone="accent" /> Yapısal
        </span>
        <span>
          <i data-tone="neutral" /> Gerçekte (yokken)
        </span>
      </div>
      <p className="impact__basis">Gerçekte: {observedSummary(player.observed, active).basis}</p>
      <dl className="impacts">
        {metrics.map((m) => {
          const sim = player.simulated[m.key] ?? 0;
          const obs = observedSummary(player.observed, m.key);
          const obsValue = player.observed?.effect[m.key];
          return (
            <div className="impact" key={m.key} data-active={m.key === active}>
              <dt className="impact__label" title={m.help}>
                {m.label}
              </dt>
              <dd className="impact__row">
                <span className="impact__kind">Yapısal</span>
                <ChangeBar value={sim} domain={domain} />
                <span className="impact__value num">{formatChange(sim)}</span>
              </dd>
              <dd className="impact__row">
                <span className="impact__kind">Gerçekte</span>
                {obs.available && obsValue !== undefined ? (
                  <ChangeBar value={obsValue} domain={domain} tone="neutral" />
                ) : (
                  <span className="change-bar change-bar--empty" aria-hidden="true" />
                )}
                <span className="impact__value num">{obs.change ?? "—"}</span>
              </dd>
            </div>
          );
        })}
      </dl>
      <ReplacementPanel player={player} position={profile?.position} teamId={teamId} phase={PHASE} />
      <Link className="btn btn--secondary" to={playerHref(player.player_id, teamId, PHASE)}>
        Rol kartını aç <ArrowRight aria-hidden="true" />
      </Link>
    </section>
  );
}
