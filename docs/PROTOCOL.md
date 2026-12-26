# Measurement protocol

Written before the main run. Later changes are listed at the end with their reason.

## Setting

The client owns the image and the secret key. The server owns the model, follows the protocol and is
curious. The server evaluates blocks 1 to k under CKKS, the client decrypts `a_k` and returns it, and the
server finishes in plaintext. Leakage means what the server learns about the image from `a_k`.

## Model and data

- CIFAR-10. 45,000 training and 5,000 validation images from the training files, 10,000 test images.
- Five blocks of 3x3 convolution, batch norm and `a(x + b)^2 + c`, then one dense layer. No skip
  connections. Channels 32, 32, 64, 64, 64 and strides 2, 1, 2, 1, 2.
- Cuts 1 to 5 are the activations after each block. "Cut 6" is the whole network under encryption.
- The ReLU twin has the same layers, recipe, seed and epochs.

## Leakage

- Attackers train on the 45,000 training images. This includes the model's own training data, because the
  server owns it. No test image is used for training or tuning an attack.
- Reconstruction is scored on the first 500 images of the shuffled test split, attributes on all 10,000.
- Attacks: (1) a decoder trained for 8 epochs on `5 MSE + 1 - SSIM`; (2) optimisation from the average
  image, 1,500 Adam steps, matching `a_k` with a small total-variation term; (3) the same optimisation
  started from the decoder's output ("combined"). The budget is the same at every cut.
- Attributes: the class label, and the quartile of the brightness of the four-pixel image border.
- Main metric: mean SSIM (11x11 Gaussian window, sigma 1.5, RGB in [0, 1]). PSNR is also reported.
- Intervals: 95% percentile bootstrap over images, 2,000 resamples. They do not cover retraining the model
  or the decoder with another seed.
- Baseline: the average training image.
- **Worst case at cut k**: the highest mean SSIM of any attack at cut k or later. The server can compute
  later activations from `a_k`, so those attacks are available to it.
- If one attack does better at a deeper cut and the intervals do not overlap, the earlier attack was too
  weak. It gets a larger budget at every cut and is rerun.

## Cost

- 128-bit classical security from OpenFHE's table. Noise flooding is on whenever the client returns a
  decrypted value. Full encryption returns nothing to the server and runs without it.
- Three rounds over all cuts, interleaved, four test images each, one process per cut and round. We report
  the median and quartiles over 12 images. Before each process we wait up to 10 minutes for the CPU to be
  under 25% busy and record the reading.
- Online time is encryption, evaluation and decryption. Weight encoding and key generation are separate.
- Network time is modelled, not measured: 100 Mbit/s and a 40 ms round trip.
- **Tolerance**: the largest absolute difference between encrypted and plaintext values must be at most 1%
  of the root mean square of the plaintext activation, for every image. One failure stops the run.

## Choosing a cut

`choose` uses the upper end of the worst attack's interval and returns the option with the lowest median
online time. Limits reported: SSIM 0.9 down to 0.3 in steps of 0.1. The value 0.3 is C2PI's.

## RQ4

- Noise of 0.5, 1 and 2 channel deviations, or keeping 1/2, 1/4 or 1/8 of the channels, at every cut.
- The server tunes its plaintext layers for 3 epochs on the defended activation.
- The decoder is retrained on the defended activation (20,000 images, 3 epochs) and its output is then
  refined (500 steps). The
  undefended case is rerun with this smaller budget, so the comparison is fair.
- "Same accuracy" means within 2 percentage points of the undefended test accuracy.

## Exclusions

None. No image, cut or run is dropped. Failed or interrupted runs are reported.

## Changes after the start

- **2026-12-24, before any leakage, cost or defence result was saved.** Decoder training was cut from 12 to
  8 epochs, and for RQ4 from 45,000 images and 6 epochs to 20,000 images and 3 epochs. Reason: a timing
  pilot predicted about 80 hours for the first plan. Faster code and the smaller budget bring it to under
  a day. The new budget was chosen from run times only. The pilot also printed test SSIM for barely
  trained decoders at cuts 1, 3 and 5. Those values did not influence the choice.
  Effect: the attacker is weaker, above all in RQ4, so leakage may be underestimated more. The undefended
  RQ4 case uses the same budget, so comparisons within RQ4 stay fair.
- **Same date.** The whole experiment runs at low process priority (`nice 10`), so that other work on the
  machine goes first. On a quiet CPU this should not change the timings.
- **Same date.** The server's tuning in RQ4 uses all 45,000 training images, whatever the attacker's budget.
- **2026-12-25, after the first leakage run (all five cuts) and 15 of 35 RQ4 runs.** The attack was repaired and
  everything in RQ1 and RQ4 is measured again, at every cut.
  - *What went wrong.* At cut 5 the decoder scored SSIM 0.110, below the average image (0.126). It had learned,
    but the square activations give a few images values hundreds of deviations from the rest. They inflated
    the stored variance of the decoder's first batch norm, so in evaluation it saw almost no signal. With
    the statistics of the evaluated batch, the same decoder reached 0.53 on validation images. The first run
    would have made cut 5 look far less leaky than it is.
  - *Change.* Decoders and probes now scale each channel by its median and quartiles on 1,000 training images and
    clip at 10 deviations. The choice was made on validation images in a short pilot at cut 5, where three
    robust variants scored 0.382 to 0.384 and the old one 0.278.
  - *RQ4.* A "channel deviation" is now estimated from quartiles, for the same reason. This makes the noise
    smaller than in the first runs.
  - *Added check.* The report names every attack that scores below the average image. Such an attack failed and
    says nothing about the cut.
  - *Record.* The first results are in commit `370b0d5`. The budget is unchanged. The fault was found by looking at
    test scores, so the decision to repair was not blind to them.
- **Same date.** Added a plaintext count of test images whose released values exceed the encrypted range.
- **2026-12-26, after the cost results.** The report also gives the saving over full encryption within each round.
  Full encryption was about twice as slow in round 1 as in round 2, so the pooled ratio alone would overstate how
  sure the saving is. No run was dropped.
- **2026-12-26, after all RQ4 runs.** Two cases decide the RQ4 answer: noise of 0.5 deviations at cuts 3 and 4. Both
  are repeated with the full RQ1 attack budget, because the smaller attacker could make the defence look better
  than it is. The original runs stay in the tables.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
