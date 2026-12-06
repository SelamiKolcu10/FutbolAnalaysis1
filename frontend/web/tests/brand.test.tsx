import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, beforeAll, describe, expect, it } from "vitest";
import { TeamCrest } from "../src/components/TeamCrest";
import { TeamHero } from "../src/components/TeamHero";

beforeAll(() => {
  window.matchMedia = ((q: string) => ({
    matches: q.includes("dark"),
    media: q,
    addEventListener() {},
    removeEventListener() {},
  })) as unknown as typeof window.matchMedia;
});
afterEach(cleanup);

const spurs = { name: "Tottenham Hotspur", code: "TOT", primary_color: "#132257", secondary_color: "#ffffff" };

describe("TeamCrest", () => {
  it("kodu yazar, takım adıyla erişilebilir", () => {
    render(<TeamCrest team={spurs} />);
    const img = screen.getByRole("img", { name: "Tottenham Hotspur" });
    expect(img.textContent).toBe("TOT");
  });

  it("kimliği olmayan takımda addan kod üretir", () => {
    render(<TeamCrest team={{ name: "Köln", code: null, primary_color: null, secondary_color: null }} />);
    expect(screen.getByRole("img", { name: "Köln" }).textContent).toBe("KOL");
  });

  it("dekoratifken ekran okuyucudan gizlenir", () => {
    const { container } = render(<TeamCrest team={spurs} decorative />);
    expect(screen.queryByRole("img")).toBeNull();
    expect(container.querySelector("svg")?.getAttribute("aria-hidden")).toBe("true");
  });
});

describe("TeamHero", () => {
  it("kulüp renklerini değişken olarak verir; koyu temada lacivert açılır", () => {
    const { container } = render(
      <TeamHero team={spurs}>
        <h1>Tottenham Hotspur</h1>
      </TeamHero>,
    );
    const el = container.querySelector<HTMLElement>(".team-hero")!;
    expect(el.style.getPropertyValue("--team-primary")).toBe("#132257");
    expect(el.style.getPropertyValue("--team-accent")).not.toBe("#132257");
    expect(screen.getByRole("heading", { name: "Tottenham Hotspur" })).toBeTruthy();
  });

  it("takım yoksa düz başlık", () => {
    const { container } = render(
      <TeamHero team={undefined}>
        <h1>X</h1>
      </TeamHero>,
    );
    expect(container.querySelector(".team-hero")).toBeNull();
    expect(container.querySelector(".page-head")).toBeTruthy();
  });
});
