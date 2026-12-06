import { dark, light, type Palette } from "@nf/design-tokens";
import { teamTheme, type TeamIdentityFields, type TeamTheme } from "@nf/domain";
import type { CSSProperties } from "react";
import { useMediaQuery } from "./hooks";

/** Sistem tema tercihine göre etkin palet (CSS değişkenleriyle aynı kaynak). */
export function usePalette(): Palette {
  return useMediaQuery("(prefers-color-scheme: dark)") ? dark : light;
}

/** Takımın etkin temadaki renkleri; takım bilinmiyorsa null. */
export function useTeamTheme(team: TeamIdentityFields | undefined | null): TeamTheme | null {
  const p = usePalette();
  return team ? teamTheme(team, p.surface, p.ink) : null;
}

/** Kulüp rengini alt ağaca CSS değişkeni olarak verir (`--team-accent` …). */
export function teamStyle(t: TeamTheme | null): CSSProperties | undefined {
  if (!t) return undefined;
  return {
    "--team-primary": t.primary,
    "--team-accent": t.accent,
    "--team-accent-text": t.accentText,
    "--hero-from": t.heroFrom,
    "--hero-to": t.heroTo,
  } as CSSProperties;
}
