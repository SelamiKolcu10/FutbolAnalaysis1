import type { RouteObject } from "react-router";
import { NotFoundPage } from "../pages/NotFoundPage";
import { PlayerPage } from "../pages/PlayerPage";
import { ReportPage } from "../pages/ReportPage";
import { ScenarioPage } from "../pages/ScenarioPage";
import { TeamPage } from "../pages/TeamPage";
import { TeamsPage } from "../pages/TeamsPage";
import { AppShell } from "./AppShell";

/** Derin bağlantı: her ekran ve seçim (faz, oyuncu) URL'de durur, paylaşılabilir. */
export const routes: RouteObject[] = [
  {
    element: <AppShell />,
    children: [
      { path: "/", element: <TeamsPage /> },
      { path: "/teams/:teamId", element: <TeamPage /> },
      { path: "/teams/:teamId/scenario", element: <ScenarioPage /> },
      { path: "/teams/:teamId/report", element: <ReportPage /> },
      { path: "/players/:playerId", element: <PlayerPage /> },
      { path: "*", element: <NotFoundPage /> },
    ],
  },
];
