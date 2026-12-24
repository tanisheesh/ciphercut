# Selective Encryption for Private AI Inference

*Major Project Explainer — written for teammates and faculty*

Oct 18, 2026 · @Alex

**One line:** Running AI on encrypted data is \~10,000x too slow to be practical — so we measure how much privacy each layer of a model actually leaks, and encrypt only the layers that need it.

## The problem

There is a cryptographic technique that solves data privacy completely, and it is almost unusable.

**Fully Homomorphic Encryption (FHE)** lets you compute directly on encrypted data without ever decrypting it. The practical consequence is remarkable: a hospital can send encrypted patient records to a cloud service, the cloud runs an AI model on them, and sends back an encrypted result. The cloud never sees the actual data at any point. Not the input, not the output, nothing.

This is not anonymisation or access control or trust in a provider's policies. The data is mathematically inaccessible to the party doing the computation.

So why is nobody using it? Because it is enormously slow. Every arithmetic operation on encrypted values costs orders of magnitude more than the same operation on plaintext, and a neural network performs millions of them.

The result is a technology that is theoretically perfect and operationally irrelevant for most applications.

## The numbers

A 2026 Systematization of Knowledge paper on private LLM inference, co-authored by Vinod Vaikuntanathan — one of the founders of the field — gives the current state precisely.

Their finding: **a runtime gap of roughly four orders of magnitude** between encrypted and plaintext inference is the primary barrier to practical use. Their conclusion is worth stating exactly, because it defines the opportunity: CKKS-based inference is now *algorithmically feasible* for non-linear functions and large models, but *operationally impractical* for many human-facing applications until the efficiency gap narrows.

Two things in that conclusion matter for us. The hard theoretical problems are solved — this is no longer a question of whether FHE can express neural network operations. What remains is an engineering and systems problem, which is the kind of problem a well-scoped project can contribute to.

The field is also moving fast rather than stalling. FHE performance has improved by up to 10,000x over five years, driven by algorithmic advances and hardware acceleration.

**The current best idea is hybrid partitioning.** A framework called Safhire executes linear layers under encryption on the server while offloading non-linear activations to the client in plaintext, achieving 1.5x to 10.5x lower inference latency than the prior state-of-the-art baseline, with comparable accuracy.

That result is the starting point for our project — and also what reveals the gap.

[SoK: Private LLM Inference using Approximate Homomorphic Encryption](https://eprint.iacr.org/2026/935) · [Safhire: Practical and Private Hybrid ML Inference with FHE](https://arxiv.org/html/2509.01253v1)

## The gap nobody has measured

Hybrid approaches partition a model into an encrypted part and a plaintext part. The question that decides everything is: **where should the line be drawn?**

Current work answers this with an engineering heuristic — encrypt the linear layers, offload the non-linear ones. That split is chosen because non-linear operations are expensive under encryption, which is a statement about *cost*. It is not a statement about *privacy*.

And privacy is what the whole technique exists to protect.

Here is the question nobody appears to have asked systematically. When you offload a layer to the client in plaintext, its intermediate values become visible. **How much of the original private input can actually be recovered from those values?**

The answer almost certainly varies enormously by layer. Early layers in a network stay close to the raw input — an early-layer activation from a medical image may still look recognisably like that image. Deep layers are highly abstract — recovering the original input from them may be effectively impossible.

If that is true, then some layers are being encrypted at great cost while leaking almost nothing, and the current heuristic is leaving performance on the table for no privacy benefit. Conversely, some layer currently being offloaded for speed may be leaking far more than anyone has checked.

Nobody has measured this per layer. That measurement is our contribution.

## What we will build

Three parts: measure privacy, measure cost, then combine them into a principled partitioning rule.

### Part 1 — Measure privacy leakage per layer

For each layer in a model, take its intermediate output and attempt to reconstruct the original input from it. This is a reconstruction attack: train a model whose job is to invert the layer.

The metric is how well reconstruction succeeds. If an early layer's output lets us recover a recognisable version of the input image, that layer leaks heavily. If a deep layer's output yields nothing usable, it leaks little.

This produces a leakage profile across the network — a number per layer, measured rather than assumed.

### Part 2 — Measure encryption cost per layer

Run each layer under FHE and record what it actually costs: latency, ciphertext growth, and whether it requires bootstrapping, which is the expensive noise-reset operation.

This produces a cost profile across the same layers.

### Part 3 — Principled partitioning

With both profiles in hand, the partitioning question becomes an optimisation rather than a heuristic: *given a maximum acceptable leakage, which set of layers must be encrypted to minimise total latency?*

We then evaluate our partitioning against the fixed linear/non-linear heuristic on the same models and report the difference in latency at equal privacy, and the difference in leakage at equal latency.

| What we measure | Why it matters |
| --- | --- |
| Reconstruction accuracy per layer | The privacy profile — the part nobody has published |
| FHE latency and bootstrapping cost per layer | The cost profile |
| Latency of our partition vs the standard heuristic | Whether the principled approach actually wins |
| Leakage of the standard heuristic | Whether current practice is quietly leaking more than assumed |

Every number here is objective. Reconstruction accuracy is a measurement, latency is a measurement, and neither requires human judgement.

## Questions we expect, and our answers

**"Isn't homomorphic encryption far too advanced for an undergraduate project?"**

We are not building an FHE scheme — that is cryptography research. We are using existing open-source libraries (OpenFHE, Concrete ML, Lattigo) as tools and studying a systems question on top of them. The cryptography is a dependency, not the contribution.

**"What exactly is new here?"**

The per-layer privacy leakage measurement. Existing hybrid frameworks choose their encrypted/plaintext split based on computational cost. Nobody has measured how much privacy each layer actually leaks, so nobody knows whether the current split is the right one. We supply that measurement and derive the split from it.

**"Won't this be too slow to even run experiments?"**

We scope to shallow models deliberately — small CNNs and MLPs, in line with what the current literature itself evaluates on. The research question is about where the partition should fall, and that question is answerable on small models.

**"Does this need a GPU cluster?"**

No, though a GPU helps. FHE is primarily CPU-bound work, and shallow models on CPU are tractable. Experiments are long-running rather than resource-impossible.

**"Why does this matter in India specifically?"**

Healthcare and financial data processed on cloud infrastructure, under the Digital Personal Data Protection Act. The regulatory direction is toward stronger data protection obligations, and FHE is one of the few techniques that satisfies them without requiring trust in the processor.

**"What if the answer is boring — every layer leaks about the same?"**

That is still a publishable result, and a useful one: it would justify the current heuristic on privacy grounds rather than just cost grounds, which nobody has done either. The measurement is valuable regardless of which way it comes out.

## Risks — this is the hardest option

Among the five projects under consideration, this one carries the most risk, and it should only be chosen with that understood.

**The learning curve is steep and unavoidable.** FHE libraries are not plug-and-play. Working with them requires understanding noise budgets — every encrypted operation adds noise, and once it exceeds a threshold the result becomes garbage. It requires understanding bootstrapping, the expensive operation that resets noise. And it requires parameter selection, where the chosen parameters determine security level, precision, and speed simultaneously. Realistically this is five to six weeks before productive work begins.

**Experiments are slow.** Encrypted inference running thousands of times slower than plaintext means every experimental run is long. Iteration is measured in hours, not minutes, which compresses how many design changes are affordable.

**Two distinct skill sets are required.** The privacy side needs reconstruction attacks, which is machine learning work. The cost side needs FHE, which is cryptography work. One person doing both will be slower than two people splitting it.

### The honest recommendation

**Choose this only if someone on the team is genuinely comfortable with mathematics** — linear algebra, modular arithmetic, and the patience to read cryptography papers that assume background we do not have.

If that person exists, this is the most impressive of the five by a clear margin, and the per-layer leakage result is genuinely novel.

If that person does not exist, the learning curve will consume the year and the project will not reach results.

**Scope control if we proceed:** one model architecture, one FHE library, one dataset. No comparisons across libraries or schemes. Depth on a single configuration, with a clean measurement, is a complete contribution.
