import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, vi } from "vitest";

import { App } from "./App";
import { LocaleProvider } from "./i18n/LocaleContext";

function renderApp(path = "/") {
  return render(<QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}><LocaleProvider><MemoryRouter initialEntries={[path]}><App /></MemoryRouter></LocaleProvider></QueryClientProvider>);
}

beforeEach(() => { localStorage.clear(); vi.restoreAllMocks(); });

test("renders Romanian login for an unauthenticated visitor", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({ code: "unauthenticated", message: "Authentication required", details: null }), { status: 401, headers: { "Content-Type": "application/json" } })));
  renderApp();
  expect(await screen.findByRole("heading", { name: "Autentificare" })).toBeInTheDocument();
  expect(screen.getByLabelText("E-mail de serviciu")).toBeInTheDocument();
});

test("employee navigation excludes restricted modules", async () => {
  const fetchMock = vi.fn().mockImplementation((input: string) => {
    if (input.endsWith("/auth/me")) return Promise.resolve(new Response(JSON.stringify({ id: "1", email: "employee@example.com", role: "employee", employee_id: "e1", active: true }), { status: 200, headers: { "Content-Type": "application/json" } }));
    return Promise.resolve(new Response(JSON.stringify({ role: "employee", active_staff: 1, department_count: 1, employee_name: "Fictional Employee", own_title: "Engineer" }), { status: 200, headers: { "Content-Type": "application/json" } }));
  });
  vi.stubGlobal("fetch", fetchMock);
  renderApp("/dashboard");
  expect(await screen.findByText("Fictional Employee")).toBeInTheDocument();
  expect(screen.queryByText("Recrutare")).not.toBeInTheDocument();
  expect(screen.queryByText("Plecări")).not.toBeInTheDocument();
  expect(screen.getByText("Angajați activi")).toBeInTheDocument();
});

