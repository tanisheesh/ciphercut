import { expect, test } from "@playwright/test";

test("choosing a cut shows its photos and numbers", async ({ page }) => {
  await page.goto("/");
  const main = page.locator("main");
  await expect(page.getByRole("radio", { name: "3" })).toBeChecked();
  await expect(main).toContainText("Similarity to the real photo: 0.984");

  await page.getByText("5", { exact: true }).click();
  await expect(main).toContainText("Similarity to the real photo: 0.553");
  const rebuilt = page.getByRole("img", {
    name: /rebuilt by the attack from the output of block 5/,
  });
  await expect(rebuilt).toHaveJSProperty("complete", true);
  await expect(rebuilt).toHaveJSProperty("naturalWidth", 192);
});

test("full encryption shows no photos", async ({ page }) => {
  await page.goto("/");
  await page.getByText("All", { exact: true }).click();
  await expect(page.getByText("Nothing to attack")).toBeVisible();
  await expect(page.getByRole("img", { name: /rebuilt by the attack/ })).toHaveCount(0);
});

test("the cut can be changed with the keyboard", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("radio", { name: "3" }).focus();
  await page.keyboard.press("ArrowRight");
  await expect(page.getByRole("radio", { name: "4" })).toBeChecked();
  await expect(page.locator("main")).toContainText("Similarity to the real photo: 0.895");
});
