import { VIDEO } from "@/data/launch";
import { PAPER, PAPER_DOI_URL } from "@/data/paper";
import { DESCRIPTION, RELEASE_VERSION, REPO_URL, SITE_NAME, SITE_URL } from "@/lib/site";

const AUTHOR_ID = "https://tanisheesh.in/#person";
const LICENSE = "https://www.gnu.org/licenses/gpl-3.0.html";

export const paperJsonLd = {
  "@context": "https://schema.org",
  "@type": "ScholarlyArticle",
  headline: PAPER.title,
  abstract: PAPER.abstract,
  datePublished: PAPER.published,
  creativeWorkStatus: "Preprint",
  identifier: PAPER_DOI_URL,
  url: `${SITE_URL}/paper`,
  license: "https://creativecommons.org/licenses/by/4.0/",
  author: {
    "@type": "Person",
    "@id": AUTHOR_ID,
    name: "Tanish Poddar",
    url: "https://tanisheesh.in",
    sameAs: "https://orcid.org/0009-0008-3809-4192",
  },
};

export const homeJsonLd = {
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "WebSite",
      "@id": `${SITE_URL}/#website`,
      url: SITE_URL,
      name: SITE_NAME,
      description: DESCRIPTION,
      inLanguage: "en",
      publisher: { "@id": AUTHOR_ID },
    },
    {
      "@type": "SoftwareSourceCode",
      "@id": `${SITE_URL}/#software`,
      name: SITE_NAME,
      url: SITE_URL,
      description: DESCRIPTION,
      codeRepository: REPO_URL,
      version: RELEASE_VERSION,
      programmingLanguage: "Python",
      runtimePlatform: "Linux x86-64, Python 3.12",
      license: LICENSE,
      isAccessibleForFree: true,
      author: { "@id": AUTHOR_ID },
    },
    {
      "@type": "VideoObject",
      "@id": `${SITE_URL}/#demo-video`,
      name: VIDEO.title,
      description: VIDEO.description,
      uploadDate: `${VIDEO.uploaded}T00:00:00+05:30`,
      duration: VIDEO.duration,
      contentUrl: `${SITE_URL}${VIDEO.src}`,
      thumbnailUrl: `${SITE_URL}${VIDEO.poster}`,
      publisher: { "@id": AUTHOR_ID },
    },
    {
      "@type": "Person",
      "@id": AUTHOR_ID,
      name: "Tanish Poddar",
      url: "https://tanisheesh.in",
      sameAs: [
        "https://github.com/tanisheesh",
        "https://linkedin.com/in/tanisheesh",
        "https://orcid.org/0009-0008-3809-4192",
      ],
    },
  ],
};
