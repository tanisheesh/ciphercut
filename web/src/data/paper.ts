export const PAPER = {
  title: "What an encrypted prefix costs and what it leaks: a per-cut measurement with CKKS",
  abstract:
    "A client can hide an image from a server by encrypting the whole network, or save time by encrypting only its first layers and returning the next activation in the clear. We measure what the second option leaks and costs at every cut of one five-block CIFAR-10 network with square activations, using CKKS at 128-bit security on a laptop. A trained decoder refined by optimisation rebuilds test images with a mean SSIM of 1.00, 1.00, 0.98, 0.90 and 0.55 at cuts 1 to 5, against 0.13 for the average image. The same cuts take 0.21, 0.47, 2.46, 5.21 and 8.67 seconds per image, and full encryption takes 11.32. On this network the cheap cuts give the image away, and the only cut that lowers leakage clearly was between 1.07 and 2.06 times faster than full encryption, depending on the round. Adding noise to the activation allowed a cut one block earlier at SSIM limits of 0.9 and 0.8, for 1.9 points of accuracy. Sending fewer channels did not help at similar accuracy. These numbers are lower bounds on leakage, for one network and one training seed.",
  doi: "10.5281/zenodo.25660828",
  published: "2026-12-26",
  pdf: "/paper.pdf",
} as const;

export const PAPER_DOI_URL = `https://doi.org/${PAPER.doi}`;

export const PAPER_BIBTEX = `@misc{tanisheesh_ciphercut_paper,
  author    = {Poddar, Tanish},
  title     = {${PAPER.title}},
  year      = {${PAPER.published.slice(0, 4)}},
  publisher = {Zenodo},
  doi       = {${PAPER.doi}},
  url       = {${PAPER_DOI_URL}},
  note      = {Preprint, not peer reviewed}
}`;
