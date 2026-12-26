# Contributing to ciphercut

Thanks for helping improve **ciphercut**! Bug reports, focused fixes, tests, stronger attacks, and documentation updates are always welcome.

> [!IMPORTANT]
> Before writing code, read [`AGENTS.md`](AGENTS.md) for this repo's exact code style, honesty, security, and testing rules, and [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) to see where modules live.
> For security issues, **do not** open a public issue — report privately via [`SECURITY.md`](SECURITY.md).

---

## Before You Start

- **Found a bug?** Search existing issues first, then open a [bug report](../../issues/new?template=bug_report.yml).
- **Proposing a feature or refactor?** Open a [feature request](../../issues/new?template=feature_request.yml) first so we align on scope and architecture before you invest time.
- **Small fixes** (typos, docs, broken links, isolated bugs with a regression test) can go straight to a pull request.
- Participation is governed by the [Code of Conduct](CODE_OF_CONDUCT.md).

---

## Local Development

Full environment setup, env vars, and troubleshooting live in [`docs/SETUP.md`](docs/SETUP.md). Quick summary:

```bash
git clone https://github.com/<your-username>/ciphercut   # your fork
cd ciphercut
uv sync                      # Linux x86-64 or WSL, Python 3.12
uv run ciphercut --help
```

---

## Development Workflow

1. **Create a focused branch** from `main` (one logical change per PR):

   | Branch prefix | Use for |
   |---|---|
   | `feat/` | New feature (e.g. `feat/stronger-decoder`) |
   | `fix/` | Bug fix (e.g. `fix/rotation-key-levels`) |
   | `docs/` | Documentation updates |
   | `refactor/` | Internal cleanup without behavior change |
   | `test/` | Test coverage additions |
   | `chore/` | Tooling, CI, config, dependencies |

2. **Follow repo conventions** in [`AGENTS.md`](AGENTS.md) — keep files under 300 lines, validate inputs at boundaries, avoid dead code, and include tests covering happy paths + edge cases.
3. **Run all local checks** before pushing:

   ```bash
   uv run ruff format --check . && uv run ruff check . && uv run mypy && uv run pytest
   ```

   For changes in `web/`, run this in that folder:

   ```bash
   pnpm lint && pnpm format:check && pnpm typecheck && pnpm build && pnpm test && pnpm test:e2e
   ```

4. **Open a pull request** targeting `main`:
   - Use the commit format for the PR title too, because the squash merge turns it into the commit on `main` (e.g. `✨ attacks: add a diffusion prior`).
   - Fill out the PR template explaining **what** changed, **why**, and **how** it was verified.
   - Update docs, saved results and figures in the **same PR** when behavior changes.

---

## Automated PR Gates

Every pull request runs automated checks before it can be squash-merged into `main`:

| Check | What it enforces |
|---|---|
| **CI** | For the tool: linting, typechecking, a compile check, and tests with small OpenFHE runs. For the website: linting, formatting, typechecking, build, unit and browser tests |
| **CodeQL** | Static security analysis across application code |
| **Secret Scan** | Gitleaks check blocking committed tokens or credentials |
| **Dependency Review** | Blocks new high/critical CVEs and incompatible licenses |
| **Automated Review** | CodeRabbit checks adherence to `AGENTS.md`, maintainability, and edge cases |

> [!TIP]
> Never bypass failing checks by deleting tests, skipping suites, or adding lint or type suppressions. If an unrelated test fails, call it out explicitly in the PR description.

---

## AI-Assisted Contributions

Using AI coding assistants is fine, provided the contributor takes full ownership of the submission:

- You must understand every line in the diff and run the full local verification suite yourself.
- Submissions must follow [`AGENTS.md`](AGENTS.md) — no drive-by AI-generated bloat, hallucinated APIs, fake metrics, or unverified refactors.
- Disclose significant AI assistance in the PR description if applicable.

---

## Commit Messages

Commits follow an emoji-prefixed format:

```text
<emoji> [#issue] [scope:] <message in present tense, lowercase>
```

| Emoji | Type | Example |
|---|---|---|
| ✨ | New feature | `✨ #12 add a new attack` |
| 🐛 | Bug fix | `🐛 ckks: fix key level for shared rotations` |
| 🎊 | Improvement | `🎊 use fewer rotations for dense layers` |
| ♻️ | Refactor | `♻️ extract scoring into its own module` |
| 📚 | Docs | `📚 explain the tolerance check` |
| 🧪 | Tests | `🧪 cover empty linear maps` |
| 🔨 | Chore / config | `🔨 update ci workflow config` |
| 👆 | Dependency update | `👆 upgrade torch` |
| 🔒 | Security | `🔒 raise the noise-flooding margin` |
| 💀 | Code deletion | `💀 remove unused packing code` |

Breaking changes add `🚨 BREAKING CHANGE: <what breaks>` in the commit body.

---

## Pull Request Checklist

- [ ] Branch is up to date with `main`
- [ ] Lint, format, typecheck, and tests pass locally
- [ ] New logic/bugfixes include corresponding unit, integration, or regression tests
- [ ] Changes follow [`AGENTS.md`](AGENTS.md) (file structure, security, honesty, and website rules)
- [ ] Docs, saved results, and `CHANGELOG.md` updated where relevant
- [ ] PR title follows the commit format and the description explains **what** and **why**

PRs are reviewed promptly. Feedback is always about the code, never the person.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
