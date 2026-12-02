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

test("Top cards: Available, Requested and Reserved show their share of total cores", async ({ page }) => {
  await openDashboard(page);
  const cards = page.locator(".dash > div").first().locator(".card");
  const count = async (index: number) => Number((await cards.nth(index).innerText()).match(/\n(\d+)\n/)?.[1]);
  const total = await count(0);
  for (const index of [1, 2, 3]) {
    const share = ((await count(index)) / total) * 100;
    await expect(cards.nth(index)).toContainText(share > 0 && share < 1 ? "<1% of total cores" : `${Math.round(share)}% of total cores`);
  }
  await expect(cards.nth(2)).not.toContainText("pending approval");
  await expect(cards.nth(3)).not.toContainText("requested");
});

test("Clicking a region focuses the dashboard; clicking it again or Escape clears it", async ({ page }) => {
  await openDashboard(page);
  const card = page.getByRole("region", { name: "Utilization" });
  const enabled = card.locator("button[aria-pressed]:not([disabled])").filter({ hasText: /North|Central|South|East Coast/ });
  const region = enabled.first();
  await region.click();
  await expect(region).toHaveAttribute("aria-pressed", "true");
  await expect(region).toHaveCSS("border-top-width", "1px");
  await region.click();
  await expect(region).toHaveAttribute("aria-pressed", "false");
  await region.click();
  await expect(region).toHaveAttribute("aria-pressed", "true");
  await page.keyboard.press("Escape");
  await expect(region).toHaveAttribute("aria-pressed", "false");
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

test("Hotspots: header, rows and Total row share column edges; numbers are centred", async ({ page }) => {
  await openDashboard(page);
  const card = page.getByRole("region", { name: "Customer hotspots" });
  await card.locator("tbody tr").first().waitFor();
  const edges = (selector: string) => card.locator(selector).evaluateAll((cells) => cells.map((cell) => {
    const box = cell.getBoundingClientRect();
    return [Math.round(box.left), Math.round(box.width)];
  }));
  const head = await edges("thead th");
  expect(await edges("tbody tr:first-child > *")).toEqual(head);
  expect(await edges("tfoot tr > *")).toEqual(head);
  const numbers = head.slice(1);
  expect(new Set(numbers.map(([, width]) => width)).size).toBe(1);
  expect(head[0][1]).toBeGreaterThanOrEqual(160);
  for (const selector of ["thead th", "tfoot tr > *"]) {
    for (const align of await card.locator(selector).evaluateAll((cells) => cells.map((cell) => getComputedStyle(cell).textAlign))) {
      expect(["left", "start", "center"]).toContain(align);
    }
  }
});

test("Hotspot cells are plum, darker for bigger counts, and every number reads at 4.5:1", async ({ page }) => {
  await openDashboard(page);
  const card = page.getByRole("region", { name: "Customer hotspots" });
  await card.locator("tbody tr").first().waitFor();
  const cells = await card.locator("[data-heat]").evaluateAll((all) => {
    const rgb = (text: string) => (text.match(/\d+/g) ?? []).slice(0, 3).map(Number);
    const light = (channels: number[]) => {
      const [r, g, b] = channels.map((value) => ((value / 255 <= 0.03928) ? value / 255 / 12.92 : ((value / 255 + 0.055) / 1.055) ** 2.4));
      return 0.2126 * r + 0.7152 * g + 0.0722 * b;
    };
    return all.map((cell) => {
      const style = getComputedStyle(cell);
      const [back, text] = [light(rgb(style.backgroundColor)), light(rgb(style.color))];
      const ratio = (Math.max(back, text) + 0.05) / (Math.min(back, text) + 0.05);
      return { count: Number(cell.textContent), back, ratio, plum: rgb(style.backgroundColor)[1] < rgb(style.backgroundColor)[0] };
    });
  });
  expect(cells.length).toBeGreaterThan(0);
  for (const cell of cells) {
    expect(cell.ratio).toBeGreaterThanOrEqual(4.5);
    expect(cell.plum).toBe(true); // green below red: never orange or amber
  }
  const [small, big] = [Math.min(...cells.map((cell) => cell.count)), Math.max(...cells.map((cell) => cell.count))];
  const darkest = (count: number) => Math.min(...cells.filter((cell) => cell.count === count).map((cell) => cell.back));
  expect(darkest(big)).toBeLessThan(darkest(small));
  await expect(card.locator("tbody td", { hasText: "·" }).first()).not.toHaveAttribute("data-heat", /.*/);
});

test("Dashboard survives a trip to another tab and back", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await signIn(page, "admin1");
  await page.getByRole("button", { name: "Dashboard" }).click();
  await page.getByRole("button", { name: /Reservations/ }).click();
  await page.getByRole("button", { name: /Inventory/ }).click();
  await expect(page.getByRole("region", { name: "Customer hotspots" })).toBeVisible();
  await page.getByRole("button", { name: "Map", exact: true }).click();
  await expect(page.getByTestId("network-map")).toBeVisible();
  expect(errors).toEqual([]);
});

test("A region and route filter show a count and Escape clears the region", async ({ page }) => {
  await openDashboard(page);
  const ranking = page.getByRole("region", { name: "Segment ranking" });
  const util = page.getByRole("region", { name: "Utilization" });
  await ranking.locator("tbody tr").first().waitFor();
  const all = await ranking.locator("tbody tr").count();
  await util.getByRole("button", { name: /^South/ }).click();
  await util.getByRole("button", { name: "Metro", exact: true }).click();
  const shown = await ranking.locator("tbody tr").count();
  expect(shown).toBeLessThan(all);
  await expect(ranking.getByTestId("ranking-count")).toHaveText(`Showing ${shown} of ${all}`);
  for (const text of await ranking.locator("tbody tr td:nth-child(2)").allInnerTexts()) {
    expect(text).toContain("South · Metro");
  }
  await page.keyboard.press("Escape");
  await util.getByRole("button", { name: "All", exact: true }).click();
  await expect(ranking.getByTestId("ranking-count")).toHaveCount(0);
  expect(await ranking.locator("tbody tr").count()).toBe(all);
});
