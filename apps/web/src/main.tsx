import "@fontsource/barlow-condensed/600.css";
import "@fontsource/barlow-condensed/700.css";
import "@fontsource/ibm-plex-sans/400.css";
import "@fontsource/ibm-plex-sans/500.css";
import "@fontsource/ibm-plex-sans/600.css";
import "./styles/base.css";
import "./styles/app.css";

import { ApiError, createApiClient } from "@nf/api-client";
import { ApiProvider } from "@nf/domain";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { createBrowserRouter } from "react-router";
import { RouterProvider } from "react-router/dom";
import { routes } from "./app/routes";
import { config } from "./platform/config";
import { injectThemeVariables } from "./platform/theme";

injectThemeVariables();

const api = createApiClient({ baseUrl: config.apiBase, tenantId: config.tenantId });
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // 4xx kalıcıdır (yok/geçersiz); yalnızca ağ ve sunucu hataları yeniden denenir.
      retry: (count, error) => !(error instanceof ApiError && error.status >= 400 && error.status < 500) && count < 2,
      refetchOnWindowFocus: false,
    },
  },
});
const router = createBrowserRouter(routes);

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <ApiProvider client={api}>
        <RouterProvider router={router} />
      </ApiProvider>
    </QueryClientProvider>
  </StrictMode>,
);
