import { dark, light, sequentialRamp, toCssVariables } from "@nf/design-tokens";

/** Tasarım belirteçlerini CSS değişkeni olarak belgeye ekler (açık + sistem tercihine göre koyu). */
export function injectThemeVariables(doc: Document = document): void {
  const style = doc.createElement("style");
  style.dataset.nfTokens = "";
  style.textContent = [
    `:root {\n${toCssVariables(light)}\n}`,
    `@media (prefers-color-scheme: dark) {\n:root {\n${toCssVariables(dark, { withScales: false, ramp: sequentialRamp.dark })}\n}\n}`,
  ].join("\n");
  doc.head.prepend(style);
}
