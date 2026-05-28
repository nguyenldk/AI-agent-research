import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import HomePage from "@/app/page";

vi.mock("next/link", () => ({
  default: ({ href, children }: { href: string; children: React.ReactNode }) => (
    <a href={href}>{children}</a>
  ),
}));

describe("HomePage", () => {
  it("renders project overview", () => {
    render(<HomePage />);
    expect(screen.getByRole("heading", { name: /project overview/i })).toBeInTheDocument();
    expect(screen.getByText(/Robin-inspired multi-agent pipeline/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /open runs dashboard/i })).toHaveAttribute(
      "href",
      "/runs",
    );
  });
});
