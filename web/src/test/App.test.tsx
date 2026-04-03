import { render, screen } from "@testing-library/react";
import { RouterProvider, createMemoryRouter } from "react-router-dom";

import { routes } from "@/app/router";

describe("web bootstrap router", () => {
  it("renders the hello-world home page", () => {
    const router = createMemoryRouter(routes, {
      initialEntries: ["/"],
    });

    render(<RouterProvider router={router} />);

    expect(
      screen.getByRole("heading", {
        name: /hello world для будущего frontend-приложения convertinio/i,
      }),
    ).toBeInTheDocument();
  });

  it("renders the not found page for unknown routes", () => {
    const router = createMemoryRouter(routes, {
      initialEntries: ["/missing"],
    });

    render(<RouterProvider router={router} />);

    expect(
      screen.getByRole("heading", {
        name: /такой страницы пока нет/i,
      }),
    ).toBeInTheDocument();
  });
});
