import { describe, expect, it } from "vitest";
import { analysisPaths, findPath, glossary, glossaryEntry, guides, parseRichText } from "../src";

const termIds = (s: string) => [...s.matchAll(/\[\[([a-z0-9-]+)/g)].map((m) => m[1]!);

describe("içerik", () => {
  it("sözlük kimlikleri benzersiz, tanımlar dolu", () => {
    const ids = glossary.map((e) => e.id);
    expect(new Set(ids).size).toBe(ids.length);
    for (const e of glossary) expect(e.short.length && e.long.length).toBeTruthy();
  });

  it("rehberlerdeki her terim sözlükte var", () => {
    for (const g of Object.values(guides)) {
      for (const s of [g!.says, ...g!.howToRead]) {
        for (const id of termIds(s)) expect(glossaryEntry(id), id).toBeDefined();
      }
    }
  });

  it("sıradaki adımlar ve yollar bilinen ekranlara gider", () => {
    const screens = new Set(["home", "teams", "team", "player", "scenario", "report", "matches", "match", "glossary"]);
    for (const g of Object.values(guides)) for (const n of g!.next) expect(screens.has(n.screen)).toBe(true);
    for (const p of analysisPaths) expect(screens.has(p.screen)).toBe(true);
    expect(analysisPaths.map((p) => p.id)).toEqual(["rakip", "senaryo", "mac", "benzer"]);
    expect(findPath("mac")?.screen).toBe("matches");
    expect(findPath("yok")).toBeUndefined();
  });
});

describe("parseRichText", () => {
  it("terimleri ayırır, etiketsizde sözlük adını kullanır", () => {
    expect(parseRichText("a [[xt|xT]] b [[pagerank]].", (id) => glossaryEntry(id)!.term)).toEqual([
      { text: "a " },
      { term: "xt", text: "xT" },
      { text: " b " },
      { term: "pagerank", text: "PageRank (oyun kurma)" },
      { text: "." },
    ]);
  });

  it("işaretsiz metin tek parça", () => {
    expect(parseRichText("düz")).toEqual([{ text: "düz" }]);
  });
});
