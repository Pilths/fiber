import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

test.use({ viewport: { width: 1440, height: 900 } });

test("Dashboard shows a card per region with Available percentage and loss per km", async ({ page }) => {
  await signIn(page);
  await page.getByRole("button", { name: "Dashboard" }).click();
  for (const region of ["North", "Central", "South", "East Coast"]) {
    const card = page.getByRole("region", { name: region });
    await expect(card).toBeVisible();
    await expect(card.getByText(/^\d+%$/)).toBeVisible();
    await expect(card.getByText("Available", { exact: true }).first()).toBeVisible();
    await expect(card.getByText("Measured loss per km")).toBeVisible();
    await expect(card.getByText(/ dB\/km$|^-$/)).toBeVisible();
    // Status is a plain coloured dot plus the word: all four words, no striped core-cell classes.
    for (const word of ["Available", "Requested", "Reserved", "In service"]) {
      await expect(card.locator("li", { hasText: word }).locator("span[aria-hidden=true]")).toHaveCount(1);
    }
    await expect(card.locator("[class*=core-]")).toHaveCount(0);
  }
  await expect(page.getByRole("button", { name: "Capacity" })).toHaveCount(0);
});

test("Utilisation card switches between route type donuts and the segment ranking", async ({ page }) => {
  await signIn(page);
  await page.getByRole("button", { name: "Dashboard" }).click();
  const card = page.getByRole("region", { name: "Utilisation" });
  for (const type of ["Trunk", "Metro", "DC-DC", "DC-TOC"]) {
    await expect(card.getByRole("heading", { name: type })).toBeVisible();
    await expect(card.getByRole("img", { name: new RegExp(`^${type}: \\d+(\\.\\d+)?% used`) })).toBeVisible();
  }
  await card.getByRole("button", { name: "Segment" }).click();
  const percents = await card.getByRole("listitem").locator("span.text-right").allTextContents();
  const values = percents.map((text) => Number.parseInt(text, 10));
  expect(values.length).toBeGreaterThan(0);
  expect(values).toEqual([...values].sort((a, b) => b - a));
});

test("Customer hotspots lists customers by region with totals", async ({ page }) => {
  await signIn(page);
  await page.getByRole("button", { name: "Dashboard" }).click();
  const card = page.getByRole("region", { name: "Customer hotspots" });
  for (const column of ["Customer", "North", "Central", "South", "East Coast", "Total"]) {
    await expect(card.getByRole("columnheader", { name: column })).toBeVisible();
  }
  await card.locator("[aria-describedby=hotspot-total-tip]").focus();
  await expect(card.getByRole("tooltip")).toHaveText("Cores counted per segment");
  await page.keyboard.press("Escape");
  await expect(card.getByRole("tooltip")).toBeHidden();
  const totals = await card.locator("tbody tr td:last-child").allTextContents();
  const sum = totals.reduce((all, text) => all + Number.parseInt(text, 10), 0);
  expect(totals.length).toBeGreaterThan(0);
  await expect(card.locator("tfoot td:last-child")).toHaveText(String(sum));
});

test("Region cards stay on one row at 1280 px", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await signIn(page);
  await page.getByRole("button", { name: "Dashboard" }).click();
  const tops = new Set<number>();
  for (const region of ["North", "Central", "South", "East Coast"]) {
    const card = page.getByRole("region", { name: region });
    tops.add(Math.round((await card.boundingBox())!.y));
    const number = await card.getByText(/^\d+%$/).boundingBox();
    expect(number!.height).toBeLessThan(56); // one line of 48px, not wrapped
    const label = await card.getByText("Available", { exact: true }).first().boundingBox();
    expect(Math.abs(label!.y - number!.y)).toBeLessThan(56);
  }
  expect(tops.size).toBe(1);
});
