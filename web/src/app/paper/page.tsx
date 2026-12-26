import type { Metadata } from "next";
import { ButtonLink } from "@/components/ui/button-link";
import { PAPER, PAPER_BIBTEX, PAPER_DOI_URL } from "@/data/paper";
import { SITE_URL } from "@/lib/site";
import { paperJsonLd } from "@/lib/structured-data";

// Google Scholar reads the citation tags, and only accepts a PDF from the same folder as the page.
export const metadata: Metadata = {
  title: "Paper: cost and leakage of an encrypted prefix",
  description:
    "Preprint on ciphercut: what a server can rebuild from a partly encrypted neural network, and what CKKS encryption costs at each cut. PDF, DOI and citation.",
  alternates: { canonical: "/paper" },
  other: {
    citation_title: PAPER.title,
    citation_author: "Poddar, Tanish",
    citation_publication_date: PAPER.published.replaceAll("-", "/"),
    citation_doi: PAPER.doi,
    citation_pdf_url: `${SITE_URL}${PAPER.pdf}`,
  },
};

export default function PaperPage() {
  return (
    <main id="main" className="mx-auto w-full max-w-5xl flex-1 px-5 py-14">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(paperJsonLd).replace(/</g, "\\u003c") }}
      />
      <h1 className="max-w-3xl text-3xl leading-tight font-semibold tracking-tight">
        {PAPER.title}
      </h1>
      <p className="mt-4 text-quiet">
        Tanish Poddar · <time dateTime={PAPER.published}>{PAPER.published}</time> · Preprint, not
        peer reviewed
      </p>
      <div className="mt-8 flex flex-wrap gap-3">
        <ButtonLink href={PAPER.pdf}>Read the PDF</ButtonLink>
        <ButtonLink href={PAPER_DOI_URL} variant="secondary">
          DOI {PAPER.doi}
        </ButtonLink>
      </div>
      <section className="mt-12 max-w-2xl">
        <h2 className="text-lg font-semibold">Abstract</h2>
        <p className="mt-2 leading-7 text-quiet">{PAPER.abstract}</p>
      </section>
      <section className="mt-12 max-w-2xl">
        <h2 className="text-lg font-semibold">Cite this paper</h2>
        <pre
          tabIndex={0}
          aria-label="BibTeX entry"
          className="mt-3 overflow-x-auto rounded-md border border-line bg-panel p-4 text-[13px] leading-6"
        >
          {PAPER_BIBTEX}
        </pre>
      </section>
    </main>
  );
}
