import React from "react";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ExportModal } from "./export-modal";

describe("ExportModal", () => {
  it("allows selecting Vietnamese-only export and closing", () => {
    const onClose = vi.fn();
    render(<ExportModal open onClose={onClose} />);
    const option = screen.getByLabelText("Vietnamese only");
    fireEvent.click(option);
    expect(option).toBeChecked();
    fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
    expect(onClose).toHaveBeenCalledOnce();
  });
});
