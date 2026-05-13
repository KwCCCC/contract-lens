import { render, screen, fireEvent } from "@testing-library/react";
import { beforeEach, expect, test } from "vitest";
import { PackageSteps } from "../PackageSteps";

beforeEach(() => {
  localStorage.clear();
});

test("renders all 4 step titles", () => {
  render(<PackageSteps token="abc" />);
  expect(screen.getByText(/내용증명 발송/)).toBeInTheDocument();
  expect(screen.getByText(/사업주 응답 대기/)).toBeInTheDocument();
  expect(screen.getByText(/고용노동부 진정 접수/)).toBeInTheDocument();
  expect(screen.getByText(/근로감독관 조사·처분/)).toBeInTheDocument();
});

test("checkbox toggle persists to localStorage", () => {
  render(<PackageSteps token="abc" />);
  const [checkbox] = screen.getAllByRole("checkbox") as [HTMLElement];
  fireEvent.click(checkbox);
  expect(localStorage.getItem("spec17.progress.abc.step1.0")).toBe("1");
});

test("restores checked state from localStorage on remount", () => {
  localStorage.setItem("spec17.progress.abc.step1.0", "1");
  render(<PackageSteps token="abc" />);
  const [checkbox] = screen.getAllByRole("checkbox") as [HTMLElement];
  expect(checkbox).toBeChecked();
});

test("download chip href points to forms path", () => {
  render(<PackageSteps token="abc" />);
  const chips = screen.getAllByText(/내용증명 표준 양식/);
  const link = (chips[0] as HTMLElement).closest("a")!;
  expect(link.getAttribute("href")).toBe("/forms/content_certification.hwp");
  expect(link.hasAttribute("download")).toBe(true);
});

test("step3 has 진정서 download chip", () => {
  render(<PackageSteps token="abc" />);
  const summary = screen.getByText(/고용노동부 진정 접수/).closest("summary");
  fireEvent.click(summary!);
  expect(screen.getAllByText(/고용노동부 진정서 양식/).length).toBeGreaterThan(0);
});

test("progress bar reflects checked items", () => {
  render(<PackageSteps token="abc" />);
  expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "0");
  fireEvent.click((screen.getAllByRole("checkbox") as HTMLElement[])[0]!);
  const bar = screen.getByRole("progressbar");
  expect(Number(bar.getAttribute("aria-valuenow"))).toBeGreaterThan(0);
});
