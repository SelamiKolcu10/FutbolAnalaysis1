import { ApiError, type PhaseGroup, type ReportSection } from "@nf/api-client";
import {
  dependencyNote,
  formatMinutes,
  labelName,
  positionLabel,
  reportSection,
  useTeamReport,
  useTeams,
} from "@nf/domain";
import { Link, useParams } from "react-router";
import { Crumbs } from "../components/Crumbs";
import { StatTile, StatTiles } from "../components/StatTile";
import { TeamHero } from "../components/TeamHero";
import { EmptyState, ErrorState, PageSkeleton } from "../components/States";
import { GuideBox } from "../components/GuideBox";
import { useDocumentTitle } from "../platform/hooks";
import { playerHref, teamHref, teamsHref } from "../app/links";

// Bölümün oyuncu bağlantısı hangi fazın rol kartına gider
const PHASE_OF: Record<string, PhaseGroup> = {
  press: "out_of_possession",
  dependency_defence: "out_of_possession",
};

/** Rakip raporu: mevcut, doğrulanmış sonuçlardan tek sayfalık takım özeti (yeni model değil). */
export function ReportPage() {
  const { teamId = "" } = useParams();
  const teams = useTeams();
  const report = useTeamReport(teamId);
  const team = teams.data?.find((t) => t.team_id === teamId);
  const name = team?.name ?? teamId;
  useDocumentTitle(team ? `${team.name} · Rakip raporu` : undefined);

  const crumbs = [
    { label: "Takımlar", to: teamsHref(team?.competition_id) },
    { label: name, to: teamHref(teamId) },
    { label: "Rakip raporu" },
  ];

  if (report.error instanceof ApiError && report.error.status === 404) {
    return (
      <>
        <Crumbs items={crumbs} />
        <EmptyState title="Bu takım için rapor yok">
          <p>Bu takımın rol profilleri henüz hesaplanmadı.</p>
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
  if (!report.data) return <PageSkeleton />;
  const { sections, key_link: link, min_minutes: minMinutes, data_version: version } = report.data;

  return (
    <>
      <Crumbs items={crumbs} />
      <TeamHero team={team}>
          <p className="eyebrow">
            {team ? (
              <>
                <span lang="en">{team.competition_name}</span> · {team.season}
              </>
            ) : (
              "Takım"
            )}{" "}
            · Rakip raporu
          </p>
          <h1 className="display" lang="en">
            {name}
          </h1>
          <div className="page-head__meta meta">
            <span>Sezon özeti, mevcut analizlerden</span>
            <span className="num">En az {formatMinutes(minMinutes)} oynayanlar, kaleci hariç</span>
          </div>
      </TeamHero>
      <GuideBox screen="report" teamId={teamId} />

      <StatTiles label="Rapor özeti">
        {sections.map((sec) => {
          const def = reportSection(sec);
          const top = sec.players[0];
          if (!def || !top) return null;
          return (
            <StatTile
              key={sec.key}
              label={def.title}
              value={labelName(top)}
              lang="en"
              tone={sec.key.startsWith("dependency") ? "accent" : "team"}
              hint={`${def.format(top.value)} ${def.unit}`}
            />
          );
        })}
        {link && (
          <StatTile
            label="En güçlü bağlantı"
            value={`${link.source_name} ↔ ${link.target_name}`}
            lang="en"
            hint={`sezonda ${Math.round(link.passes).toLocaleString("tr-TR")} başarılı pas`}
          />
        )}
      </StatTiles>

      <div className="report-grid">
        {sections.map((s) => (
          <ReportCard key={s.key} section={s} teamId={teamId} />
        ))}
      </div>

      <p className="provenance">
        Rapor yeni bir model değildir: rol profilleri, vazgeçilmezlik (hücum: pas ağı, savunma: pres zinciri) ve
        olası yedek sonuçlarından derlenir. Yapısal değerler bağımlılık göstergesidir, kesin tahmin değildir.
        <br />
        Veri sürümü {version}
      </p>
    </>
  );
}

function ReportCard({ section, teamId }: { section: ReportSection; teamId: string }) {
  const def = reportSection(section);
  if (!def) return null;
  const titleId = `report-${section.key}`;
  const phase = PHASE_OF[section.key] ?? "in_possession";
  return (
    <section className="panel report-card" aria-labelledby={titleId}>
      <div className="report-card__head">
        <h2 className="section-title" id={titleId}>
          {def.title}
        </h2>
        <span className="meta">{def.unit}</span>
      </div>
      <p className="report-card__help">{def.help}</p>
      {section.players.length === 0 ? (
        <p className="meta">Bu bölüm için sonuç yok.</p>
      ) : (
        <ol className="report-list">
          {section.players.map((p, i) => {
            const note = dependencyNote(p);
            return (
              <li key={p.player_id}>
                <span className="num report-list__rank">{i + 1}</span>
                <span className="report-list__who">
                  <Link to={playerHref(p.player_id, teamId, phase)} lang="en">
                    {labelName(p)}
                  </Link>
                  <span className="meta">{positionLabel(p.position)}</span>
                  {note && <span className="meta">{note}</span>}
                </span>
                <span className="num report-list__value">{def.format(p.value)}</span>
              </li>
            );
          })}
        </ol>
      )}
    </section>
  );
}
