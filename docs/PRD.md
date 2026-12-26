# ciphercut — Product Requirements Document

| Field | Value |
|---|---|
| **Status** | Research prototype |
| **Owner** | Tanish Poddar |
| **Live URL** | [https://ciphercut.tanisheesh.in](https://ciphercut.tanisheesh.in) |
| **One-liner** | Encrypt only the first layers of a neural network and measure, for each cut, how much input leaks and how much time encryption costs |

---

## 1. Problem

Running a whole network under homomorphic encryption hides the input but is slow. Encrypting only the first
layers is cheaper, but the server then sees an activation it can try to turn back into the image. Someone
choosing where to stop needs both numbers for the same model on the same machine.

[C2PI](https://arxiv.org/abs/2304.13266) answered this for interactive two-party protocols, with costs at its
chosen boundaries. ciphercut measures every cut for non-interactive CKKS.

| Question | Before | With ciphercut |
|---|---|---|
| What does CKKS cost at each cut of one network? | Costs at chosen boundaries, for interactive protocols | Time, memory and sizes at five cuts and for the whole network |
| What leaks at the same cuts? | C2PI uses one inversion attack to choose a boundary | The worst of several attacks, with intervals and a baseline |
| Which cut fits a leakage limit? | Train, attack and measure it yourself | One command on the saved results |
| How do I look at it? | Read tables | Choose a cut on the website and see the rebuilt photos |

---

## 2. Goals

1. Measure reconstruction and attribute leakage at five cuts, with intervals and baselines.
2. Measure encrypted time, memory, ciphertext size and error at the same cuts and for the whole network.
3. Show both on one figure, and return the cheapest cut under a leakage limit.
4. Regenerate every published number with one command from saved results.
5. Show the results on a website that passes automated accessibility checks at 375 px and 1280 px.

---

## 3. Non-goals

- **A new encryption scheme, packing method or attack.** Existing ones are used and credited.
- **A guarantee of privacy.** Attacks give lower bounds only.
- **Protecting the model from the client.** The client sees `a_k` and could try to copy the prefix.
- **Production use.** There is no network protocol, authentication or key storage.
- **Large models or bootstrapping.** One small network and one dataset by design.

---

## 4. Users

- Researchers comparing partial-encryption designs.
- Engineers who need a feel for what CKKS costs per layer on a laptop.
- Visitors of the website who want to see the tradeoff without installing anything.

---

## 5. Stories and acceptance criteria

**Measure one cut**
- **Given** a trained model, **when** I run `ciphercut cost --cut 2`, **then** I get time, memory, sizes and
  error, and the result is saved only if it matches plaintext within 1%.
- **Given** too little free memory, **when** I run a deep cut, **then** it stops with a clear message before
  allocating the keys.

**Pick a cut**
- **Given** the saved results, **when** I run `ciphercut choose --max-leakage 0.6`, **then** I get the cheapest
  cut whose interval stays under 0.6.
- **Given** a limit that no cut meets, **when** I run it, **then** it answers "full encryption".

**Repeat the study**
- **Given** an interrupted experiment, **when** I run `ciphercut experiment` again, **then** finished units are
  skipped.

**See the tradeoff in the browser**
- **Given** the home page, **when** I choose a cut by mouse or keyboard, **then** its rebuilt photos, similarity and
  time appear.
- **Given** "All" is chosen, **when** the page updates, **then** it says that there is nothing to attack and shows no
  photos.

---

## 6. Edge cases

| Scenario | Behaviour |
|---|---|
| Cut outside 1 to 5 (or 6 for `cost`) | Exit code 2 with the valid range |
| Leakage limit outside 0 to 1 | Exit code 2 |
| Missing checkpoint or result | Exit code 2, naming the command to run |
| Saved result made with other settings | Measured again |
| ReLU network given to the encrypted path | `TypeError`: only polynomial activations are supported |
| An attack that improves with depth | Flagged in the report |
| Unknown address on the website | A real `404` page with a way back |
| The website's health check fails or times out | The footer says "System Degraded", the page keeps working |

---

## 7. Constraints

- 128-bit classical security, checked by OpenFHE.
- A laptop with about 8 GB visible to Linux and no GPU.
- CI uses no paid service, special hardware or dataset download.
- The website collects no input, sets no cookies and shows only saved results.

### Resource budget

| Resource | Use | Source |
|---|---|---|
| Time for one image | 0.21 s at cut 1 to 11.32 s for full encryption | [RESULTS.md](RESULTS.md) |
| Peak memory | 4.0 GiB at cut 5, the highest of all | [RESULTS.md](RESULTS.md) |
| Running time of the study | About 0.9 h training, 3.9 h leakage and 8.2 h defences on the laptop used | Times saved in `results/` |
| Download | 170 MB for CIFAR-10 | [SETUP.md](SETUP.md) |
| Money | None for the tool, since everything runs on your own CPU | |

---

## 8. Success measures

| Measure | Target | Where to check |
|---|---|---|
| Encrypted against plaintext | Within 1% of the RMS on every image | [RESULTS.md](RESULTS.md), cost table |
| Coverage | Five cuts plus the whole network | [RESULTS.md](RESULTS.md) |
| Repeatable report | `ciphercut report` gives the same tables | `git diff` after running it |
| Website | No accessibility violations and no console errors in the browser tests | CI |

---

## 9. Risks

| Risk | Response |
|---|---|
| Weak attacks make a cut look good | Three attacks, worst case, lower-bound wording |
| The idea is not new | [PRIOR_ART.md](research/PRIOR_ART.md) says what already exists |
| Timing noise on a laptop | Interleaved rounds, medians and quartiles, recorded CPU load |
| Key leakage from returned decryptions | Noise flooding, with its limits stated in [ARCHITECTURE.md](ARCHITECTURE.md) |

---

## 10. Later

- Several training seeds and a second network.
- A stronger generative attacker.
- Batching several images in one ciphertext, for throughput.

The reasons are in [DECISIONS.md](DECISIONS.md).

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
