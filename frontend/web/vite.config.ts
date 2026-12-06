/// <reference types="vitest/config" />
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Geliştirmede /v1 istekleri yerel API'ye vekillenir (aynı köken, CORS gerekmez):
//   uv run uvicorn nf_api.main:app   (NF_RESULTS_BACKEND=parquet ile yerel veri)
const API_TARGET = process.env.NF_API_TARGET ?? "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/v1": API_TARGET } },
  preview: { proxy: { "/v1": API_TARGET } },
  test: { environment: "jsdom" },
});
