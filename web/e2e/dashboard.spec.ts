import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

test.use({ viewport: { width: 1440, height: 900 } });

async function openDashboard(page: import("@playwright/test").Page) {
  await signIn(page);
  await page.getByRole("button", { name: "Dashboard" }).click();
}

test("Utilization shows four region donuts, the legend and the route type switch", async ({ page }) => {
  await openDashboard(page);
  const card = page.getByRole("region", { name: "Utilization" });
  for (const region of ["North", "Central", "South", "East Coast"]) {
    const donut = card.getByRole("button", { name: new RegExp(`^${region}`) });
    await expect(donut).toBeVisible();
    for (const word of ["Available", "Requested", "Reserved", "Avg loss/km"]) {
      await expect(donut.getByText(word)).toBeVisible();
    }
  }
  await expect(card.getByRole("button", { name: /^Network/ })).toHaveCount(0);
  for (const type of ["All", "Trunk", "Metro", "DC-DC", "DC-TOC"]) {
    await expect(card.getByRole("button", { name: type, exact: true })).toBeVisible();
  }
});

test("Clicking a region focuses the dashboard and the chip clears it", async ({ page }) => {
  await openDashboard(page);
  const card = page.getByRole("region", { name: "Utilization" });
  const enabled = card.locator("button[aria-pressed]:not([disabled])").filter({ hasText: /North|Central|South|East Coast/ });
  const region = enabled.first();
  await region.click();
  await expect(region).toHaveAttribute("aria-pressed", "true");
  await expect(card.getByRole("button", { name: "Clear focus" })).toBeVisible();
  await card.getByRole("button", { name: "Clear focus" }).click();
  await expect(card.getByRole("button", { name: "Clear focus" })).toHaveCount(0);
});

test("Segment ranking lists every verified segment and filters by a picked customer", async ({ page }) => {
  await openDashboard(page);
  const ranking = page.getByRole("region", { name: "Segment ranking" });
  await ranking.locator("tbody tr").first().waitFor();
  await expect(ranking.getByRole("button", { name: "Highest loss" })).toBeDisabled();
  await expect(ranking.getByTestId("ranking-count")).toHaveCount(0);
  const all = await ranking.locator("tbody tr").count();
  expect(all).toBeGreaterThan(6);
  const hotspots = page.getByRole("region", { name: "Customer hotspots" });
  const first = hotspots.locator("tbody tr th button").first();
  await first.click();
  await expect(ranking.getByRole("button", { name: "Clear customer" })).toBeVisible();
  await first.click();
  await expect(ranking.getByRole("button", { name: "Clear customer" })).toHaveCount(0);
});

test("Customer hotspots lists customers by region with totals", async ({ page }) => {
  await openDashboard(page);
  const card = page.getByRole("region", { name: "Customer hotspots" });
  for (const column of ["Customer", "North", "Central", "South", "East Coast", "Total", "Share"]) {
    await expect(card.getByRole("columnheader", { name: column })).toBeVisible();
  }
  const totals = await card.locator("tbody tr td:nth-last-child(2)").allTextContents();
  const sum = totals.reduce((all, text) => all + Number.parseInt(text, 10), 0);
  expect(totals.length).toBeGreaterThan(0);
  await expect(card.locator("tfoot td").nth(-2)).toHaveText(String(sum));
});

test("Dashboard survives a trip to another tab and back", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await signIn(page, "admin1");
  await page.getByRole("button", { name: "Dashboard" }).click();
  await page.getByRole("button", { name: /Approvals/ }).click();
  await page.getByRole("button", { name: /Inventory/ }).click();
  await expect(page.getByRole("region", { name: "Customer hotspots" })).toBeVisible();
  await page.getByRole("button", { name: "Map", exact: true }).click();
  await expect(page.getByTestId("network-map")).toBeVisible();
  expect(errors).toEqual([]);
});

test("A region and route filter show a chip and a count, and the chip clears them", async ({ page }) => {
  await openDashboard(page);
  const ranking = page.getByRole("region", { name: "Segment ranking" });
  const util = page.getByRole("region", { name: "Utilization" });
  await ranking.locator("tbody tr").first().waitFor();
  const all = await ranking.locator("tbody tr").count();
  await util.getByRole("button", { name: /^South/ }).click();
  await util.getByRole("button", { name: "Metro", exact: true }).click();
  await expect(ranking.locator(".card-h").getByText("South · Metro")).toBeVisible();
  const shown = await ranking.locator("tbody tr").count();
  expect(shown).toBeLessThan(all);
  await expect(ranking.getByTestId("ranking-count")).toHaveText(`Showing ${shown} of ${all}`);
  for (const text of await ranking.locator("tbody tr td:nth-child(2)").allInnerTexts()) {
    expect(text).toContain("South · Metro");
  }
  await ranking.getByRole("button", { name: "Clear filter" }).click();
  await expect(ranking.getByTestId("ranking-count")).toHaveCount(0);
  expect(await ranking.locator("tbody tr").count()).toBe(all);
  await expect(util.getByRole("button", { name: "Clear focus" })).toHaveCount(0);
});
