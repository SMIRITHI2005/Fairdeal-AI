import { describe, expect, it } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { CategoryTag, SeverityBadge, StatusBadge } from "./Badges";

describe("UI Badges", () => {
  it("renders severity, status, and category labels", () => {
    const html = renderToStaticMarkup(
      <div>
        <SeverityBadge severity="Critical" />
        <StatusBadge status="Under Review" />
        <CategoryTag category="Fairness" />
      </div>
    );
    expect(html).toContain("Critical");
    expect(html).toContain("Under Review");
    expect(html).toContain("Fairness");
  });
});
