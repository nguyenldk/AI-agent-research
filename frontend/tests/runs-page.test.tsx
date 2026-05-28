import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import RunsPage from "@/app/runs/page";

vi.mock("next/link", () => ({
  default: ({ href, children }: { href: string; children: React.ReactNode }) => (
    <a href={href}>{children}</a>
  ),
}));

const getHealth = vi.fn();
const startPhase1Run = vi.fn();
const startPhase2Run = vi.fn();

vi.mock("@/lib/api", () => ({
  ApiError: class ApiError extends Error {
    status: number;
    detail: string;
    constructor(status: number, detail: string) {
      super(detail);
      this.status = status;
      this.detail = detail;
    }
  },
  getHealth: (...args: unknown[]) => getHealth(...args),
  startPhase1Run: (...args: unknown[]) => startPhase1Run(...args),
  startPhase2Run: (...args: unknown[]) => startPhase2Run(...args),
}));

vi.mock("@/lib/storage", () => ({
  loadLatestRun: () => null,
  saveLatestRun: vi.fn(),
  clearLatestRun: vi.fn(),
}));

describe("RunsPage", () => {
  beforeEach(() => {
    getHealth.mockResolvedValue({ status: "ok" });
  });

  it("renders phase 1 and phase 2 start buttons", async () => {
    render(<RunsPage />);
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /start phase 1 run/i })).toBeInTheDocument();
    });
    expect(screen.getByRole("button", { name: /start phase 2 run/i })).toBeInTheDocument();
  });
});
