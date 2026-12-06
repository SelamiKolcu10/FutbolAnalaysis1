import type { TeamIdentityFields } from "@nf/domain";
import type { ReactNode } from "react";
import { teamStyle, useRootTeamVars, useTeamTheme } from "../platform/scheme";
import { TeamCrest } from "./TeamCrest";

/**
 * Takım ekranlarının başlığı: kulüp rengi şerit + rozet. İçerik (üst satır, başlık, meta) sayfadan
 * gelir; kulüp renkleri `--team-*` değişkenleriyle alt ağaca da geçer. Takım bilinmiyorsa düz
 * sayfa başlığı.
 */
export function TeamHero({
  team,
  children,
  aside,
}: {
  team: TeamIdentityFields | undefined | null;
  children: ReactNode;
  aside?: ReactNode;
}) {
  const theme = useTeamTheme(team);
  useRootTeamVars(theme);
  return (
    <div className={team ? "page-head team-hero" : "page-head"} style={teamStyle(theme)}>
      <div className="team-hero__main">
        {team && <TeamCrest team={team} size={56} decorative />}
        <div className="team-hero__text">{children}</div>
      </div>
      {aside}
    </div>
  );
}
