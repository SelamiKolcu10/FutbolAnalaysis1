import type { RouteObject } from "react-router";
import { GlossaryPage } from "../pages/GlossaryPage";
import { HomePage } from "../pages/HomePage";
import { MatchReportPage } from "../pages/MatchReportPage";
import { NotFoundPage } from "../pages/NotFoundPage";
import { PlayerPage } from "../pages/PlayerPage";
import { ReportPage } from "../pages/ReportPage";
import { ScenarioPage } from "../pages/ScenarioPage";
import { TeamMatchesPage } from "../pages/TeamMatchesPage";
import { TeamPage } from "../pages/TeamPage";
import { TeamsPage } from "../pages/TeamsPage";
import { AppShell } from "./AppShell";

/** Derin bağlantı: her ekran ve seçim (faz, oyuncu) URL'de durur, paylaşılabilir. */
export const routes: RouteObject[] = [
  {
    element: <AppShell />,
    children: [
      { path: "/", element: <HomePage /> },
      { path: "/takimlar", element: <TeamsPage /> },
      { path: "/sozluk", element: <GlossaryPage /> },
      { path: "/teams/:teamId", element: <TeamPage /> },
      { path: "/teams/:teamId/scenario", element: <ScenarioPage /> },
      { path: "/teams/:teamId/report", element: <ReportPage /> },
      { path: "/teams/:teamId/matches", element: <TeamMatchesPage /> },
      { path: "/matches/:matchId", element: <MatchReportPage /> },
      { path: "/players/:playerId", element: <PlayerPage /> },
      { path: "*", element: <NotFoundPage /> },
    ],
  },
];
