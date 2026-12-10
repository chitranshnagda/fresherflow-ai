import { expect, test } from "@playwright/test";

test("search, save, track and reload a sample role", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Find your first role." })).toBeVisible();
  await page.getByRole("button", { name: "Internships", exact: true }).click();
  await expect(page.locator(".job-card h3")).toHaveCount(3);
  await page.getByRole("textbox", { name: "Job title or skill" }).fill("Figma");
  await page.getByRole("button", { name: "Search jobs", exact: true }).click();
  await expect(page.locator(".job-card h3")).toHaveCount(1);
  const title = "Product Design Intern";
  const bookmark = page.getByRole("button", { name: new RegExp(`^(Save|Unsave) ${title}$`) });
  if ((await bookmark.getAttribute("aria-pressed")) === "false") {
    await bookmark.click();
    await expect(bookmark).toHaveAttribute("aria-pressed", "true");
  }
  await page.getByRole("button", { name: "View details" }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByText("Sample listing")).toBeVisible();
  const tracking = dialog.getByRole("button", { name: "Track application" });
  if (await tracking.isEnabled()) {
    await tracking.click();
    await expect(tracking).toBeDisabled();
  }
  await dialog.getByRole("button", { name: "Close" }).click();
  await page.reload();
  await page.getByRole("button", { name: "Saved jobs", exact: true }).click();
  await expect(page.getByRole("heading", { name: title })).toBeVisible();
  await page.getByRole("button", { name: "Applications", exact: true }).click();
  const status = page.getByRole("combobox", { name: "Application status" }).first();
  await expect(status).toBeVisible();
  await page.getByRole("button", { name: "Notes", exact: true }).first().click();
  await page.getByRole("textbox", { name: "Notes" }).fill("Prepare portfolio examples");
  await page.getByRole("button", { name: "Save notes" }).click();
  await expect(page.getByText("Prepare portfolio examples")).toBeVisible();
  await status.selectOption("Interview");
  await expect(status).toHaveValue("Interview");
  await page.reload();
  await page.getByRole("button", { name: "Applications", exact: true }).click();
  await expect(page.getByRole("combobox", { name: "Application status" }).first()).toHaveValue("Interview");
  await page.getByRole("button", { name: "Remove application" }).first().click();
  await expect(page.getByRole("heading", { name: "No applications tracked" })).toBeVisible();
  await page.getByRole("button", { name: "Saved jobs", exact: true }).click();
  await page.getByRole("button", { name: `Unsave ${title}` }).click();
  await expect(page.getByRole("heading", { name: "No saved jobs yet" })).toBeVisible();
});

test("mobile navigation and display controls", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Find your first role." })).toBeVisible();
  await page.getByRole("button", { name: "Use dark mode" }).click();
  await expect(page.locator(".shell")).toHaveClass(/dark/);
  await page.reload();
  await expect(page.locator(".shell")).toHaveClass(/dark/);
  await page.getByRole("button", { name: "Use light mode" }).click();
  await page.reload();
  await expect(page.getByRole("button", { name: "Use dark mode" })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
  await page.getByRole("button", { name: "Open navigation" }).click();
  await page.getByRole("button", { name: "Career toolkit", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Skills and learning plan" })).toBeVisible();
});

test("compare skills, review insights and open email settings", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Career toolkit", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Skills and learning plan" })).toBeVisible();
  await page.getByRole("button", { name: "Resume studio" }).click();
  await page.getByRole("textbox", { name: "Resume text" }).fill("Skills:\nPython, Git");
  await page.getByRole("button", { name: "Analyze text" }).click();
  await expect(page.getByText("Skills found: Python, Git")).toBeVisible();
  await page.getByRole("button", { name: "Link risk" }).click();
  await page.getByRole("textbox", { name: "Application URL" }).fill("http://bit.ly/example");
  await page.getByRole("button", { name: "Check link" }).click();
  await expect(page.getByText(/A URL shortener obscures/)).toBeVisible();
  await page.getByRole("button", { name: "Market insights", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Skills in current listings" })).toBeVisible();
  await page.getByRole("button", { name: "Python 3" }).click();
  await expect(page.getByText("Python appears in 3 listings.")).toBeVisible();
  await expect(page.getByText("No sourced compensation available.")).toBeVisible();
  await page.getByRole("button", { name: "Email alerts" }).click();
  await expect(page.getByText("Email delivery is unavailable in this workspace.")).toBeVisible();
});

test("guided interview questions rotate without a model provider", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Career toolkit", exact: true }).click();
  await page.getByRole("button", { name: "Interview practice", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Guided mock interview" })).toBeVisible();
  await expect(page.getByText(/learned a new skill/)).toBeVisible();
  await page.getByRole("button", { name: "Next question" }).click();
  await expect(page.getByText(/disagreement on a team/)).toBeVisible();
  await expect(page.getByLabel("Local camera preview")).toBeHidden();
});

test("dashboard section survives reload and follows browser history", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Saved jobs", exact: true }).click();
  await expect(page).toHaveURL(/section=saved/);
  await page.reload();
  await expect(page.getByRole("heading", { name: "Saved jobs", exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Applications", exact: true }).click();
  await expect(page).toHaveURL(/section=applications/);
  await page.goBack();
  await expect(page.getByRole("heading", { name: "Saved jobs", exact: true })).toBeVisible();
  await page.goForward();
  await expect(page.getByRole("heading", { name: "Applications", exact: true })).toBeVisible();
});

test("workspace failure shows a retry and recovers", async ({ page }) => {
  const endpoint = "**/api/v1/workspace";
  await page.route(endpoint, (route) => route.fulfill({ status: 500, body: "Internal Server Error" }));
  await page.goto("/?section=profile");
  await expect(page.getByRole("alert").filter({ hasText: "Could not load your workspace." })).toBeVisible();
  await expect(page.getByText("Loading workspace…")).toHaveCount(0);
  await page.unroute(endpoint);
  await page.getByRole("button", { name: "Try again", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Education and preferences" })).toBeVisible();
});
