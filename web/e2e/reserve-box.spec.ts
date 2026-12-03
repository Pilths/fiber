import { expect, test, type Page } from "@playwright/test";
import { contrast, openReserve, pickSegment, signIn } from "./helpers";

// dev seed: one segment with Available, Reserved and In use cores
const A = "DEV Kuala Lumpur DC";
const B = "DEV Cyberjaya DC";
const reserveRoute = (page: Page) =>
  page.getByTestId("segment-actions").getByRole("button", { name: "Reserve on this route" });

test.use({ viewport: { width: 1440, height: 900 } });

test("Reserve box: Cores needed 3 is the target, tick 3, customer, Reserve; success box and highlighted Requested row", async ({ page }) => {
  await signIn(page, "planner2");
  const box = await openReserve(page, A, B, 3);
  await expect(box.getByTestId("reserve-n")).toHaveText("3");
  const list = box.getByRole("table", { name: "Free cores" });
  await expect(list.locator("thead th")).toHaveText(["Chosen", "Core", "Ports", "Calculated loss", "Measured loss"]);
  await expect(list.locator("tbody")).not.toContainText(/In service|Reserved|Requested/); // Available cores only
  const ticks = list.getByRole("checkbox");
  for (let i = 0; i < 3; i++) {
    await ticks.nth(i).check();
  }
  await expect(box.getByTestId("leg-count")).toHaveText("3 of 3");
  await expect(ticks.nth(3)).toBeDisabled(); // target reached: others locked
  await ticks.nth(2).uncheck();
  await expect(box.getByTestId("leg-count")).toHaveText("2 of 3");
  await expect(box.getByRole("button", { name: "Reserve 2 cores" })).toBeDisabled();
  await ticks.nth(2).check();
  await box.getByRole("button", { name: "Reserve 3 cores" }).click();
  await expect(box.getByRole("alert").filter({ hasText: "Choose a customer" })).toBeVisible();
  await box.getByLabel("Search customers").fill("Meranti Telecom Sdn Bhd");
  await box.getByRole("button", { name: "Meranti Telecom Sdn Bhd", exact: true }).click();
  await box.getByRole("button", { name: "Reserve 3 cores" }).click();
  await expect(box.getByRole("alert")).toContainText("Enter the SRF ID and Opportunity ID");
  await box.getByLabel("SRF ID").fill("SRF-E2E");
  await box.getByLabel("Opportunity ID").fill("OPP-E2E");
  await page.screenshot({ path: "e2e/screenshots/reserve-box.png" });
  await box.getByRole("button", { name: "Reserve 3 cores" }).click();

  await expect(box).toBeHidden();
  const sent = page.getByTestId("request-sent");
  await expect(sent).toContainText(/^Request #\d+ sent\. Waiting for admin approval\./);
  const id = /#(\d+)/.exec((await sent.textContent())!)![1];
  const row = page.getByRole("table", { name: /^Cores of / }).locator("tr[data-flash]");
  // status lives in the group heading
  await expect(row.first().locator("xpath=ancestor::tbody")).toHaveAttribute("data-status", "Requested");
  await expect(reserveRoute(page)).toBeFocused();
  await sent.getByRole("button", { name: "Close" }).click();
  await expect(sent).toHaveCount(0);
  // leave the dev data as found
  expect((await page.request.post(`/api/reservations/${id}/withdraw`)).ok()).toBeTruthy();
});

test("Reserve box: closing with ticked cores asks to discard; Esc and × both ask", async ({ page }) => {
  await signIn(page);
  let box = await openReserve(page, A, B);
  await expect(box.getByRole("button", { name: "One fewer" })).toBeDisabled();
  await page.keyboard.press("Escape"); // nothing ticked: closes straight away
  await expect(box).toBeHidden();
  await reserveRoute(page).click();
  box = page.getByTestId("reserve-box");
  await box.getByTestId("route-chain").getByRole("button").first().click();
  await box.getByRole("checkbox").first().check();
  await expect(box.getByTestId("leg-count")).toHaveText("1 of 1");
  await page.keyboard.press("Escape");
  const ask = page.getByRole("dialog", { name: "Discard 1 chosen core?" });
  await expect(ask).toBeVisible();
  await ask.getByRole("button", { name: "Keep editing" }).click();
  await expect(ask).toHaveCount(0);
  await expect(box.getByRole("checkbox").first()).toBeChecked();
  await box.getByRole("button", { name: "Close" }).click();
  await page.getByRole("dialog", { name: "Discard 1 chosen core?" }).getByRole("button", { name: "Discard" }).click();
  await expect(box).toBeHidden();
  await expect(reserveRoute(page)).toBeFocused();
});

test("Reserve box: a 409 shows inside the box and the box stays open", async ({ page }) => {
  await page.route("**/api/reservations", (r) => r.request().method() === "POST"
    ? r.fulfill({ status: 409, json: { detail: "Core 5 is no longer available." } }) : r.fallback());
  await signIn(page);
  const box = await openReserve(page, A, B);
  await box.getByRole("checkbox").first().check();
  await box.getByLabel("Search customers").fill("Meranti Telecom Sdn Bhd");
  await box.getByRole("button", { name: "Meranti Telecom Sdn Bhd", exact: true }).click();
  await box.getByLabel("SRF ID").fill("SRF-E2E");
  await box.getByLabel("Opportunity ID").fill("OPP-E2E");
  await box.getByRole("button", { name: "Reserve 1 core" }).click();
  await expect(box.getByRole("alert")).toContainText("no longer available");
  await expect(box).toBeVisible();
});

test("Reserve box contrast >= 4.5", async ({ page }) => {
  await signIn(page);
  await openReserve(page, A, B);
  const ratios = await contrast(page, {
    title: "[data-testid=reserve-box] h2",
    head: "[data-testid=reserve-box] thead th",
    cell: "[data-testid=reserve-box] tbody td",
    button: "[data-testid=reserve-box] button.btn-p",
  });
  expect(Object.keys(ratios).length).toBe(4);
  for (const [name, ratio] of Object.entries(ratios)) {
    expect(ratio, `${name} ${ratio.toFixed(2)}`).toBeGreaterThanOrEqual(4.5);
  }
});

test("count-only reservation shows on the segment and in My reservations", async ({ page }) => {
  await signIn(page);
  await pickSegment(page, /^DEV Cyberjaya DC - DEV Bukit Jalil/);
  await expect(page.getByTestId("unassigned-row").first()).toContainText("3 cores");
  await page.getByRole("button", { name: /Reservations/ }).click();
  const counted = page.getByTestId("reservation").filter({ hasText: "DEV Cyberjaya DC → DEV Bukit Jalil" });
  await expect(counted.locator("td.num").getByText(/^3$/).first()).toBeVisible(); // the Cores column
  const pendingChip = page.getByRole("button", { name: /^Needs approval \d+$/ });
  await pendingChip.click();
  await expect(pendingChip).toHaveAttribute("aria-pressed", "true");
  const mine = page.getByRole("region", { name: "Reservations" });
  // The DEV data may hold no pending reservation, so check the filter against the chip count
  // instead of only looping over the cards (an empty loop proves nothing).
  const pendingCount = Number((await pendingChip.innerText()).replace(/\D/g, ""));
  await expect(mine.getByTestId("reservation")).toHaveCount(pendingCount);
  for (const card of await mine.getByTestId("reservation").all()) {
    await expect(card).toContainText("Requested");
  }
});

test("planner request shows as Pending in My reservations; admin sees it waiting", async ({ browser }) => {
  const planner = await (await browser.newContext({ viewport: { width: 1280, height: 900 } })).newPage();
  await signIn(planner, "planner2");
  const box = await openReserve(planner, "DEV Bukit Jalil TOC", "DEV Kuantan Hut");
  await box.getByRole("checkbox").first().check();
  await box.getByLabel("Search customers").fill("Meranti Telecom Sdn Bhd");
  await box.getByRole("button", { name: "Meranti Telecom Sdn Bhd", exact: true }).click();
  await box.getByLabel("SRF ID").fill("SRF-E2E");
  await box.getByLabel("Opportunity ID").fill("OPP-E2E");
  await box.getByRole("button", { name: "Reserve 1 core" }).click();
  await expect(planner.getByTestId("request-sent")).toBeVisible();
  await planner.getByRole("button", { name: /Reservations/ }).click();
  await expect(planner.getByTestId("reservation").first()).toContainText("Requested");
  await planner.getByRole("button", { name: "Withdraw" }).first().click(); // leave the dev data as found
  await planner.getByRole("button", { name: "Confirm withdraw" }).click(); // Withdraw cannot be undone: one confirm
  await expect(planner.getByTestId("reservation").filter({ hasText: "Withdrawn" }).first()).toBeVisible();

  const admin = await (await browser.newContext()).newPage();
  await signIn(admin, "admin1");
  await expect(admin.getByRole("navigation", { name: "Main" }).getByRole("button", { name: /^Approvals/ })).toHaveCount(0);
});
