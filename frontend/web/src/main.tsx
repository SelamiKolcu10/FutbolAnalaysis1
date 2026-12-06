import "@fontsource/barlow-condensed/600.css";
import "@fontsource/barlow-condensed/700.css";
import "@fontsource/ibm-plex-sans/400.css";
import "@fontsource/ibm-plex-sans/500.css";
import "@fontsource/ibm-plex-sans/600.css";
import "./styles/base.css";
import "./styles/app.css";
import "./styles/brand.css";

import { createApiClient } from "@nf/api-client";
import { ApiProvider, SessionProvider, createAppQueryClient, createSessionStore } from "@nf/domain";
import { QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { createBrowserRouter } from "react-router";
import { RouterProvider } from "react-router/dom";
import { routes } from "./app/routes";
import { config } from "./platform/config";
import { localSessionPersistence } from "./platform/credentials";
import { injectThemeVariables } from "./platform/theme";

injectThemeVariables();

const sessionStore = createSessionStore(localSessionPersistence);
const api = createApiClient({ baseUrl: config.apiBase, getApiKey: () => sessionStore.get()?.apiKey ?? null });
// 4xx yeniden denenmez; 401 oturumu kapatır; oturum değişince önbellek temizlenir.
const queryClient = createAppQueryClient(sessionStore);
const router = createBrowserRouter(routes);

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <SessionProvider store={sessionStore}>
      <QueryClientProvider client={queryClient}>
        <ApiProvider client={api}>
          <RouterProvider router={router} />
        </ApiProvider>
      </QueryClientProvider>
    </SessionProvider>
  </StrictMode>,
);
