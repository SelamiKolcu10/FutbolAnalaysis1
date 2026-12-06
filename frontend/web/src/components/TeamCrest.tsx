import type { TeamIdentityFields } from "@nf/domain";
import { useTeamTheme } from "../platform/scheme";

/**
 * Kulüp renkli kalkan rozeti (gerçek arma değil; armalar tescilli marka). SVG yolu RN'e
 * (`react-native-svg`) olduğu gibi taşınabilir.
 */
export function TeamCrest({
  team,
  size = 40,
  decorative = false,
}: {
  team: TeamIdentityFields;
  size?: number;
  decorative?: boolean;
}) {
  const t = useTeamTheme(team)!;
  return (
    <svg
      className="crest"
      width={size}
      height={(size * 46) / 40}
      viewBox="0 0 40 46"
      role={decorative ? undefined : "img"}
      aria-hidden={decorative || undefined}
      aria-label={decorative ? undefined : team.name}
    >
      <path
        d="M3 3h34v22.5c0 9.6-7.4 15.2-17 18.3C10.4 40.7 3 35.1 3 25.5z"
        fill={t.primary}
        stroke={t.crestEdge}
        strokeWidth="1.5"
      />
      <path d="M3 3h34v5H3z" fill={t.secondary} opacity="0.9" />
      <text
        x="20"
        y="26"
        textAnchor="middle"
        dominantBaseline="middle"
        fill={t.crestFg}
        fontFamily="var(--font-display)"
        fontWeight="700"
        fontSize={t.code.length > 3 ? 10 : 13}
        letterSpacing="0.4"
      >
        {t.code}
      </text>
    </svg>
  );
}
