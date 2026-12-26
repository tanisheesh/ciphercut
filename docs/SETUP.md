# Local Setup — ciphercut

This guide covers installing ciphercut, running the checks, and fixing common problems. For the commands
themselves, see [USAGE.md](USAGE.md).

---

## Prerequisites

- Linux x86-64 with glibc 2.39 or newer. Ubuntu 24.04 works, also under WSL 2. OpenFHE 1.6.2 has **no
  Windows or macOS wheel**.
- Python 3.12 and [`uv`](https://docs.astral.sh/uv/).
- For the full study: about 8 GB of memory and 3 GB of disk. No GPU is used.

---

## 1. Clone & Install

```bash
git clone https://github.com/tanisheesh/ciphercut
cd ciphercut
uv sync
```

On WSL, keep the environment on the Linux file system. It is much faster than `/mnt/c` or `/mnt/d`:

```bash
export UV_PROJECT_ENVIRONMENT=~/ciphercut/venv
export UV_LINK_MODE=copy
```

---

## 2. Environment Variables

No key or secret is needed. There is one optional variable:

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `CIPHERCUT_HOME` | No | `~/ciphercut` | Folder for CIFAR-10, checkpoints and galleries |

The program reads the process environment. It does not load `.env` files.

---

## 3. Data

`ciphercut train` downloads CIFAR-10 (170 MB) from the University of Toronto on first use. The checks and
`ciphercut choose` need no download.

---

## 4. Checks

These are the same checks as CI:

```bash
uv run ruff check .
uv run mypy
uv run python -m compileall -q src tests
uv run pytest            # everything, including small OpenFHE runs
uv run pytest -m fhe     # only the OpenFHE smoke tests
```

For the website you need Node.js 24 and [pnpm](https://pnpm.io). It also runs on Windows and macOS. In `web/`:

```bash
pnpm install
pnpm exec playwright install chromium   # once, for the browser tests
pnpm lint && pnpm format:check && pnpm typecheck
pnpm build && pnpm test && pnpm test:e2e
```

`pnpm dev` starts it at `http://localhost:3000`. Two optional variables are explained in `web/.env.example`. After
`ciphercut report` has changed the results, update the website's copy from the root of the repository:

```bash
uv run python web/scripts/export_data.py
```

---

## 5. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `No solution found` or no matching `openfhe` wheel | Windows, macOS, or an older glibc | Use Ubuntu 24.04 or WSL 2 with it |
| `no checkpoint at ...; run 'ciphercut train' first` | The model is not trained on this machine | `uv run ciphercut train` |
| `... needs about N MiB plus a 600 MiB reserve` | The memory guard stopped before running out | Close other programs, use a smaller cut, or raise the WSL memory limit |
| `no saved cost for cut N` | `choose` or `report` ran before that measurement | `uv run ciphercut cost --cut N` or `uv run ciphercut experiment` |
| `relative error ... exceeds the tolerance` | Encrypted and plaintext results disagree | Do not trust the timing. Check the parameters in `ckks.py` |
| Timings vary a lot between runs | Other programs use the CPU | Compare `cpu_busy_percent_before` in the saved JSON files |
| Files on `/mnt/d` are slow | WSL's bridge to Windows drives | Move the environment to the Linux home folder, as above |

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
