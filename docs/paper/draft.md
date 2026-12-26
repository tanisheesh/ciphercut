# What an encrypted prefix costs and what it leaks: a per-cut measurement with CKKS

**Tanish Poddar** · Preprint, not peer reviewed, [doi:10.5281/zenodo.25660828](https://doi.org/10.5281/zenodo.25660828). Every number comes from
`results/` in this repository and can be regenerated with `ciphercut report`.

**Abstract.** A client can hide an image from a server by encrypting the whole network, or save time by
encrypting only its first layers and returning the next activation in the clear. We measure what the second
option leaks and costs at every cut of one five-block CIFAR-10 network with square activations, using CKKS at
128-bit security on a laptop. A trained decoder refined by optimisation rebuilds test images with a mean SSIM of
1.00, 1.00, 0.98, 0.90 and 0.55 at cuts 1 to 5, against 0.13 for the average image. The same cuts take 0.21,
0.47, 2.46, 5.21 and 8.67 seconds per image, and full encryption takes 11.32. On this network the cheap cuts
give the image away, and the only cut that lowers leakage clearly was between 1.07 and 2.06 times faster than
full encryption, depending on the round. Adding noise to the activation allowed a cut one block earlier at SSIM
limits of 0.9 and 0.8, for 1.9 points of accuracy. Sending fewer channels did not help at similar accuracy.
These numbers are lower bounds on leakage, for one network and one training seed.

---

## 1. Introduction

A client wants a server to classify a private image. The server wants to keep its model. Running the whole
network under fully homomorphic encryption (FHE) hides the image, but it is slow. A cheaper design encrypts
only the first `k` layers. The client decrypts the activation `a_k` and returns it, and the server finishes
in plaintext. The server then sees `a_k` and can try to turn it back into the image.

Two quantities decide where to stop: how much of the image `a_k` gives away, and how much each further
encrypted layer costs. We measure both, for the same network, on the same machine, at every cut.

We ask four questions.

- **RQ1.** How does the best attack's reconstruction quality change with the cut?
- **RQ2.** What does each extra encrypted layer cost in time, memory and ciphertext size?
- **RQ3.** Under a leakage limit, which cut is cheapest, and what does it save over full encryption?
- **RQ4.** Does adding noise to `a_k`, or sending fewer channels, allow an earlier cut at the same accuracy?

**When this design makes sense.** If the server is willing to give the client its first `k` layers, the
client can run them itself without encryption. The same `a_k` leaks, at almost no cost. That is ordinary
split inference, and it is the better choice whenever it is allowed. The encrypted prefix is only useful when
the server refuses to share those layers. Even then, the client sees `a_k` for images it chooses and may try
to copy the prefix. We do not measure that.

**Contributions.** This is a measurement study in a known setting. The idea of an encrypted prefix with a clear
suffix, and the rule for choosing the boundary, come from earlier work, above all C2PI [1] (Section 2). We add:

- the leakage of every cut of one network under trained, optimisation-based and combined attacks. Cuts 1 to 3
  give the image away almost exactly, and cut 5 still scores four times the baseline (Section 4.1);
- the time, memory and ciphertext size of the same cuts under CKKS at 128-bit security, including the price of
  noise flooding (Section 4.2);
- the cheapest cut for each leakage limit. Only cut 5 and full encryption are ever chosen, and cut 5 was
  between 1.07 and 2.06 times faster (Section 4.3);
- a test of two defences. Noise moves the cut one block earlier at two limits, and one apparent gain vanished
  against a stronger attacker (Section 4.4);
- the code, all saved measurements, and a record of an attack that failed silently and was repaired
  (Sections 3.4 and 6).

---

## 2. Related work

**Encrypted prefix, clear suffix.** C2PI [1] is the closest work. Server and client run the early layers with
two-party protocols. The client then reveals its share, and the server finishes in the clear. The boundary is
the earliest layer where the SSIM of an inversion attack falls below a limit, adjusted until accuracy with
added noise is acceptable. It uses the interactive protocols Delphi and Cheetah and ReLU networks, and reports
cost at the chosen boundaries. We use CKKS alone, without interaction inside the prefix, and report cost at
every cut. Ryffel et al. [2] run the first, quadratic layers under functional encryption, which reveals their
output to the server by construction, and study the leakage of a private attribute at that single cut.

**Other splits between encrypted and plain computation.** Li et al. [3] use the opposite order: a plaintext
prefix on the device, and the rest under FHE. CURE [4] picks a split for encrypted split learning by run time.
In Safhire [5] the server runs linear layers on ciphertexts and the client runs the non-linear ones, so the
server sees no plaintext. None of these has the leak we study.

**Attacks on split inference.** Model inversion against collaborative inference was studied by He et al. [6],
as cited in [1]. SIMBA [7] benchmarks reconstruction attacks and defences. Our attacks follow the same two
families, trained decoders and optimisation, and are not new.

**Neural networks under CKKS.** We follow the single-shot multiplexed packing of Orion [8], which builds on
Lee et al. [9]. We use OpenFHE [10] for all cryptography.

**Sharing CKKS decryptions.** Li and Micciancio [11] show that approximate decryption results can expose the
secret key when they are shared. In this protocol the client shares exactly such a value with the server. Li
et al. [12] study noise added to the result as a countermeasure. We read only the abstracts of [9], [11] and
[12].

---

## 3. Method

### 3.1 Threat model

The client owns the image and the secret key. The server owns the model, follows the protocol, and is curious
about the image. It knows its own weights and training data. *Leakage* always means what the server learns
from `a_k`.

### 3.2 Network

CIFAR-10 [13], split into 45,000 training, 5,000 validation and 10,000 test images. Five blocks of 3x3
convolution, batch normalisation and the activation `a(x + b)^2 + c` with learned `a > 0`, then one dense
layer. The channels are 32, 32, 64, 64, 64 and the strides 2, 1, 2, 1, 2. Cuts 1 to 5 fall after each block.
There are no skip connections, so the first revealed activation determines all later ones. A twin with ReLU
and the same recipe shows the accuracy cost of the polynomial.

Both networks train for 30 epochs with AdamW, batches of 128, weight decay 0.005, a one-cycle learning rate with
a peak of 0.006, gradient clipping at 1, and random flips and shifts of up to four pixels.

### 3.3 Encrypted prefix

One ciphertext holds a whole feature map. Each layer becomes a sum of rotated diagonals, evaluated with baby
and giant steps. Because `a > 0`, each block folds into one plaintext multiplication and one squaring, which is
two levels. The whole network needs 11 levels and no bootstrapping. OpenFHE picks the ring dimension for
128-bit classical security.

Whenever the client returns a decrypted value, we use OpenFHE's noise-flooding decryption. It measures the
noise in a first run on sample images and then adds Gaussian noise scaled to it. For one key pair the library
fixes 30 bits of statistical security and one query. We add 10 bits to the noise estimate, which by its formula
allows for about a million queries. This mode needs 59-bit primes. Full encryption returns nothing to the
server and runs without flooding. To separate the two effects, we also time each cut without flooding.

### 3.4 Attacks

1. **Decoder.** A network trained to map `a_k` to the image, on the 45,000 training images.
2. **Inversion.** Gradient descent on an image until its activation matches `a_k`, from the average image.
3. **Combined.** The same optimisation, started from the decoder's output.
4. **Attribute probes.** Classifiers that predict the class, and the brightness quartile of the image border.

The budget is the same at every cut.

**Table 1.** Attack settings. RQ4 uses the smaller budget unless stated otherwise.

| Setting | RQ1 | RQ4 |
|---|---|---|
| Decoder training images | 45,000 | 20,000 |
| Decoder epochs | 8 | 3 |
| Decoder loss | 5 MSE + 1 - SSIM | same |
| Decoder optimiser | AdamW, batch 128, one-cycle, peak rate 0.002 | same |
| Inversion steps | 1,500 | 500 |
| Inversion optimiser | Adam, rate 0.02 with cosine decay | same |
| Inversion total-variation weight | 0.001 | same |
| Probe epochs | 6 | not used |

Decoders and probes scale each channel by its median and quartiles and clip at 10 deviations. Our first version
used batch normalisation, which a few extreme activations distorted: at cut 5 its decoder scored below the
average image. We repaired the attack and repeated every leakage and defence run. The protocol file records
the first results and the change.

Reconstruction is scored on 500 test images with SSIM [14] and PSNR, next to the average training image as a
baseline. SSIM is 1 for an exact copy. It stands in for what a person could recognise, which we did not measure. We
use it because C2PI sets its limits in SSIM, and we show example images next to the scores. The worst case at cut `k` is the best attack at `k` or any later cut, because the server can compute
later activations itself. Intervals are 95% percentile bootstrap
intervals over images, with 2,000 resamples.

### 3.5 Cost

For each cut we measure encryption, evaluation and decryption time, peak memory, key and ciphertext size, and
the error against plaintext. Runs are interleaved over three rounds. A run counts only if the largest error is
at most 1% of the root mean square of the plaintext activation. Network time is modelled for 100 Mbit/s and a
40 ms round trip. The three baselines are full encryption, plaintext split inference, and fully plaintext
inference.

All runs use one laptop with an AMD Ryzen 5 5625U (8 threads), no GPU, and 7,944 MiB of memory visible to Ubuntu
24.04 under WSL 2, with Python 3.12.3, PyTorch 2.16.0 and OpenFHE 1.6.2. Training took 0.9 hours, the RQ1 attacks
3.9 and the RQ4 runs 8.2. This leaves out the cost runs, interrupted work, and a first round of attacks that we
discarded after the repair in Section 3.4.

Metrics, limits and exclusions were fixed before the main run, in [`docs/PROTOCOL.md`](../PROTOCOL.md). Changes
are dated there.

---

## 4. Results

All tables and further figures are in [`docs/RESULTS.md`](../RESULTS.md). The polynomial network reaches 82.05%
test accuracy and its ReLU twin 85.37%, so avoiding ReLU costs 3.3 points here.

![Best measured SSIM at each cut against encrypted compute per image, on a logarithmic time axis. Lower and further left is better. The dashed line is the average training image.](../assets/figures/combined.png)

### 4.1 RQ1: leakage by cut

**Table 2.** Mean SSIM of each attack on 500 test images, and the PSNR of the combined attack. The average training
image scores 0.126.

| Cut | Activation | Decoder | Optimisation | Combined [95% interval] | PSNR, combined |
|---|---|---|---|---|---|
| 1 | 32x16x16 | 0.996 | 0.974 | 1.000 [1.000, 1.000] | 59.9 dB |
| 2 | 32x16x16 | 0.983 | 0.940 | 0.999 [0.999, 0.999] | 49.2 dB |
| 3 | 64x8x8 | 0.934 | 0.762 | 0.984 [0.982, 0.986] | 37.1 dB |
| 4 | 64x8x8 | 0.808 | 0.582 | 0.895 [0.888, 0.902] | 27.6 dB |
| 5 | 64x4x4 | 0.523 | 0.184 | 0.553 [0.541, 0.565] | 18.8 dB |

The combined attack is the strongest at every cut. The first three cuts give the image away almost exactly:
three encrypted blocks lower the best SSIM by less than 0.02. The first two activations hold more numbers
(8,192) than the image (3,072), and the third still holds 4,096. Leakage only falls clearly at cut 5, where
1,024 numbers are left. Even there the objects in our example pictures can be recognised, and the best attack
scores more than four times the baseline.

No attack did better at a deeper cut beyond its interval, so the rule for strengthening an attack was not
triggered. Optimisation alone is close to the baseline at cut 5. With only that attack, cut 5 would have
looked far less leaky than it is.

Attributes leak at every cut. A probe reads the class with 77% to 82% accuracy, but the server learns that
anyway from its own output. The brightness quartile of the image border is not part of the task. From the
decoder's output, the server gets it right for 99.5% of images at cut 1 and 79.6% at cut 5, against 25.6% for
always guessing the most common quartile.

![Six test images and their reconstructions by the combined attack at each cut.](../assets/figures/gallery.png)

### 4.2 RQ2: cost by cut

**Table 3.** Cost per image over 12 images. Online time is encryption, evaluation and decryption.

| Cut | Depth | Ring | Online s, median [quartiles] | Rotation keys | Peak memory |
|---|---|---|---|---|---|
| 1 | 2 | 16,384 | 0.21 [0.16, 0.39] | 66 MiB | 892 MiB |
| 2 | 4 | 16,384 | 0.47 [0.44, 0.79] | 316 MiB | 1,150 MiB |
| 3 | 6 | 32,768 | 2.46 [2.28, 3.26] | 690 MiB | 1,438 MiB |
| 4 | 8 | 32,768 | 5.21 [4.89, 6.60] | 1,323 MiB | 2,195 MiB |
| 5 | 10 | 32,768 | 8.67 [8.31, 11.70] | 2,971 MiB | 4,047 MiB |
| full | 11 | 32,768 | 11.32 [9.29, 16.48] | 2,078 MiB | 3,218 MiB |

The step from cut 2 to cut 3 is the largest in relative terms, because the ring doubles. After that, block 4
adds 2.8 seconds and block 5 adds 3.5.

Encrypted and plaintext activations agree within 0.4% of the activation's root mean square in every run,
under the 1% tolerance, and the predicted class is the same for 12 of 12 images at every cut. The output scale
leaves room for values 16 times larger than any seen on 2,000 calibration images. Over the whole test split, one
image of 10,000 goes beyond that, at cut 5 only. Its encrypted result could be wrong.

Noise flooding adds 4% to 14% to the online time at cuts 2 to 5. At cut 1 the difference is within the noise
of our timings. It also makes the keys larger, by up to 64% at cut 5. This is why cut 5 needs more memory than
full encryption, which returns nothing and does not need flooding.

Our predictions from single-operation timings were lower than the measured server time at every cut, by 2% to
31%. Peak memory was about 400 to 790 MiB higher than predicted.

### 4.3 RQ3: the cheapest cut under a limit

**Table 4.** Cheapest option whose measured SSIM stays under a limit.

| SSIM limit | Cheapest option | Online s |
|---|---|---|
| 0.9, 0.8, 0.7, 0.6 | cut 5 | 8.67 |
| 0.5, 0.4, 0.3 | full encryption | 11.32 |

Cuts 1 to 4 are never chosen for the limits we fixed. Cut 4 misses the 0.9 limit narrowly, because the rule uses the
upper end of the interval (0.902).

The saving is small. Pooled over all runs, cut 5 is 1.3 times faster than full encryption. Within the three
rounds the ratio is 2.06, 1.12 and 1.07, because full encryption was slow in the first round. Two of three
rounds therefore suggest a saving near 10%.

Plaintext split inference reveals the same activation. At cut 5 its prefix takes 0.66 ms, about 13,000 times
less than the encrypted one. If the server can share the prefix, that is the better design.

### 4.4 RQ4: noise and fewer channels

![Best measured SSIM at each cut for each defence, with the smaller attack budget.](../assets/figures/defences.png)

These runs use a smaller attack budget, so the undefended values are lower than in 4.1.

**Sending fewer channels did not help at the same accuracy.** Even half of the channels cost more than 2 points of
accuracy at every cut, after the server retrained its layers. At cuts 1 and 2 the attack still rebuilt the image
almost exactly from half of the channels, with SSIM 0.99 or more.

**Noise helped a little.** With 0.5 deviations of noise, accuracy stays within 2 points at every cut, and the best
SSIM falls by 0.02 to 0.09. With 1 deviation this holds only at cuts 1 and 5, and with 2 deviations at none.

These numbers come from a weaker attacker, and with them noise appears to allow one cut earlier at two limits: cut 3
instead of 4 at 0.9, and cut 4 instead of 5 at 0.8. Two cases carry that answer, so we repeated both with the full
attack budget of 4.1.

**Table 5.** The two deciding noise cases, repeated with the full attack budget. Mean SSIM with 95% intervals.

| Cut | Noise | Smaller budget | Full budget | No defence, full budget |
|---|---|---|---|---|
| 3 | 0.5 | 0.852 [0.847, 0.857] | 0.903 [0.899, 0.906] | 0.984 [0.982, 0.986] |
| 4 | 0.5 | 0.723 [0.715, 0.731] | 0.776 [0.769, 0.783] | 0.895 [0.888, 0.902] |

Cut 3 no longer meets the 0.9 limit. Cut 4 still meets 0.8. Against the full attack, the undefended network needs
cut 5 for both limits, and noise allows cut 4 for both. Cut 4 took 5.21 seconds against 8.67 for cut 5. Below 0.8,
noise did not move the cut.

This gain is narrow. The accuracy at cut 4 is 80.18%, only 0.13 points above the threshold, with one tuning seed. An
SSIM of 0.78 is still far above the 0.126 of the average image. Under noise the decoder alone was the best attack.
The combined attack fell to 0.39 at cut 4, because our optimisation tries to match the noisy activation exactly. An
optimiser that models the noise might recover more. We did not repeat the other defences with the full budget.

Noise was drawn once per image. A client that sends the same image again would let the server average the noise
away.

---

## 5. Threats to validity

- **Attacks give lower bounds.** A stronger attacker may recover more at every cut. Low measured leakage does
  not show that a cut protects the image.
- **One network, one dataset, one training seed.** The intervals cover the choice of test images. They do not
  cover retraining the network or the attacker.
- **The attacker trains on the network's own training data.** This is realistic for the server. If activations
  of training images differ from those of new images, it makes the decoder look slightly weaker.
- **The attack was repaired after seeing test scores.** The replacement was picked on validation images, but the
  decision to look for one was not blind.
- **RQ4 uses a weaker attacker** than RQ1, with fewer images and epochs. Only the two deciding cases were repeated
  with the full budget, and one of them then failed its limit. The other rows should be compared with each other, not
  with RQ1.
- **Extreme activations can leave the encrypted range.** Square activations give a few images very large values.
  Results for such an image may be wrong. Section 4 gives the count.
- **Agreement with plaintext was checked on few images.** The cost runs use 12 encrypted images per cut.
- **SSIM is a proxy.** Low SSIM can hide readable content, and the class is revealed to the server anyway,
  because the server computes the scores.
- **Noise flooding rests on an estimate.** The noise is measured on sample images, not bounded in the worst
  case, and the statistical security is 30 bits. The 128-bit figure covers the encryption itself.
- **The packing is not the fastest known.** A better one would lower the cost at every cut, possibly by
  different factors.
- **Timing comes from a laptop** under WSL, at low process priority, with other programs present. We interleave
  rounds, report quartiles and store the CPU load, but that load does not include Windows programs. Some rounds
  were clearly slower than others.
- **Network time is modelled**, and client and server run in one process.
- **Model extraction is not measured.** Returning `a_k` gives the client information about the prefix.
- **Related work may be incomplete.** The search had gaps, listed in
  [`PRIOR_ART.md`](../research/PRIOR_ART.md). References marked *abstract only* were not read in full.

---

## 6. Conclusion

On this network, encrypting a prefix does not offer a good middle ground. The cuts that are much cheaper than
full encryption let the server rebuild the image almost exactly. The last cut lowers the measured leakage, but
the image stays recognisable in our examples and most of the cost of full encryption is already spent. Noise
moves the cut one block earlier for loose limits, but the reconstructions there still score far above the
baseline.

The result depends on the design. This network keeps many values per activation until the last block, and it was
not trained to resist inversion. A network that shrinks its activations earlier could move the balance. So could
a faster packing, or attacks stronger than ours, which would move it the other way.

The method carries one warning. Our first attack at cut 5 failed silently and made the cut look about three
times less leaky than it is. A comparison with the average image exposed it. We suggest reporting that baseline
next to every reconstruction score.

---

## Broader impact

The attacks rebuild private inputs, so they could be misused. They belong to known families and were run only on a
public dataset and our own network. We publish them because a design that returns activations in the clear can look
private when it is not. A low score must not be read as protection.

---

## Use of AI

The author proposed the idea, set the scope and requirements of the study, and is responsible for the content. An AI
coding assistant (Claude Code) wrote the code, ran the experiments and drafted the text under the author's direction. The
author reviewed the results and the text.

---

## Code and data

The code, every saved measurement and the scripts that rebuild the tables and figures are at
[github.com/tanisheesh/ciphercut](https://github.com/tanisheesh/ciphercut) under GPL-3.0. CIFAR-10 is
downloaded from its authors' site and is not redistributed. On 64-bit Linux with glibc 2.39, these commands repeat the
study:

```bash
uv sync && uv run ciphercut train
uv run ciphercut experiment && uv run ciphercut report
```

`ciphercut report` alone rebuilds every table and figure from the saved measurements.

---

## References

1. Y. Zhang, D. Chen, S. Kundu, H. Liu, R. Peng and P. A. Beerel. C2PI: An Efficient Crypto-Clear Two-Party Neural
   Network Private Inference. [arXiv 2304.13266](https://arxiv.org/abs/2304.13266), 2023.
2. T. Ryffel, E. Dufour-Sans, R. Gay, F. Bach and D. Pointcheval. Partially Encrypted Machine Learning using
   Functional Encryption. [arXiv 1905.10214](https://arxiv.org/abs/1905.10214), 2019. *Read up to Section 4.*
3. Y. Li, P. Zhang and M. H. Au. Latency-Optimal Adaptive Split Inference for Privacy-Preserving Cloud-Edge-End
   Collaboration. [arXiv 2608.01148](https://arxiv.org/abs/2608.01148), 2026. *Abstract, threat model and problem
   formulation read.*
4. H. I. Kanpak, A. Shabbir, E. Genç, A. Küpçü and S. Sav. CURE: Privacy-Preserving Split Learning Done Right.
   [arXiv 2407.08977](https://arxiv.org/abs/2407.08977), 2024. *Abstract and threat model read.*
5. S. Biswas et al. Practical and Private Hybrid ML Inference with Fully Homomorphic Encryption (Safhire).
   [arXiv 2509.01253](https://arxiv.org/abs/2509.01253), 2025. *Abstract and threat model read.*
6. Z. He, T. Zhang and R. B. Lee. Model inversion attacks against collaborative inference. ACSAC, 2019.
   [doi:10.1145/3359789.3359824](https://doi.org/10.1145/3359789.3359824). *Not read; cited through [1].*
7. A. Singh et al. SIMBA: Split Inference - Mechanisms, Benchmarks and Attacks. ECCV, 2024.
   [doi:10.1007/978-3-031-73116-7_13](https://doi.org/10.1007/978-3-031-73116-7_13). *Sections 1 and 2 read.*
8. A. Ebel, K. Garimella and B. Reagen. Orion: A Fully Homomorphic Encryption Framework for Deep Learning.
   [arXiv 2311.03470](https://arxiv.org/abs/2311.03470), 2023.
9. E. Lee et al. Low-Complexity Deep Convolutional Neural Networks on Fully Homomorphic Encryption Using Multiplexed
   Parallel Convolutions. [ePrint 2021/1688](https://eprint.iacr.org/2021/1688), 2021. *Abstract only.*
10. A. Al Badawi et al. OpenFHE: Open-Source Fully Homomorphic Encryption Library.
    [ePrint 2022/915](https://eprint.iacr.org/2022/915), 2022. *Not read; we used the
    [software](https://github.com/openfheorg/openfhe-development).*
11. B. Li and D. Micciancio. On the Security of Homomorphic Encryption on Approximate Numbers.
    [ePrint 2020/1533](https://eprint.iacr.org/2020/1533), 2020. *Abstract only.*
12. B. Li, D. Micciancio, M. Schultz and J. Sorrell. Securing Approximate Homomorphic Encryption Using Differential
    Privacy. [ePrint 2022/816](https://eprint.iacr.org/2022/816), 2022. *Abstract only.*
13. A. Krizhevsky. Learning Multiple Layers of Features from Tiny Images. Technical report, 2009.
    [cs.toronto.edu/~kriz/cifar.html](https://www.cs.toronto.edu/~kriz/cifar.html). *Not read; cited for the dataset.*
14. Z. Wang, A. C. Bovik, H. R. Sheikh and E. P. Simoncelli. Image Quality Assessment: From Error Visibility to
    Structural Similarity. IEEE Trans. Image Processing 13(4), 2004.
    [doi:10.1109/TIP.2003.819861](https://doi.org/10.1109/TIP.2003.819861). *Not read; cited for the metric.*

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
