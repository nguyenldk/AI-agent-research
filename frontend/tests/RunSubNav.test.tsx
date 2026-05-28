import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { RunSubNav } from "@/components/RunSubNav";

vi.mock("next/navigation", () => ({
  usePathname: () => "/runs/abc/evidence",
}));

vi.mock("next/link", () => ({
  default: ({
    href,
    children,
    className,
  }: {
    href: string;
    children: React.ReactNode;
    className?: string;
  }) => (
    <a href={href} className={className}>
      {children}
    </a>
  ),
}));

describe("RunSubNav", () => {
  it("includes overview and evidence for phase 1 runs", () => {
    render(<RunSubNav runId="abc" isPhase2={false} />);
    expect(screen.getByRole("link", { name: "Overview" })).toHaveAttribute(
      "href",
      "/runs/abc",
    );
    expect(screen.getByRole("link", { name: "Evidence" })).toHaveAttribute(
      "href",
      "/runs/abc/evidence",
    );
    expect(screen.queryByRole("link", { name: "Ranked" })).not.toBeInTheDocument();
  });

  it("includes phase 2 artifact links when isPhase2", () => {
    render(<RunSubNav runId="abc" isPhase2={true} />);
    for (const label of ["Overview", "Evidence", "Ranked", "Formulas", "Dossiers", "Report"]) {
      expect(screen.getByRole("link", { name: label })).toBeInTheDocument();
    }
  });
});
