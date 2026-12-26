import { OPTIONS, SPEEDUP } from "@/data/content";
import { POSTS, VIDEO } from "@/data/launch";
import { formatSeconds, formatSsim } from "@/lib/format";
import {
  CONTACT_EMAIL,
  DESCRIPTION,
  RELEASE_URL,
  RELEASE_VERSION,
  REPO_URL,
  SITE_NAME,
  SITE_URL,
  docUrl,
} from "@/lib/site";

const RESULTS = OPTIONS.map(({ blocks, ssim, seconds }) =>
  ssim === null
    ? `- ${blocks} encrypted: no activation revealed, ${formatSeconds(seconds)} per photo`
    : `- ${blocks} encrypted: SSIM ${formatSsim(ssim)}, ${formatSeconds(seconds)} per photo`,
).join("\n");

const POST_LINKS = POSTS.map(({ site, href }) => `- [Post on ${site}](${href})`).join("\n");

// Keep the pages in step with sitemap.ts.
const LLMS_TXT = `# ${SITE_NAME}

> ${DESCRIPTION}

ciphercut is a research command line tool for Linux and Python 3.12. It uses OpenFHE (CKKS, 128-bit security) and one small CIFAR-10 network. It is installed from a clone and is not on PyPI. The leakage numbers are lower bounds under the attacks that were tried. They do not show that a cut protects the input. The idea of encrypting only a prefix is not new, see the prior-art check.

## Main results

Mean SSIM of the best reconstruction (1 is an exact copy) and encrypted compute time:

${RESULTS}

The cut after block 5 was ${SPEEDUP.lowest} to ${SPEEDUP.highest} times faster than full encryption, depending on the round.

## Pages

- [Home](${SITE_URL}/): interactive comparison of the cuts, results, method and limits
- [Paper](${SITE_URL}/paper): preprint with abstract, PDF, DOI and citation
- [API Docs](${SITE_URL}/api-docs): the health endpoint of this website
- [Privacy Policy](${SITE_URL}/privacy): what the website processes
- [Terms of Use](${SITE_URL}/terms): terms and licence

## Documentation

- [Results](${docUrl("docs/RESULTS.md")}): all measured tables
- [Paper source](${docUrl("docs/paper/draft.md")}): method, results and threats to validity
- [Prior art](${docUrl("docs/research/PRIOR_ART.md")}): related work
- [Setup](${docUrl("docs/SETUP.md")}): how to install and run it
- [Usage](${docUrl("docs/USAGE.md")}): all commands and options

## Video and posts

- [${VIDEO.title}](${SITE_URL}${VIDEO.src}): ${VIDEO.description}
${POST_LINKS}

## Source and author

- [GitHub repository](${REPO_URL})
- [Release ${RELEASE_VERSION}](${RELEASE_URL}): code, saved results and paper draft
- [Tanish Poddar](https://tanisheesh.in), ${CONTACT_EMAIL}
- [Sponsor](https://github.com/sponsors/tanisheesh)
`;

export const dynamic = "force-static";

export function GET() {
  return new Response(LLMS_TXT, {
    headers: {
      "Content-Type": "text/plain; charset=utf-8",
      "Cache-Control": "public, max-age=3600",
    },
  });
}
