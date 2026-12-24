# Prior-art check (Phase 0)

Searched on 2026-12-24. The question: has anyone run the first layers of a network under encryption,
revealed the next activation to the server, and reported both the input leakage and the cost?

**Answer: yes, in close variants.** `RESEARCH.md` did not know about the first two papers below. This
project is therefore a measurement study in a known setting, not a new idea.

## What was searched

- Web search, five queries, on: encrypted prefix split inference with HE; partial HE inference with
  model inversion and a cut layer; crypto-clear private inference; selective or partial encryption of
  layers with measured latency; partially encrypted learning with functional encryption.
- OpenAlex list of the 12 works citing C2PI (read by title; two were known from the web search).
- Not covered: paywalled full texts, theses, patents, and Semantic Scholar and the arXiv API, which
  returned errors or no usable results. The search can have missed work.

## Closest work

| Work | Read | What it does | What it leaves open |
|---|---|---|---|
| [C2PI](https://arxiv.org/abs/2304.13266), Zhang et al. 2023 | Full text | Server and client run the early "crypto" layers with two-party protocols, then the client reveals its share and the server finishes in the clear. The boundary is the earliest layer where an inversion attack's SSIM falls below a limit (0.2 or 0.3), then moved until accuracy with added noise is acceptable. Reports up to 3.88x speedup over Delphi on CIFAR-10 | Cost is reported at the chosen boundaries, not at every layer. It uses Delphi and Cheetah, which are interactive HE plus MPC, not CKKS alone. ReLU networks. No attribute inference |
| [Ryffel et al. 2019](https://arxiv.org/abs/1905.10214) | Abstract to Section 4 | Runs the first, quadratic layers on encrypted input with functional encryption and shows the output to the server in plaintext. Measures and reduces leakage of a private attribute | One cut only, because functional encryption cannot be composed. Synthetic digits. States that it does not consider input reconstruction |
| [Li et al. 2026](https://arxiv.org/abs/2608.01148) | Abstract, threat model, problem formulation | The device runs a plaintext prefix, then the rest runs under FHE | The opposite order. The server sees no plaintext |
| [CURE](https://arxiv.org/abs/2407.08977) | Abstract, threat model | HE for the server side of split learning, with an estimator for the best split | Optimises run time. Attacks on the client side are declared out of scope |
| [Safhire](https://arxiv.org/abs/2509.01253) | Abstract, threat model | Linear layers under CKKS on the server, non-linear ones on the client in plaintext | The server sees only ciphertext, so there is no input leakage to measure |
| [SIMBA](https://www.ecva.net/papers/eccv_2024/papers_ECCV/html/9762_ECCV_2024_paper.php) | Sections 1 and 2 | Benchmark of reconstruction attacks and defences for split inference | No encrypted prefix |
| [Fan et al. 2026](https://arxiv.org/abs/2605.23158) | Abstract, introduction | Inversion of LLM activations in split inference. Leakage differs by layer | LLMs, no encryption cost |

PrivaDE ([arXiv 2510.18109](https://arxiv.org/abs/2510.18109)) reuses C2PI's boundary search with an SSIM
limit of 0.3 **[search summary only]**. PFHE (University of Illinois) encrypts regions of the image, not
layers **[search summary only]**.

## What this project adds

1. FHE cost measured at **every** cut and for the whole network, on one machine with one library, next to
   the leakage at the same cuts. C2PI gives costs at its chosen boundaries.
2. A non-interactive CKKS prefix with polynomial activations, where the client decrypts and returns the
   activation.
3. The price of doing that return step more safely. CKKS decryption results shared with the key-less
   party can expose the key (Li and Micciancio, [ePrint 2020/1533](https://eprint.iacr.org/2020/1533),
   **[abstract]**), so the prefix runs with OpenFHE's noise flooding, and we also time it without.
4. Attribute inference beside reconstruction, and the plain split-inference baseline.

None of these is a new method. No search result combined items 1 and 2, but given the limits above this is
not a claim of priority.

## Corrections to RESEARCH.md

- "I found no paper that puts measured FHE cost and measured leakage on the same curve" stays narrowly true
  for FHE alone. It gives the wrong impression without C2PI, which did this for HE plus MPC in 2023.
- The rule "smallest k whose worst measured leakage stays under the limit" is C2PI's Algorithm 1. Credit it.
- RQ4 (noise for an earlier cut) was also studied by C2PI, with uniform noise. The addition here is an
  attacker retrained on the defended activations, and channel reduction.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
