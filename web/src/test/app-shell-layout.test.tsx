import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";

import { AppShellLayout } from "@/app/layouts/AppShellLayout";
import { AppProviders } from "@/app/providers/AppProviders";
import { createQueryClient } from "@/app/providers/query-client";
import { logout } from "@/features/auth/api/auth";
import { useCurrentUser } from "@/features/auth/hooks/useCurrentUser";
import { APIError } from "@/shared/api/http";

vi.mock("@/features/auth/hooks/useCurrentUser", () => ({
  useCurrentUser: vi.fn(),
}));

vi.mock("@/features/auth/api/auth", () => ({
  login: vi.fn(),
  logout: vi.fn(),
  register: vi.fn(),
  getCurrentUser: vi.fn(),
}));

function renderShell() {
  const client = createQueryClient();

  render(
    <AppProviders client={client}>
      <MemoryRouter initialEntries={["/"]}>
        <Routes>
          <Route element={<AppShellLayout />} path="/">
            <Route element={<div>workspace screen</div>} index />
          </Route>
          <Route element={<div>login screen</div>} path="/login" />
        </Routes>
      </MemoryRouter>
    </AppProviders>,
  );

  return { client };
}

describe("app shell layout", () => {
  it("redirects to login when session bootstrap returns 401", async () => {
    vi.mocked(useCurrentUser).mockReturnValue({
      error: new APIError(401, "unauthorized"),
      isError: true,
      isPending: false,
    } as never);

    renderShell();

    await screen.findByText("login screen");
  });

  it("clears the query cache and redirects on logout", async () => {
    vi.mocked(useCurrentUser).mockReturnValue({
      data: {
        email: "user@example.com",
        user_id: "user-id",
      },
      isError: false,
      isPending: false,
    } as never);
    vi.mocked(logout).mockResolvedValue(undefined);
    const user = userEvent.setup();
    const { client } = renderShell();
    client.setQueryData(["sample"], { hello: "world" });

    await user.click(screen.getByRole("button", { name: "Выйти" }));

    await screen.findByText("login screen");
    await waitFor(() => {
      expect(client.getQueryData(["sample"])).toBeUndefined();
    });
  });

  it("shows email without the session label", () => {
    vi.mocked(useCurrentUser).mockReturnValue({
      data: {
        email: "user@example.com",
        user_id: "user-id",
      },
      isError: false,
      isPending: false,
    } as never);

    renderShell();

    expect(screen.getByText("user@example.com")).toBeInTheDocument();
    expect(screen.queryByText("Сессия")).not.toBeInTheDocument();
  });
});
