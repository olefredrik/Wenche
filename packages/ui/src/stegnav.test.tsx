import { render } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { useTilToppVedStegbytte } from "./stegnav";

function Steg({ steg }: { steg: string }) {
  useTilToppVedStegbytte(steg);
  return <p>{steg}</p>;
}

describe("useTilToppVedStegbytte", () => {
  afterEach(() => vi.restoreAllMocks());

  it("ruller umiddelbart til toppen hver gang steget byttes, ikke ved vanlig omtegning", () => {
    const scrollTo = vi.spyOn(window, "scrollTo").mockImplementation(() => {});
    const { rerender } = render(<Steg steg="oppsett" />);
    scrollTo.mockClear();

    let behaviorUnderRulling = "";
    scrollTo.mockImplementation(() => {
      behaviorUnderRulling = document.documentElement.style.scrollBehavior;
    });
    rerender(<Steg steg="tall" />);
    expect(scrollTo).toHaveBeenCalledTimes(1);
    expect(scrollTo).toHaveBeenCalledWith(0, 0);
    // Umiddelbart: den myke rullingen fra theme.css er slått av mens det rulles, og satt tilbake etterpå.
    expect(behaviorUnderRulling).toBe("auto");
    expect(document.documentElement.style.scrollBehavior).toBe("");

    rerender(<Steg steg="tall" />);
    expect(scrollTo).toHaveBeenCalledTimes(1);
  });
});
