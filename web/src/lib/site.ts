export const SITE_NAME = "ciphercut";
export const SITE_URL = (
  process.env.NEXT_PUBLIC_APP_URL || "https://ciphercut.tanisheesh.in"
).replace(/\/$/, "");
export const REPO_URL = "https://github.com/tanisheesh/ciphercut";
export const TAGLINE = "What does a partly encrypted neural network give away?";
export const DESCRIPTION =
  "ciphercut encrypts only the first layers of a neural network, then measures how well a server can rebuild the photo and how long the encryption takes.";
export const CONTACT_EMAIL = "hi@tanisheesh.in";
export const LAST_UPDATED = "2026-12-26";

export function docUrl(path: string): string {
  return `${REPO_URL}/blob/main/${path}`;
}
