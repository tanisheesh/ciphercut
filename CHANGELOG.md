# Changelog

All notable changes to **ciphercut** are documented here.

This format is based on [Keep a Changelog](https://keepachangelog.com), and releases follow [Semantic Versioning](https://semver.org).

---

## [Unreleased]

### Added

- The paper as a preprint, [doi:10.5281/zenodo.25660828](https://doi.org/10.5281/zenodo.25660828), with its page at
  [ciphercut.tanisheesh.in/paper](https://ciphercut.tanisheesh.in/paper).
- A 20-second demo video and links to every post about the project, on the website and in `README.md`.

### Changed

- The badges in `README.md` are one block, and the view counter moved into it.

---

## [0.1.0] - 2026-12-26

First version: the study, its saved results and the website.

### ✨ Added
- `ciphercut train`: a small CIFAR-10 network with square activations, and a ReLU twin for comparison
- `ciphercut leak`: decoder, inversion, combined and attribute attacks on the activation at a cut
- `ciphercut cost`: the encrypted prefix under CKKS, with time, memory, sizes and a check against plaintext
- `ciphercut choose`: the cheapest measured cut under a leakage limit
- `ciphercut experiment`: the whole study, resumable after an interruption
- `ciphercut report`: tables and figures rebuilt from the saved results
- Noise and channel-reduction defences, tested against an attacker that adapts to them
- A count of test images whose values leave the encrypted range
- The saving over full encryption within each round, next to the pooled one
- A website at [ciphercut.tanisheesh.in](https://ciphercut.tanisheesh.in) that shows what a server can rebuild at each cut
- The GPL-3.0 licence text
- The two deciding defence cases repeated with the full attack budget, with the limits they still meet

### 🔒 Security
- Noise flooding is on whenever a decrypted value goes back to the server
- OpenFHE's 128-bit security check is always on

---

[Unreleased]: https://github.com/tanisheesh/ciphercut/compare/v0.1.0...main
[0.1.0]: https://github.com/tanisheesh/ciphercut/releases/tag/v0.1.0

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
