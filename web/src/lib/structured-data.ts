import { DESCRIPTION, RELEASE_VERSION, REPO_URL, SITE_NAME, SITE_URL } from "@/lib/site";

const AUTHOR_ID = "https://tanisheesh.in/#person";
const LICENSE = "https://www.gnu.org/licenses/gpl-3.0.html";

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
