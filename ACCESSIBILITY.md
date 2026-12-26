# Accessibility Statement — ciphercut

This statement covers the website of ciphercut at [ciphercut.tanisheesh.in](https://ciphercut.tanisheesh.in). The tool itself runs in a terminal
and prints plain text.

---

## Conformance Target

We aim to conform to **WCAG 2.1 Level AA** on all pages of the website.

---

## What Is Tested

Playwright and axe-core run in CI at 375 px and 1280 px. On the home, paper, privacy, terms and 404 pages, in light and dark
mode:

- No violations of the WCAG 2.1 A and AA rules that axe-core can detect
- No horizontal scrolling of the page

On the home page only:

- Buttons and navigation links are at least 40 px high
- The cut can be changed with the keyboard alone

The browser in these tests is Chromium. Firefox, Safari and screen readers are not tested automatically.

---

## Built-In Practices

- Landmarks, one `h1` per page, and a link to skip to the content
- A visible focus outline on every control
- The numbers for the chosen cut and the status in the footer are announced through live regions
- Every bar in the results table repeats a number that is also given as text
- Smooth scrolling is off when the system asks for reduced motion

---

## Known Limitations

| Area | Limitation | Workaround |
|---|---|---|
| Rebuilt photos | How good a reconstruction looks cannot be put fully into words | The similarity score is given as text |
| Photos on small screens | Only four of the six photos are shown | Use a wider window |
| Demo video | It has music and no speech, so there are no captions, and its on-screen text is not read out | The same numbers are in the results table |
| Citation entry on small screens | Long lines scroll sideways inside their box | The box can be focused and scrolled with the arrow keys |
| [API Docs](https://ciphercut.tanisheesh.in/api-docs) | Rendered by Scalar, a third-party component that we do not test with axe-core | The same content is plain JSON at [/api/openapi.json](https://ciphercut.tanisheesh.in/api/openapi.json) |

---

## Reporting a Barrier

1. **GitHub issue:** [Open a bug report](../../issues/new?template=bug_report.yml) with the page, the browser and the assistive technology.
2. **Email:** [hi@tanisheesh.in](mailto:hi@tanisheesh.in) with the subject `Accessibility: ciphercut`.

We aim to answer within **5 business days**.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
