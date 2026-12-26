<p align="center">
  <img src="docs/assets/logo.svg" width="64" height="64" alt="ciphercut logo">
</p>

<h1 align="center">ciphercut</h1>

<p align="center">
  <strong>Encrypt only the first layers of a neural network, and measure what each cut leaks and costs</strong>
</p>

<p align="center">
  <a href="https://ciphercut.tanisheesh.in"><strong>Live demo</strong></a> ·
  <a href="docs/RESULTS.md">Results</a> ·
  <a href="https://ciphercut.tanisheesh.in/api-docs">API Docs</a> ·
  <a href="docs/USAGE.md">Usage</a> ·
  <a href="docs/ARCHITECTURE.md">Architecture</a> ·
  <a href="docs/SETUP.md">Setup</a> ·
  <a href="docs/DECISIONS.md">Decisions</a> ·
  <a href="https://ciphercut.tanisheesh.in/paper">Paper</a>
</p>

<p align="center">
  <a href="https://github.com/tanisheesh/ciphercut/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/tanisheesh/ciphercut/ci.yml?branch=main&style=flat-square&logo=githubactions&logoColor=white&label=CI" alt="CI"></a>
  <a href="https://github.com/tanisheesh/ciphercut/actions/workflows/codeql.yml"><img src="https://img.shields.io/github/actions/workflow/status/tanisheesh/ciphercut/codeql.yml?branch=main&style=flat-square&logo=github&logoColor=white&label=CodeQL" alt="CodeQL"></a>
  <img src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/PyTorch-EE4C2C?style=flat-square&logo=pytorch&logoColor=white" alt="PyTorch">
  <img src="https://img.shields.io/badge/OpenFHE-1F4E79?style=flat-square" alt="OpenFHE">
  <img src="https://img.shields.io/badge/NumPy-013243?style=flat-square&logo=numpy&logoColor=white" alt="NumPy">
  <img src="https://img.shields.io/badge/Next.js-000000?style=flat-square&logo=next.js&logoColor=white" alt="Next.js">
  <img src="https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white" alt="TypeScript">
  <img src="https://img.shields.io/badge/uv-DE5FE9?style=flat-square&logo=uv&logoColor=white" alt="uv">
  <a href="https://doi.org/10.5281/zenodo.25660827"><img src="https://img.shields.io/badge/Preprint-10.5281%2Fzenodo.25660827-1F6FEB?style=flat-square" alt="Preprint DOI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-GPL--3.0-0F766E?style=flat-square" alt="License"></a>
  <a href="https://github.com/sponsors/tanisheesh"><img src="https://img.shields.io/badge/Sponsor-GitHub_Sponsors-EA4AAA?style=flat-square&logo=githubsponsors&logoColor=white" alt="Sponsor"></a>
  <a href="https://buymeacoffee.com/tanisheesh"><img src="https://img.shields.io/badge/Buy_Me_a_Coffee-FFDD00?style=flat-square&logo=buymeacoffee&logoColor=black" alt="Buy Me a Coffee"></a>
  <img src="https://komarev.com/ghpvc/?username=tanisheesh-ciphercut&style=flat-square&color=06b6d4&label=views" alt="Views">
</p>

---

## What is ciphercut?

Running a whole neural network on encrypted data hides the input but is slow. Encrypting only the first layers
is cheaper, but the server then sees an intermediate result that it can try to turn back into the image.
ciphercut measures both sides at five cut points of one small CIFAR-10 network, using real CKKS encryption and
real reconstruction attacks, for people who study or compare such designs.

> **Live demo →** [https://ciphercut.tanisheesh.in](https://ciphercut.tanisheesh.in) shows what a server can rebuild at each cut.

<p align="center">
  <img src="docs/assets/figures/combined.png" width="680" alt="Leakage and encrypted time by cut: SSIM stays near 1 for cuts 1 to 3, is 0.90 at cut 4 and 0.55 at cut 5, while time rises from 0.2 to 8.7 seconds. Full encryption takes 11.3 seconds.">
</p>

**In short:** on this network, cutting early saves time but hides almost nothing. The image is still
recognisable after all five blocks, and that cut is only slightly cheaper than encrypting everything.

> [!IMPORTANT]
> The leakage numbers are **measured leakage under these attacks**, so they are lower bounds. A stronger attack
> may recover more. If the client may hold the first layers, ordinary split inference leaks the same activation
> at almost no cost and is the better choice.

---

## Demo

<p align="center">
  <a href="https://ciphercut.tanisheesh.in/#video"><img src="web/public/ciphercut-demo.jpg" width="680" alt="Last frame of the 20-second demo video: on this network, there is no good place to cut. Click to watch it on the website."></a>
</p>

<p align="center"><a href="https://ciphercut.tanisheesh.in/#video">Watch the 20-second video</a></p>

---

## Posts about this project

Find the blog post and the other posts about ciphercut here:

<p align="center">
  <a href="https://dev.to/tanisheesh/i-encrypted-part-of-a-neural-network-the-photos-still-leaked-4408"><img src="https://img.shields.io/badge/DEV-0A0A0A?style=flat-square&logo=devdotto&logoColor=white" alt="DEV"></a>
  <a href="https://www.linkedin.com/feed/update/urn:li:share:7542647163873587200"><img src="https://img.shields.io/badge/LinkedIn-0A66C2?style=flat-square" alt="LinkedIn"></a>
  <a href="https://x.com/tanisheeshh/status/2136885749224230970"><img src="https://img.shields.io/badge/X-000000?style=flat-square&logo=x&logoColor=white" alt="X"></a>
  <a href="https://www.threads.com/@tanisheesh/post/Dha7JgmEQiE"><img src="https://img.shields.io/badge/Threads-000000?style=flat-square&logo=threads&logoColor=white" alt="Threads"></a>
  <a href="https://bsky.app/profile/tanisheesh.bsky.social/post/3n5lkli3mik2a"><img src="https://img.shields.io/badge/Bluesky-0285FF?style=flat-square&logo=bluesky&logoColor=white" alt="Bluesky"></a>
  <a href="https://mastodon.social/@tanisheesh/117853611472073475"><img src="https://img.shields.io/badge/Mastodon-6364FF?style=flat-square&logo=mastodon&logoColor=white" alt="Mastodon"></a>
  <a href="https://www.reddit.com/user/tanisheesh/comments/1yu621o"><img src="https://img.shields.io/badge/Reddit-FF4500?style=flat-square&logo=reddit&logoColor=white" alt="Reddit"></a>
</p>

---

## What you get

- **Leakage per cut**: a trained decoder, gradient inversion, both combined, and attribute inference, with
  intervals and baselines.
- **Cost per cut**: time, memory, key and ciphertext size, and error against plaintext, measured with OpenFHE.
- **A cut picker**: `ciphercut choose --max-leakage 0.6` returns the cheapest measured cut under a limit.
- **Two cheap defences**: noise and fewer channels, tested against an attacker that adapts to them.
- **One-command report**: every table and figure is rebuilt from the saved JSON files.

---

## By the numbers

| Cut | Best reconstruction, SSIM (1 = exact copy) | Encrypted time per image | Peak memory |
|---|---|---|---|
| 1 | 1.000 | 0.21 s | 0.9 GiB |
| 2 | 0.999 | 0.47 s | 1.1 GiB |
| 3 | 0.984 | 2.46 s | 1.4 GiB |
| 4 | 0.895 | 5.21 s | 2.1 GiB |
| 5 | 0.553 | 8.67 s | 4.0 GiB |
| Full encryption | nothing revealed | 11.32 s | 3.1 GiB |

- The average training image scores 0.126, so even cut 5 leaks a lot.
- Cut 5 was 1.1 to 2.1 times faster than full encryption, depending on the round. Two of three rounds were near 1.1.
- Encrypted and plaintext activations agree within 0.4%, on 12 images per cut. In the test split, 1 of 10,000 images
  leaves the encrypted range at cut 5, so its result could be wrong.
- The polynomial network reaches 82.05% test accuracy. The same network with ReLU reaches 85.37%.
- Adding light noise allowed cut 4 instead of cut 5 at SSIM limits of 0.9 and 0.8, for 1.9 points of accuracy. The
  best reconstruction there still scores 0.776. Sending fewer channels did not help at similar accuracy.

Measured on a laptop (Ryzen 5 5625U, 8 threads, WSL 2). Intervals and all tables are in
[RESULTS.md](docs/RESULTS.md).

---

## Stack

| Layer | Tech |
|---|---|
| Encryption | OpenFHE (CKKS, 128-bit classical security) |
| Network and attacks | PyTorch on the CPU |
| Packing | NumPy |
| Reports | Matplotlib · Markdown · JSON |
| Website (`web/`) | Next.js · TypeScript · Tailwind CSS · Vercel |
| Quality | pytest · mypy · ruff · uv · GitHub Actions |

---

## Engineering Decisions

**Why add noise when decrypting?**
The server receives a decrypted CKKS value and also holds its ciphertext. The small error in that value can
expose the secret key. ciphercut uses OpenFHE's noise flooding and also reports what that costs.

**Why a square activation instead of ReLU?**
Encryption can only add and multiply. The learned square folds into the convolution before it, so a block needs
two levels and the whole network runs without bootstrapping.

**Why count attacks from deeper layers?**
The server can compute every later layer itself. An attack that works at layer 4 also works on someone who
holds layer 2, so the worst case includes it.

**Is the idea new?**
No. [C2PI](https://arxiv.org/abs/2304.13266) did this with interactive protocols in 2023. The contribution here
is the per-cut CKKS measurement. See the [prior-art check](docs/research/PRIOR_ART.md).

**What would you improve next?**
Several training seeds, a stronger generative attacker, and a faster packing.

---

## Citation

The paper is a preprint:

```bibtex
@misc{tanisheesh_ciphercut_paper,
  author    = {Poddar, Tanish},
  title     = {What an encrypted prefix costs and what it leaks: a per-cut measurement with CKKS},
  year      = {2026},
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.25660828}
}
```

---

## Docs

| Document | Description |
|---|---|
| [Results](docs/RESULTS.md) | Generated tables and figures |
| [Paper](https://ciphercut.tanisheesh.in/paper) ([source](docs/paper/draft.md)) | Preprint: problem, method, results and threats to validity |
| [Protocol](docs/PROTOCOL.md) | Metrics and limits fixed before the main run |
| [Prior art](docs/research/PRIOR_ART.md) | What already exists and what this adds |
| [Usage](docs/USAGE.md) | Commands and examples |
| [Setup](docs/SETUP.md) | Installation, checks and troubleshooting |
| [Architecture](docs/ARCHITECTURE.md) | Threat model, modules, packing and noise flooding |
| [Decisions](docs/DECISIONS.md) | Choices, tradeoffs and reversal triggers |
| [PRD](docs/PRD.md) | Requirements and edge cases |
| [Deploy and release](docs/DEPLOY.md) | How the website is deployed and a version is released |
| [Contributing](CONTRIBUTING.md) | Workflow and commit style |
| [Changelog](CHANGELOG.md) | Release history |
| [Accessibility](ACCESSIBILITY.md) | Accessibility of the website |
| [Security](SECURITY.md) | Reporting, and what this software is not |

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
