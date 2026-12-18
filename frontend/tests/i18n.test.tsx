import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it } from "vitest";
import { LoginPage } from "@/features/auth/AuthPages";
import { useUiStore } from "@/stores/ui-store";

describe("Bilingual i18n (Indonesia & English)", () => {
  beforeEach(() => {
    useUiStore.getState().setLanguage("en");
  });

  it("switches LoginPage text between English and Indonesian", () => {
    render(
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>
    );

    expect(screen.getByText("Sign in to Workspace")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "ID" }));
    expect(screen.getByText("Masuk ke Ruang Kerja")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "EN" }));
    expect(screen.getByText("Sign in to Workspace")).toBeInTheDocument();
  });
});
