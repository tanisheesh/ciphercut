export const SITE_NAME = "ciphercut";
export const SITE_URL = (
  process.env.NEXT_PUBLIC_APP_URL || "https://ciphercut.tanisheesh.in"
).replace(/\/$/, "");
export const REPO_URL = "https://github.com/tanisheesh/ciphercut";
export const RELEASE_VERSION = "0.1.0";
export const RELEASE_URL = `${REPO_URL}/releases/tag/v${RELEASE_VERSION}`;
export const RELEASE_ZIP_URL = `${REPO_URL}/archive/refs/tags/v${RELEASE_VERSION}.zip`;
export const TAGLINE = "What does a partly encrypted neural network give away?";
export const DESCRIPTION =
  "ciphercut encrypts only the first layers of a neural network, then measures how well a server can rebuild the photo and how long the encryption takes.";
export const CONTACT_EMAIL = "hi@tanisheesh.in";
export const LAST_UPDATED = "2026-12-27";

export function docUrl(path: string): string {
  return `${REPO_URL}/blob/main/${path}`;
}
