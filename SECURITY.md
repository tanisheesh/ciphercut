# Security Policy

> [!IMPORTANT]
> **Never open a public GitHub issue, discussion, or pull request for a suspected security vulnerability.** Always report vulnerabilities privately through GitHub Security Advisories or email below.

---

## Supported Versions

Only the latest code on `main` and the website at [ciphercut.tanisheesh.in](https://ciphercut.tanisheesh.in) receive security updates.

| Branch / Release | Security Updates |
|---|---|
| Latest (`main`) | ✅ Supported |
| Older commits / tags | ❌ Not supported — upgrade to latest |

---

## Reporting a Vulnerability

Report suspected vulnerabilities through either private channel:

1. **GitHub Security Advisories (preferred):** [Security → Report a vulnerability](../../security/advisories/new)
2. **Email:** [hi@tanisheesh.in](mailto:hi@tanisheesh.in) with subject `Security: ciphercut`

Include enough detail to reproduce and verify the issue quickly:

- Affected file path, command, parameter set, or website address
- Clear step-by-step reproduction instructions or minimal proof of concept
- Assessed impact (data exposed, auth bypassed, privilege escalated, or execution achieved)
- Suggested remediation or patch, if you have one (optional)

---

## Response SLAs by Severity

| Severity | Examples | Initial Acknowledgement | Triage & Severity Confirmation | Target Remediation |
|---|---|---|---|---|
| **Critical** | Code execution, secret key exposure, parameters below 128-bit security | Within **24 hours** | Within **48 hours** | Expedited patch |
| **High** | Decrypted values returned without noise flooding, unsafe file loading | Within **72 hours** | Within **5 days** | Priority patch release |
| **Medium** | Results or logs that contain key material | Within **72 hours** | Within **7 days** | Scheduled fix release |
| **Low** | Hardening improvements, minor configuration gaps | Within **7 days** | Within **14 days** | Included in next routine update |

---

## Automated Security Controls

This repository runs continuous automated checks to reduce attack surface before code ships:

| Layer | Control |
|---|---|
| **Static Analysis (SAST)** | GitHub CodeQL scans on pull requests, pushes to `main`, and weekly schedule |
| **Secret Prevention** | Gitleaks workflow + GitHub Secret Scanning & Push Protection |
| **Supply Chain** | Dependency Review PR gate (blocking high/critical CVEs & incompatible licenses) + automated Renovate security updates |
| **Runtime Hardening** | OpenFHE's 128-bit security check is always on, checkpoints load with `weights_only=True`, and the tool uses no secrets and opens no network port |
| **Website Hardening** | Static pages without login, forms or database, a content security policy, `HSTS`, `X-Frame-Options`, `X-Content-Type-Options`, and one pinned third-party script on the API Docs page |

---

## What this software is not

ciphercut is research code. Do not use it to protect real data. The server receives a plaintext activation
by design, and the published leakage numbers only cover the attacks that were run. The client and server
run in one process, so there is no network protocol, authentication, or protection against timing attacks.

---

## Scope

### In Scope

- Source code and build/workflow configuration in this repository
- The website at [ciphercut.tanisheesh.in](https://ciphercut.tanisheesh.in)
- CKKS parameter choices, noise flooding, and key handling in `src/ciphercut/ckks.py`

### Out of Scope

- Vulnerabilities solely in upstream projects (OpenFHE, PyTorch) or hosting (GitHub, Vercel) — report those to them
- Denial-of-service, volumetric load testing, or resource exhaustion against the website
- Stronger reconstruction attacks. They are welcome as normal issues, because the published numbers are lower bounds
- Social engineering, phishing, or physical attacks
- Unverified scanner output without a concrete, demonstrated exploit or impact

---

## Coordinated Disclosure & Safe Harbor

- **Coordinated Disclosure:** Once a report is confirmed, we coordinate a fix in a private GitHub Security Advisory branch before public disclosure (targeting disclosure within **90 days** or upon patch release, whichever comes first). Reporters are credited in the advisory and release notes unless they prefer anonymity.
- **Safe Harbor:** Security research conducted in good faith under this policy — avoiding access to, modification of, or destruction of other users' data and avoiding service degradation — is considered authorized. We will not pursue legal action against researchers who follow these guidelines.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
