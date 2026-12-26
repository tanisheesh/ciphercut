# ciphercut — Agent Development Guidelines

Follow these rules on every file you create or modify in **ciphercut**.

---

## 1. File Organization & Architecture

- **File naming:** `snake_case` for modules, functions and variables, `PascalCase` for classes.
- **File size limit:** under 300 lines. Split into cohesive modules before that.
- **Layers, lowest first.** A module may import from the ones above it in this list, never below:
  - `config`, `guard`, `metrics`, `packing`, `results`: no model or encryption knowledge.
  - `data`, `model`, `training`, `folding`, `ckks`, `prefix`: the network and its encrypted form.
  - `attacks/`, `leakage`, `defences`, `cost`, `reach`, `microbench`: one measurement each.
  - `study`, `choose`, `summary`, `tables`, `figures`, `report`, `cli`: orchestration and output.
- **Website:** `web/` is a Next.js app. The tool never depends on it.
- **OpenFHE is imported only in `ckks.py`** (and in tests). Do not write cryptography here.

---

## 2. Research Rules

- **128-bit security always.** Never set a ring dimension by hand or relax the security level.
- **Noise flooding stays on** whenever a decrypted value goes back to the server.
- **Test images only score attacks.** They never train, tune or calibrate anything.
- **Every number in the docs comes from `results/`** through `ciphercut report`. Never type one by hand
  into `docs/RESULTS.md`.
- **Wording:** "measured leakage under these attacks". Never "safe", "private" or "secure" for a cut.
- **Protocol first:** metrics, thresholds and exclusions live in `docs/PROTOCOL.md`. If one changes, add a
  dated entry saying why.
- **Report failures.** Do not drop a run, image or cut because it looks bad.

---

## 3. Code Style & Strictness

- Typed code, `mypy --strict` clean, `ruff` clean, 100-column lines.
- No dead code, commented-out blocks or stray `print`. Only the CLI and progress lines in `study.py` and
  `training.py` print.
- Raise descriptive errors in helpers. Catch them only in `cli.main`.
- Comments explain why, not what.
- Load checkpoints with `weights_only=True`.

---

## 4. Testing & Verification

- New helpers need a normal case and at least two failure or edge cases.
- Bug fixes need a regression test.
- Tests must not download data or need checkpoints. FHE tests use the tiny network in `tests/conftest.py`.
- Never delete, skip or weaken a test to get a pass.

### Verification Commands (Run Before Finishing)

```bash
uv run ruff format --check .
uv run ruff check .
uv run mypy
uv run python -m compileall -q src tests
uv run pytest
```

If the `coderabbit` CLI is installed: `coderabbit review --agent --uncommitted`.

---

## 5. Website Rules (`web/`)

- Use **pnpm**, never npm, yarn or bun. Pin exact versions.
- App Router only. Server components by default, `"use client"` only for state or browser APIs. Files are
  `kebab-case`, exports are named, except where Next.js needs a default export.
- No `any`, `@ts-ignore`, `@ts-expect-error` or `@ts-nocheck`. Use `===`, and `async/await` instead of `.then()`.
- `components/ui/` holds plain primitives, `components/features/` composes them. Anything used twice becomes one.
- **Routes:** a new or changed route is also described in `api/openapi.json`. `/api/health` stays uncached and never
  shows secrets. No secret gets a `NEXT_PUBLIC_` name, and new variables go into `.env.example` without a value.
- **States:** a view that loads data handles loading, empty, error and populated.
- **Colours** come from the variables in `web/src/app/globals.css`: neutral surfaces and one accent. No gradients,
  glows, glass effects or decorative cards.
- **Numbers** come from `web/src/data/results.json`, which `web/scripts/export_data.py` writes. Never edit that file
  or the pictures in `web/public/rebuilt/` by hand.
- Every page needs one `h1`, its own title (under 60 characters), a description (150 to 160) and a canonical address.
  A new page also goes into `sitemap.ts` and `llms.txt`.
- Works at 375 px and 1280 px, in light and dark mode, with the keyboard, and with no accessibility violations.

For changes in `web/`, run these in that folder:

```bash
pnpm lint && pnpm format:check && pnpm typecheck && pnpm build && pnpm test && pnpm test:e2e
```

---

## 6. Git & Commit Rules

- **Atomic commits:** `<emoji> [#issue] [scope:] <present tense lowercase message>` (see `CONTRIBUTING.md`).
- **PRs:** titles follow the commit format. Include docs, results and tests in the same PR.
- **Safety:** never force-push or run `git reset --hard` on `main`. Record the commit and reason of a website
  rollback in a commit or PR.
- Never commit data, checkpoints, `.env` files or keys.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
