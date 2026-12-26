# Engineering Decisions — ciphercut

Choices made while building the project, with the reason and what would change them. Measured numbers are in
[RESULTS.md](RESULTS.md).

---

## ADR-01 — Measure leakage to the server, not to the client

**Context:** The original explainer measured what the client learns from offloaded layers.

| Option | Verdict |
|---|---|
| **Server sees the decrypted `a_k`** | **Chosen.** The image belongs to the client, so this is the only input leak |
| Client sees intermediate values | Rejected. It is the client's own data |

**Tradeoff accepted:** The setting needs a server that will not share its early layers. Otherwise plain split
inference gives the same leak for almost no cost.

**Reversal trigger:** None for this study. Model leakage to the client is a separate question.

---

## ADR-02 — Continue after finding C2PI

**Context:** The Phase 0 search found [C2PI](https://arxiv.org/abs/2304.13266), which already picks a
boundary between encrypted and clear layers with an inversion attack and reports the speedup. `RESEARCH.md`
did not mention it.

| Option | Verdict |
|---|---|
| **Keep the study, credit C2PI, claim only the measurement** | **Chosen.** Per-cut CKKS cost, flooding cost and attribute inference are still useful to report |
| Claim the encrypted-prefix idea | Rejected. It would be false |
| Stop | Rejected. The plan already called the novelty modest |

**Reversal trigger:** A paper that reports CKKS cost and leakage at every cut. Then this becomes a replication.

---

## ADR-03 — Square activation with a positive gain

| Option | Levels per block | Verdict |
|---|---|---|
| **`a(x + b)^2 + c`, `a > 0`** | 2 | **Chosen.** The gain and shift fold into the convolution |
| General quadratic | 2 to 3 | Rejected. The sign of `a` needs another multiplication or a mask |
| High-degree ReLU approximation | more | Rejected. It needs a larger ring or bootstrapping |

**Tradeoff accepted:** Accuracy differs from ReLU. The report shows by how much.

---

## ADR-04 — One ciphertext, generic diagonals

**Context:** Convolutions, strides and dense layers all need packing.

| Option | Verdict |
|---|---|
| **Turn every layer into slot diagonals and use baby-step giant-step** | **Chosen.** One tested code path for every layer. Strides need no extra level |
| Hand-written rotation schedule per layer | Rejected. Faster in places, easier to get wrong |

**Tradeoff accepted:** Not the fastest known packing, so the times are not a lower bound on CKKS cost.

---

## ADR-05 — Noise flooding whenever the client returns a decrypted value

| Option | Verdict |
|---|---|
| **OpenFHE's flooding mode, estimate padded by 10 bits** | **Chosen.** The server receives approximate decryptions, which plain CKKS does not protect |
| Plain decryption | Kept only as a second timing, to show what flooding costs |
| Our own rounding or noise | Rejected. That would be home-made cryptography |

**Tradeoff accepted:** 59-bit primes and more expensive parameters. OpenFHE fixes 30-bit statistical security
for this mode.

**Bug found on the way:** in this mode a value of 40 decrypted to 38, because the last modulus has about one
bit of headroom. The last block now scales its output to at most 1/16 on calibration images.

---

## ADR-06 — Pick the key-switching digits by ring size

**Context:** More digits need a smaller auxiliary modulus, which can halve the ring. Fewer digits give smaller
keys and faster rotations.

**Decision:** Try every valid count, keep the smallest secure ring, then the fewest digits. OpenFHE still
decides the ring for 128-bit security.

**Tradeoff accepted:** This is a rule, not a search over measured times. At some depths another choice could
be faster.

---

## ADR-07 — The attacker trains on the model's own training data

**Decision:** Decoders and probes use the 45,000 training images. The server owns that data, so this is the
stronger and more realistic attacker. Test images only score the attacks.

**Tradeoff accepted:** Activations of training images may differ slightly from those of new images. This can
only make the attack look weaker.

---

## ADR-08 — The worst case includes deeper cuts

**Decision:** Leakage at cut k is the best attack at cut k or any later one, because the server can compute
later activations itself. The raw per-attack numbers are reported too, so an attack that improves with depth
stays visible.

---

## ADR-09 — The website only shows saved results

From cut 4 on, one encrypted image takes 5 to 11 seconds and 2 to 4 GiB of memory, which does not fit a small web
function. The website in `web/` therefore shows measured numbers and saved reconstructions, and runs no attack or
encryption. It never takes uploads. Reconsider this if every cut runs in under a second with less than 1 GiB. CI runs on `ubuntu-24.04` instead of `ubuntu-latest`, because the OpenFHE wheel needs
glibc 2.39.

---

## ADR-10 — Scale activations by quartiles in the attacks

**Context:** Square activations give a few images values hundreds of deviations from the rest. A decoder that
starts with batch norm learns a distorted variance from them, and at cut 5 it scored below the average image.

**Decision:** Decoders and probes scale each channel by its median and quartiles, then clip at 10 deviations.
The report names any attack that scores below the average image.

**Alternatives:** A wider clip (30 deviations) and an `asinh` scale did equally well on validation images.
Clipping at 10 is the simplest to explain. [PROTOCOL.md](PROTOCOL.md) has the numbers and the effect on the
earlier runs.

**Revisit when:** the network uses an activation with bounded output.

---

## Deferred

| Item | Why | When to add it |
|---|---|---|
| Bootstrapping | The whole network fits without it | A deeper network |
| Several training seeds | CPU time | Before a paper submission |
| Other datasets and networks | One model, one dataset by design | A follow-up study |
| Model extraction by the client | A different threat | If the prefix is to be sold as protecting weights |

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
