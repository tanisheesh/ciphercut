# Using ciphercut

Install first: [SETUP.md](SETUP.md). Every command accepts `--results FOLDER` before the command name. The
default is `results/`, which holds the published measurements. There is no account or key.

---

## Quick example

This works on a fresh clone. It needs no download and no training, because it reads the saved results:

```bash
uv run ciphercut choose --max-leakage 0.6
uv run pytest -m fhe
```

The first command prints the cheapest cut whose measured leakage stays under the limit:

```text
cut 5: 8.67 s per image, 1.3x faster than full encryption (1.1x to 2.1x by round)
upper end of the worst attack's 95% interval: SSIM 0.565
Measured leakage under these attacks: a lower bound, not proof of privacy.
```

With `--max-leakage 0.4`, no cut qualifies and it answers with full encryption:

```text
full encryption: 11.32 s per image
No measured cut both stays under SSIM 0.4 and costs less.
Measured leakage under these attacks: a lower bound, not proof of privacy.
```

The second command runs a small network under OpenFHE and checks it against plaintext.

---

## Commands

| Command | What it does | Needs |
|---|---|---|
| `ciphercut train` | Trains the polynomial network and its ReLU twin | CIFAR-10 (downloads it) |
| `ciphercut leak --cut K` | Runs every attack on `a_K` and prints the worst case | A trained model |
| `ciphercut cost --cut K` | Runs the encrypted prefix, checks it, and prints time, memory and sizes | A trained model |
| `ciphercut choose --max-leakage X` | Prints the cheapest cut under an SSIM limit | Saved results |
| `ciphercut experiment` | Runs or resumes the whole study | A trained model |
| `ciphercut report` | Writes `docs/RESULTS.md`, the figures and `results/summary.json` | Saved results |

`K` is 1 to 5. For `cost`, 6 means full encryption.

### Options

| Option | Command | Meaning |
|---|---|---|
| `--epochs N` | `train` | Training epochs. Default 30 |
| `--quick` | `leak` | A tiny attacker for trying the command. Its numbers mean nothing |
| `--mode flooding\|standard` | `cost` | Decryption mode. Default `flooding`. Use `standard` for cut 6 |
| `--images N`, `--round N` | `cost` | Images per run, and which saved round to write |
| `--force` | `train`, `leak`, `cost` | Ignore a saved result with the same settings |
| `--docs FOLDER` | `report` | Where to write. Default `docs` |

---

## Try your own run without touching the published results

```bash
uv run ciphercut --results /tmp/mine train --epochs 2
uv run ciphercut --results /tmp/mine cost --cut 1 --images 1
uv run ciphercut --results /tmp/mine leak --cut 1 --quick
```

`train` replaces the checkpoint in `CIPHERCUT_HOME`. Set that variable to another folder to keep both.

---

## Repeat the whole study

```bash
uv run ciphercut train
uv run ciphercut experiment
uv run ciphercut report
```

`experiment` saves each unit of work as it finishes, and decoder training after each epoch. If it stops, run
it again and it continues.

---

## Reading the output

- **Leakage** is mean SSIM between the image and its reconstruction: 1 is an exact copy. `choose` compares
  the limit with the upper end of the 95% interval of the worst attack.
- It is a lower bound. A cut under the limit means that these attacks did not do better, not that the cut
  protects the image.
- **Online time** is encryption, server evaluation and decryption for one image. Key generation and weight
  encoding are printed separately.

---

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Success |
| 2 | Wrong arguments, a missing result or checkpoint, too little memory, or a failed tolerance check |

---

## Saved files

Each JSON file in `results/` has `config`, `environment` (versions, CPU, memory, load, seed, commit) and
`data`. Names are `leakage/cutK`, `cost/cutK_MODE_roundN`, `defence/cutK_NAME`, `model/NAME`,
`microbench`, `reach` and `cost/plaintext`. A defence name ending in `_full_budget` was repeated with the full
attack budget.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
