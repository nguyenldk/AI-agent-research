import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi, beforeEach } from "vitest";
import RunsPage from "@/app/runs/page";

vi.mock("next/link", () => ({
  default: ({ children, href }: { children: React.ReactNode; href: string }) => (
    <a href={href}>{children}</a>
  ),
}));

vi.mock("@/lib/api", () => ({
  getHealth: vi.fn().mockResolvedValue({ status: "ok" }),
  startPhase1Run: vi.fn(),
  startPhase2Run: vi.fn(),
  ApiError: class ApiError extends Error {
    status = 401;
    detail = "auth";
  },
}));

vi.mock("@/lib/storage", () => ({
  loadLatestRun: () => null,
  saveLatestRun: vi.fn(),
  clearLatestRun: vi.fn(),
}));

describe("AUTH-014 frontend gating", () => {
  beforeEach(() => {
    vi.stubEnv("NEXT_PUBLIC_REQUIRE_AUTH", "false");
    sessionStorage.clear();
  });

  it("does not show access-denied when auth not required", async () => {
    render(<RunsPage />);
    expect(screen.queryByTestId("access-denied")).toBeNull();
    expect(screen.queryByTestId("internal-auth-panel")).toBeNull();
  });

  it("shows access-denied and hides run panel when auth required without token", async () => {
    vi.stubEnv("NEXT_PUBLIC_REQUIRE_AUTH", "true");
    render(<RunsPage />);
    expect(screen.getByTestId("access-denied")).toBeTruthy();
    expect(screen.getByTestId("internal-auth-panel")).toBeTruthy();
    expect(screen.queryByText("Start a run")).toBeNull();
  });
});
