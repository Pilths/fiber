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
  }
  await expect(page.getByRole("button", { name: "Capacity" })).toHaveCount(0);
});
