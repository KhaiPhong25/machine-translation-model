import React from "react";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import ProfilePage from "./page";
import { authApi } from "@/lib/api-client";

const push = vi.fn();

vi.mock("next/navigation", () => ({ useRouter: () => ({ push }) }));
vi.mock("@/components/app-provider", () => ({ useApp: () => ({ authenticated: true, favoriteArticles: [] }) }));
vi.mock("@/lib/api-client", () => ({
  authApi: { logout: vi.fn() },
  hasSession: () => true,
}));

describe("ProfilePage", () => {
  beforeEach(() => {
    push.mockReset();
    vi.mocked(authApi.logout).mockReset();
    vi.spyOn(window, "confirm").mockReturnValue(true);
  });

  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("logs out from the profile page", async () => {
    vi.mocked(authApi.logout).mockResolvedValue();

    render(<ProfilePage />);
    fireEvent.click(await screen.findByRole("button", { name: "Log out" }));

    await waitFor(() => {
      expect(authApi.logout).toHaveBeenCalledOnce();
      expect(push).toHaveBeenCalledWith("/auth");
    });
  });

  it("keeps the current session when logout is cancelled", async () => {
    vi.mocked(window.confirm).mockReturnValue(false);

    render(<ProfilePage />);
    fireEvent.click(await screen.findByRole("button", { name: "Log out" }));

    expect(authApi.logout).not.toHaveBeenCalled();
    expect(push).not.toHaveBeenCalled();
  });
});
