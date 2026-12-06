import { describe, expect, it } from "vitest";
import type { SourcesOut } from "@nf/api-client";
import { sourceNotice } from "../src";

function sources(commercial: boolean, ids: string[], attributions: string[]): SourcesOut {
  return {
    datasets: [
      {
        dataset_id: "w:1",
        source: "w",
        license_id: ids[0] ?? "x",
        license_name: "L",
        commercial_use: commercial,
        redistribution: commercial,
      },
    ],
    summary: { commercial_use: commercial, redistribution: commercial, license_ids: ids, attributions },
  };
}

describe("sourceNotice", () => {
  it("kaynak yoksa null döner (genel atfa düşülür)", () => {
    expect(sourceNotice(undefined)).toBeNull();
    expect(sourceNotice({ ...sources(true, [], []), datasets: [] })).toBeNull();
  });

  it("ticari kullanım açıksa uyarı yok, atıflar korunur", () => {
    expect(sourceNotice(sources(true, ["CC-BY-4.0"], ["Wyscout"]))).toEqual({
      attributions: ["Wyscout"],
      restriction: null,
    });
  });

  it("ticari kullanım kapalıysa uyarı verir; etiketsiz veri ayrıca belirtilir", () => {
    expect(sourceNotice(sources(false, ["CC0-1.0"], []))?.restriction).toMatch(/izin vermiyor/);
    expect(sourceNotice(sources(false, ["unknown"], []))?.restriction).toMatch(/etiketi eksik/);
  });
});
