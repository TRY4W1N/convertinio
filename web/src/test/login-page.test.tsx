import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";

import { AppProviders } from "@/app/providers/AppProviders";
import { createQueryClient } from "@/app/providers/query-client";
import { LoginPage } from "@/pages/LoginPage";
import { login } from "@/features/auth/api/auth";

vi.mock("@/features/auth/api/auth", () => ({
  login: vi.fn(),
  logout: vi.fn(),
  register: vi.fn(),
  getCurrentUser: vi.fn(),
}));

describe("login page", () => {
  it("redirects to the intended route after successful login", async () => {
    vi.mocked(login).mockResolvedValue({
      email: "user@example.com",
      user_id: "user-id",
    });
    const user = userEvent.setup();

    render(
      <AppProviders client={createQueryClient()}>
        <MemoryRouter
          initialEntries={[
            {
              pathname: "/login",
              state: { from: "/task/abc" },
            },
          ]}
        >
          <Routes>
            <Route element={<LoginPage />} path="/login" />
            <Route
              element={<div>task detail route</div>}
              path="/task/:taskId"
            />
          </Routes>
        </MemoryRouter>
      </AppProviders>,
    );

    await user.type(screen.getByLabelText("Email"), "user@example.com");
    await user.type(screen.getByLabelText("Пароль"), "secret123");
    await user.click(screen.getByRole("button", { name: "Войти" }));

    await screen.findByText("task detail route");
    expect(vi.mocked(login).mock.calls[0]?.[0]).toEqual({
      email: "user@example.com",
      password: "secret123",
    });
  });
});
