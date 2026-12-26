# ciphercut — Architecture

How the code is organised and how one encrypted inference runs. For results, see [RESULTS.md](RESULTS.md).
For the fixed metrics, see [PROTOCOL.md](PROTOCOL.md).

---

## 1. Stack

| Layer | Technology | Notes |
|---|---|---|
| Encryption | OpenFHE CKKS through `openfhe` for Python | 128-bit classical security, no bootstrapping |
| Network and attacks | PyTorch, CPU build | No GPU needed |
| Packing | NumPy | Turns layers into slot diagonals. No encryption code |
| Output | Matplotlib, Markdown, JSON | Every table is generated |
| Website | Next.js, TypeScript, Tailwind CSS | In `web/`, separate from the tool, hosted on Vercel |
| Checks | pytest, ruff, mypy, CodeQL, Gitleaks | GitHub Actions |

---

## 2. Who sees what

```mermaid
sequenceDiagram
  participant C as Client (image, secret key)
  participant S as Server (model)
  C->>S: Public and evaluation keys, once
  C->>S: Encrypted image
  S->>S: Blocks 1..k under CKKS
  S->>C: Encrypted a_k
  C->>C: Decrypt with noise flooding
  C->>S: a_k in plaintext
  S->>S: Blocks k+1..5 and the dense layer
  S->>C: Class scores
```

- The leak is what the server learns from `a_k`. The client's own view is not counted, since it owns the
  image.
- If the client could hold blocks 1 to k, it would run them itself. That is plain split inference, with the
  same leak and almost no cost. The encrypted prefix only makes sense when the server will not share them.
- The client still sees `a_k` for images it chooses, so it could try to copy the prefix. ciphercut does not
  measure or prevent that.
- Client and server run in one process here. There is no network code.

---

## 3. Modules

```mermaid
flowchart LR
  data --> training --> model
  model --> folding --> prefix
  packing --> folding
  packing --> ckks --> prefix --> cost
  model --> leakage
  attacks --> leakage
  leakage --> defences
  model --> reach --> study
  cost --> study
  leakage --> study
  defences --> study
  study --> results[(results/*.json)]
  results --> summary --> report
  summary --> choose
```

| Module | Responsibility |
|---|---|
| `packing.py` | Slot layouts, layer-to-diagonal conversion, baby-step giant-step plans |
| `ckks.py` | The only module that calls OpenFHE: parameters, keys, linear maps, squaring |
| `folding.py` | Folds batch norm and activation gains into convolutions |
| `prefix.py` | Runs one cut, times each layer, checks the tolerance |
| `attacks/` | Trained decoder, optimisation-based inversion, attribute probes, outlier-proof scaling |
| `leakage.py` | Runs the attacks at a cut and picks the worst case |
| `defences.py` | RQ4: noise and fewer channels, with a retrained attacker |
| `reach.py` | Counts test images whose released values exceed the encrypted range |
| `study.py` | Resumable units of work and their order. Decoder training also resumes after each epoch |
| `summary.py`, `tables.py`, `figures.py`, `report.py` | Saved results to documents |
| `guard.py` | Peak memory and a clean stop before memory runs out |

The website in `web/` is described in [section 9](#9-website).

---

## 4. The network

Five blocks, then a dense layer: `conv 3x3 -> batch norm -> a(x + b)^2 + c`.

| Block | Channels | Stride | Output | Values |
|---|---|---|---|---|
| input | 3 | | 32x32 | 3,072 |
| 1 | 32 | 2 | 16x16 | 8,192 |
| 2 | 32 | 1 | 16x16 | 8,192 |
| 3 | 64 | 2 | 8x8 | 4,096 |
| 4 | 64 | 1 | 8x8 | 4,096 |
| 5 | 64 | 2 | 4x4 | 1,024 |

There are no skip connections, so the first revealed activation determines every later one. That is why the
question is one cut point and not a set of layers.

---

## 5. Encrypted evaluation

1. **Packing.** One ciphertext holds a whole feature map in 8,192 slots. After a stride, the free grid
   positions hold further channels. This is the multiplexed layout of Lee et al., with the mask folded into
   the weights as in [Orion](https://arxiv.org/abs/2311.03470).
2. **Folding.** With `a > 0`, block `x -> a(BN(Wx) + b)^2 + c` equals `(W'x + b')^2 + c`. One block costs one
   plaintext multiplication and one squaring: two levels.
3. **Linear layers** are sums of rotated diagonals. Baby steps share one hoisted decomposition. The window
   is the power of two with the fewest weighted rotations.
4. **Output scaling.** The last block also multiplies by a public constant, so that the largest calibration
   value becomes 1/16. The final modulus leaves about one bit of headroom, and values beyond it would wrap.
   `reach.py` counts how many test images go that far.
5. **Parameters.** Depth is exactly what the cut needs. OpenFHE picks the ring for 128-bit security.
   ciphercut picks the smallest ring any valid digit count allows, then the fewest digits.
6. **Rotation keys** are generated at the level where they are first used, which makes them smaller.

---

## 6. Noise flooding

A CKKS decryption is slightly wrong, and the error depends on the secret key. A server that holds a
ciphertext and also receives its decryption can use that error against the key (Li and Micciancio,
[ePrint 2020/1533](https://eprint.iacr.org/2020/1533)). In this protocol the client sends exactly that value
back.

ciphercut uses OpenFHE's `NOISE_FLOODING_DECRYPT` mode. A first run on two public images, with separate keys,
measures the noise. The real run adds Gaussian noise scaled to it. OpenFHE documents the size as
`sqrt(12 q) * 2^(s/2) * t` for `q` queries, `s` bits of statistical security and estimated noise `t`. For
one key pair it fixes `s = 30` and `q = 1`. ciphercut adds 10 bits to the estimate. By that formula this is
the same as allowing about a million queries, or it covers inputs with larger noise.

Limits: the estimate comes from sample images, not a proven worst case, and 30 bits is a statistical bound,
separate from the 128-bit security of the encryption itself.

This mode forces 59-bit primes, which raises the cost. The report shows the difference. Full encryption
returns nothing to the server, so it runs without flooding, with 50-bit primes.

---

## 7. Failure behaviour

| Failure | Behaviour |
|---|---|
| Not enough memory for keys or the next layer | `InsufficientMemoryError` before allocating. 600 MiB is kept free |
| Encrypted and plaintext values differ by more than 1% of the RMS | `ToleranceError`. The run is not saved |
| Interrupted experiment | Finished files stay. A rerun skips them |
| A result with other settings | It is measured again, not reused |
| Weak parameters | OpenFHE refuses to build the context |

---

## 8. Limits of the design

| Limit | Value | What to change beyond it |
|---|---|---|
| Slots per ciphertext | 8,192 values | Several ciphertexts per feature map, or a larger ring |
| Depth | 11 levels for the whole network | Bootstrapping, which is not implemented |
| Activation | Degree 2 with positive gain | Another folding rule and more levels per block |
| Images per run | One per ciphertext | Batching would raise throughput, not lower latency |

---

## 9. Website

```mermaid
flowchart LR
  summary[(results/summary.json)] --> export[web/scripts/export_data.py]
  galleries[(galleries of the leakage runs)] --> export
  export --> data[web/src/data/results.json] --> pages[Static pages]
  export --> photos[web/public/rebuilt] --> pages
  browser[Browser] --> pages
  browser -->|status in the footer| health["/api/health"]
```

```text
web/
  scripts/               export_data.py, the only writer of the numbers and photos
  src/app/               pages and routes
  src/components/ui/     primitives without data
  src/components/features/  header, footer, cut explorer, results table, video, posts
  src/data/, src/lib/    saved numbers, texts and post links, formatting, site constants
  public/                rebuilt photos, the paper and the demo video
  tests/                 unit and browser tests
```

It shows saved results only. There is no login, form, upload or database, so nothing needs a session, a cache store or
input validation. A unit test compares its numbers with `docs/RESULTS.md`. The demo
video is served from the site itself and loads only when someone plays it.

| Route (all `GET`, public) | Answer | Caching |
|---|---|---|
| `/api/health` | `200` with `status`, `service`, `uptimeSeconds`, `timestamp`, `checks`, or `503` | None |
| `/api/openapi.json` | The OpenAPI 3.1 description, shown at `/api-docs` | 5 minutes |
| `/llms.txt`, `/robots.txt`, `/sitemap.xml` | Files for crawlers | Static |
| `/indexnow-key.txt` | The key, or `404` if none is set | 1 hour |

**Security:** the content security policy allows only the site's own files. The API Docs page also loads one script
from jsDelivr, pinned by version and hash. `HSTS`, `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy` and
`Permissions-Policy` are set as well.

**Failure:** if the health check fails or takes over 5 seconds, the footer says "System Degraded" and the page keeps
working. An error in a page shows a retry button.

**Load:** the pages are static files on a CDN, so more visitors do not reach any code of ours. Only the health check
runs as a function, once per page view.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
