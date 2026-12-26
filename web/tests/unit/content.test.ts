import { existsSync, readFileSync, statSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import { ENCRYPTION_FACTOR, LIMITS, NOISE, OPTIONS, SPEEDUP } from "@/data/content";
import { POSTS, VIDEO } from "@/data/launch";
import { PAPER } from "@/data/paper";
import { formatSeconds, formatSsim } from "@/lib/format";
import { RELEASE_VERSION } from "@/lib/site";

const read = (path: string) =>
  readFileSync(resolve(process.cwd(), "..", path), "utf8").replaceAll("\r\n", "\n");

const resultsDoc = read("docs/RESULTS.md");

function comparisonRow(option: string): string[] {
  const row = resultsDoc.split("\n").find((line) => line.startsWith(`| ${option} |`)) ?? "";
  return row.split("|").map((cell) => cell.trim());
}

describe("the numbers on the page", () => {
  it.each(OPTIONS)("match docs/RESULTS.md for $blocks", ({ id, ssim, seconds }) => {
    const name = id === "all" ? "Full encryption (measured)" : `Encrypted prefix, cut ${id}`;
    const [, , , time, worst] = comparisonRow(name);
    expect(time).toBe(formatSeconds(seconds));
    expect(worst).toBe(ssim === null ? "none revealed" : formatSsim(ssim));
  });

  it("match the saving within each round", () => {
    const section = resultsDoc.split("Within each round")[1] ?? "";
    const row = section.split("\n").find((line) => line.startsWith("| 5 |")) ?? "";
    const rounds = [...(row.split("|")[3] ?? "").matchAll(/([\d.]+)x/g)].map((m) => Number(m[1]));
    expect(rounds).toHaveLength(3);
    expect(Number(SPEEDUP.lowest)).toBeCloseTo(Math.min(...rounds), 1);
    expect(Number(SPEEDUP.highest)).toBeCloseTo(Math.max(...rounds), 1);
  });

  it("match the full-budget check of the noise defence", () => {
    const row = resultsDoc.split("\n").find((line) => /^\| 4 \| noise_0.5 \| 0/.test(line)) ?? "";
    expect(row).toContain(`| ${NOISE.ssim} [`);
    expect(row).toContain(`| ${NOISE.ssimWithout} [`);
  });

  it("match the paper draft", () => {
    expect(read("docs/paper/draft.md")).toContain(`about ${ENCRYPTION_FACTOR},000 times`);
    expect(LIMITS.join(" ")).toContain("82.05%");
  });
});

it("has a picture for every cut", () => {
  for (const { id, picture } of OPTIONS) {
    if (id === "all") expect(picture).toBeNull();
    else expect(existsSync(resolve(process.cwd(), `public${picture}`))).toBe(true);
  }
});

it("has a video under 5 MB, and the README links the same video and posts", () => {
  const size = statSync(resolve(process.cwd(), `public${VIDEO.src}`)).size;
  expect(size).toBeLessThan(5 * 1024 * 1024);
  const readme = read("README.md");
  expect(readme).toContain(`web/public${VIDEO.poster}`);
  for (const { href } of POSTS) expect(readme).toContain(`<a href="${href}">`);
});

it("offers the version that the tool, the citation and the changelog name", () => {
  expect(read("pyproject.toml")).toContain(`\nversion = "${RELEASE_VERSION}"\n`);
  expect(read("CITATION.cff")).toContain(`\nversion: "${RELEASE_VERSION}"\n`);
  expect(read("CHANGELOG.md")).toContain(`## [${RELEASE_VERSION}] - `);
});

it("shows the title and the abstract of the paper itself", () => {
  const draft = read("docs/paper/draft.md").replaceAll(/\s+/g, " ");
  expect(draft).toContain(`# ${PAPER.title} `);
  expect(draft).toContain(`**Abstract.** ${PAPER.abstract} `);
});
