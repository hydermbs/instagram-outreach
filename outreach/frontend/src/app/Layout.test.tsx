import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { Providers } from "./providers";
import { AppRoutes } from "./router";

function renderApp() {
  return render(
    <Providers>
      <MemoryRouter initialEntries={["/campaigns"]}>
        <AppRoutes />
      </MemoryRouter>
    </Providers>,
  );
}

describe("app shell", () => {
  it("renders the sidebar and the default page", () => {
    renderApp();
    expect(screen.getByRole("link", { name: "Campaigns" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Campaigns" })).toBeInTheDocument();
  });

  it("navigates to another route when a link is clicked", async () => {
    renderApp();
    await userEvent.click(screen.getByRole("link", { name: "Review" }));
    expect(screen.getByRole("heading", { name: "Review" })).toBeInTheDocument();
  });
});
