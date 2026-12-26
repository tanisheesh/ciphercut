import results from "@/data/results.json";
import { formatPercent, formatSeconds, formatSsim } from "@/lib/format";

export interface Option {
  /** Number of encrypted blocks. "all" also encrypts the classifier. */
  id: string;
  blocks: string;
  /** Null when the server gets no activation to attack. */
  ssim: number | null;
  seconds: number;
  peakMib: number;
  picture: string | null;
}

export const OPTIONS: readonly Option[] = [
  ...results.cuts.map(({ cut, ssim, seconds, peakMib }) => ({
    id: String(cut),
    blocks: cut === 1 ? "Block 1" : `Blocks 1 to ${cut}`,
    ssim,
    seconds,
    peakMib,
    picture: `/rebuilt/cut${cut}.webp`,
  })),
  {
    id: "all",
    blocks: "Everything",
    ssim: null,
    seconds: results.full.seconds,
    peakMib: results.full.peakMib,
    picture: null,
  },
];

export const DEFAULT_OPTION = "3";
export const AVERAGE_IMAGE_SSIM = results.averageImageSsim;
export const SCORED_IMAGES = results.scoredImages;

const speedups = results.deepestCutSpeedups;
export const SPEEDUP = {
  lowest: Math.min(...speedups).toFixed(1),
  highest: Math.max(...speedups).toFixed(1),
};

/** How much longer the encrypted prefix takes than the same layers in the clear. */
export const ENCRYPTION_FACTOR = Math.round(
  (results.cuts.at(-1)?.seconds ?? 0) / results.plainPrefixSeconds / 1000,
);

export const NOISE = {
  ssim: formatSsim(results.noise.ssim),
  ssimWithout: formatSsim(results.noise.ssimWithout),
  accuracyLoss: ((results.accuracy.polynomial - results.noise.accuracy) * 100).toFixed(1),
  seconds: formatSeconds(results.cuts[results.noise.cut - 1]?.seconds ?? 0),
};

export const STEPS = [
  {
    title: "Encrypt the first blocks",
    text: "The photo is encrypted on the client. The server runs the first blocks on ciphertext with OpenFHE's CKKS scheme at 128-bit security, and never sees the photo.",
  },
  {
    title: "Send the result back in the clear",
    text: "The client decrypts the output of the last encrypted block and returns it. The server finishes the network quickly, without encryption. It now holds that output.",
  },
  {
    title: "Attack that output",
    text: "A network is trained to turn the output back into a photo. An optimiser then refines each guess. The best of all attacks counts, at this block or any later one.",
  },
  {
    title: "Score and time every cut",
    text: `Each rebuilt photo is compared with the real one on ${results.scoredImages} test photos. Time and memory are measured on the same laptop, in three separate rounds.`,
  },
] as const;

const worstError = Math.max(...results.cuts.map(({ relativeError }) => relativeError));

export const LIMITS = [
  "The scores are lower bounds. A stronger attack could rebuild more, so a low score does not show that a photo is protected.",
  "One small network, one dataset (CIFAR-10) and one training run. Other networks can behave differently.",
  `The network uses a square activation, because encryption cannot compute ReLU directly. It classifies ${formatPercent(results.accuracy.polynomial, 2)} of test photos correctly, against ${formatPercent(results.accuracy.relu, 2)} for the same network with ReLU.`,
  `Encrypted and plain outputs differ by at most ${formatPercent(worstError)}, checked on ${results.full.checkedImages} photos per cut. In the full test set, ${results.beyondRange.images} of ${results.beyondRange.of.toLocaleString("en-US")} photos leaves the encrypted range after block 5, so its result could be wrong.`,
  "The timings come from a laptop with other programs open. Some rounds were clearly slower than others.",
  "The idea is not new. C2PI did it in 2023 with interactive protocols. This project adds a measurement at every cut with CKKS.",
] as const;

export const RELEASE_CONTENTS = [
  { name: "Code", text: "Training, encryption, attacks and the report generator." },
  { name: "Saved results", text: "Every measurement behind the numbers on this page." },
  { name: "Paper draft", text: "The method, the results and what they do not show." },
] as const;
