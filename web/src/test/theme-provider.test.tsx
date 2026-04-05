import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import { AppProviders } from "@/app/providers/AppProviders";
import { createQueryClient } from "@/app/providers/query-client";
import { ThemeToggle } from "@/shared/ui/ThemeToggle";
import { THEME_STORAGE_KEY } from "@/shared/config/constants";

describe("theme provider", () => {
  it("persists theme selection in localStorage", async () => {
    const user = userEvent.setup();

    render(
      <AppProviders client={createQueryClient()}>
        <ThemeToggle />
      </AppProviders>,
    );

    expect(
      screen.getByRole("button", { name: "Включить тёмную тему" }),
    ).toBeInTheDocument();

    await user.click(
      screen.getByRole("button", { name: "Включить тёмную тему" }),
    );

    expect(window.localStorage.getItem(THEME_STORAGE_KEY)).toBe("dark");
    expect(document.documentElement.dataset.theme).toBe("dark");
    expect(
      screen.getByRole("button", { name: "Включить светлую тему" }),
    ).toBeInTheDocument();
  });

  it("reads the persisted theme on first render", () => {
    window.localStorage.setItem(THEME_STORAGE_KEY, "dark");

    render(
      <AppProviders client={createQueryClient()}>
        <ThemeToggle />
      </AppProviders>,
    );

    expect(document.documentElement.dataset.theme).toBe("dark");
    expect(
      screen.getByRole("button", { name: "Включить светлую тему" }),
    ).toBeInTheDocument();
  });
});
