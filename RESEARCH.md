# ciphercut: Research and Build Plan

**One line:** Encrypt only the first layers of a neural network, and measure how much privacy is lost and how much time is saved at every possible stopping point.

| Field | Value |
|---|---|
| Based on | `Selective Encryption for Private AI Inference — Project Explainer.md` |
| Profile (setup-toolkit) | Research / Academic, plus a CLI, so `docs/USAGE.md` applies |
| Package, CLI and repo name | `ciphercut` (free on PyPI, no GitHub repo of that name on 2026-12-24) |
| Researched | 2026-12-24 |

Labels: **[verified]** means I read the relevant part of the source. **[abstract]** means I read only the abstract. **[design]** is an untested proposal.

---

## 1. What changed from the explainer

### The threat model has to change

The explainer worries that offloading a layer *to the client in plaintext* leaks the private input. **The client owns that input.** Showing the client its own intermediate values leaks nothing private.

[Safhire](https://arxiv.org/abs/2509.01253) says the same: its server is honest-but-curious about the client's data and sees only ciphertext, while the client-side risk is the client learning the *server's model* **[verified]**. So measuring input leakage in Safhire's client-side steps would answer a question nobody has.

**Input leakage matters only when the server sees plaintext activations.** This plan is built on that case.

### Other corrections

| Explainer says | What I found | What to do |
|---|---|---|
| Nobody has measured leakage per layer | It has been measured. [SIMBA](https://www.ecva.net/papers/eccv_2024/papers_ECCV/html/9762_ECCV_2024_paper.php) (ECCV 2024) benchmarks reconstruction attacks on split inference. [Fan et al.](https://arxiv.org/abs/2605.23158) (CCS 2026) show leakage is uneven across LLM layers **[abstract or search summary]** | Claim only the *combination* with measured FHE cost |
| Choose any set of layers to encrypt | Once the server sees one plaintext activation, every later layer can be computed from it. In a plain feed-forward chain, only the **first** revealed activation counts | The problem is choosing one cut point, not a subset |
| Safhire is 1.5x to 10.5x faster | That was version 1. The current abstract says up to 7.6x over Orion and 7.4x over Concrete ML **[verified]** | Cite the current version |
| Four orders of magnitude slowdown | Correct for LLMs: [SoK 2026/935](https://eprint.iacr.org/2026/935) **[verified]** | Keep, and say it is about LLMs |
| FHE improved 10,000x in five years | I did not find a source | Drop it or source it |

## 2. The setting

- **Client** has a private image and holds the secret key.
- **Server** has a proprietary model and will not hand over its early layers. It follows the protocol but is curious.

```mermaid
sequenceDiagram
  participant C as Client
  participant S as Server
  C->>S: Encrypted input
  S->>S: Layers 1..k under FHE
  S->>C: Encrypted activation a_k
  C->>C: Decrypt
  C->>S: Plaintext a_k
  S->>S: Layers k+1..n in plaintext
  S->>C: Result
```

What leaks to the server is `a_k`. A larger `k` costs more and should leak less.

**The honest objection.** If the client may hold layers 1..k, it can run them itself in plaintext and skip FHE. That is ordinary split inference: the same `a_k` leaks, at almost no cost. The encrypted prefix is justified **only** when the server refuses to share those weights. Even then the client sees `a_k` for inputs it chooses and could try to copy the prefix. Say both things openly and include split inference as a baseline.

### Closest prior work

| Work | What it does | Difference |
|---|---|---|
| [Li et al. 2026](https://arxiv.org/abs/2608.01148) (ProvSec 2026) | Device runs the plaintext prefix, then FHE for the rest. Picks split points by latency | The opposite order, and the server never sees plaintext, so there is no leakage to trade |
| [CURE](https://arxiv.org/abs/2407.08977) | Estimates the best client/server split for encrypted split *learning* | Optimises time, memory and compute, not input leakage |
| SIMBA | Attacks, defences and metrics for split inference | No measured cost for an encrypted prefix |

I found no paper that puts measured FHE cost and measured leakage on the same curve for an encrypted-prefix cut. Repeat the search in Phase 0.

### Research questions

1. **RQ1:** How does the best attack's reconstruction quality change with the cut point?
2. **RQ2:** What does each extra encrypted layer cost in time, memory and ciphertext size?
3. **RQ3:** Given a leakage limit, which cut is cheapest, and how much does it save over full encryption?
4. **RQ4:** Does shrinking or adding noise to `a_k` allow an earlier, cheaper cut at the same accuracy?

The rule is simple: `k*(limit) = the smallest k whose worst measured leakage stays under the limit`. The contribution is the measurement. The optimisation is trivial and should not be oversold.

## 3. Measuring leakage

Use several attacks and report the **worst case** per cut:

1. A decoder network trained on `(a_k, input)` pairs from public data.
2. Optimisation-based inversion. The server knows its own weights, so this attacker is realistic.
3. Attribute inference: can the class, or another property, be read from `a_k`?

Metrics: SSIM, PSNR and attribute accuracy, always beside a baseline such as the average image.

**An attack that fails does not prove privacy.** It only shows that *this* attack failed. Results are lower bounds on leakage. Call the output "measured leakage under these attacks" and never "safe".

Processing cannot add information, so true leakage does not grow with depth in a plain chain. If a measured curve goes *up*, the attack at the earlier layer was too weak; improve it. Skip connections break this argument, so the main model has none.

## 4. Measuring cost

Per layer: latency, peak memory, ciphertext count and size, multiplicative depth used, whether bootstrapping is needed, and numerical error against plaintext. Report setup and key generation separately. Include the network cost of the extra round trip.

Always check that encrypted and plaintext activations agree within a tolerance before timing anything.

## 5. Tech stack

| Part | Choice | Notes |
|---|---|---|
| FHE | `openfhe` 1.6.2.0.24.4 (CKKS) | Wheels for CPython 3.10 to 3.13 on Linux x86-64; the release says it **requires Ubuntu 24.04**. No Windows wheel |
| Where it runs | WSL Ubuntu 24.04 with Python 3.12.3 | Both already present, and the glibc version (2.39) matches the wheel |
| Fallback FHE | `tenseal` 0.3.18 | Has Windows wheels |
| Machine learning | PyTorch, CPU build | No NVIDIA GPU here |
| Attack reference | [SIMBA code](https://github.com/aidecentralized/InferenceBenchmark) (Apache-2.0) | Last pushed March 2024; use for reference |
| Quality | `pytest`, `ruff`, `mypy`, `uv` | Toolkit CI. Small FHE smoke test only |

**Hardware limits.** 15 GB RAM, and WSL currently sees about 7 GB and 8 threads. Bootstrapping keys may not fit. Choose cuts and activation degrees that avoid bootstrapping, and treat it as optional. D: had about 13 GB free, so keep the environment, data and checkpoints inside WSL, on C:.

Never lower the security level to make a run fit. Use 128-bit parameters and let the library reject anything weaker.

## 6. Scope

One small CNN with no skip connections and polynomial activations, one library, one dataset. **CIFAR-10** is the main dataset, since Li et al. also report on it. MNIST is allowed only as a smoke test. About five candidate cuts.

For scale, Li et al. report about 1,033 s per CIFAR-10 sample, amortised, for their setup **[abstract]**. This model must be much smaller. Do not promise timings before Phase 1 has measured them.

## 7. Phases

| Phase | Output | Exit check |
|---|---|---|
| 0 | Prior-art check; OpenFHE runs in WSL | One encrypted dot product matches plaintext |
| 1 | Microbenchmarks: one convolution, one activation, one dense layer | Predicted full-run time and memory written down. **Go or no-go** |
| 2 | Trained model, accuracy with polynomial activations | Accuracy gap against ReLU reported |
| 3 | Attacks at every cut, in plaintext | Leakage curve with baselines |
| 4 | Encrypted prefix at every cut | Encrypted matches plaintext; cost curve |
| 5 | Combined curve, RQ4, docs, paper draft | Figures regenerate from saved results |

Phase 3 needs no FHE. If Phase 4 fails, the leakage study still stands, though it would be close to a replication of SIMBA.

**No-go rule for Phase 1:** if the predicted time for the smallest useful experiment is more than a night of compute, shrink the input or channel count before continuing.

## 8. Risks

| Risk | Response |
|---|---|
| Novelty is modest | The encrypted-prefix cost and leakage curve is the claim. Do not claim more |
| Reviewers ask why the client does not run the prefix | Section 2 answers it, with split inference as a baseline |
| CKKS parameters are easy to get wrong | Microbenchmarks first, an accuracy check at every step |
| Weak attacks make cuts look safe | Several attacks, worst case, lower-bound wording |

Of the four projects, this is the slowest to experiment on and carries the most risk. Build it last.

## 9. Publishing

arXiv or IACR ePrint preprint, then a privacy or applied-cryptography workshop. I did not verify upcoming deadlines.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
