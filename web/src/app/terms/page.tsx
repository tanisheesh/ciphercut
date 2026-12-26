import type { Metadata } from "next";
import { LegalPage } from "@/components/ui/legal-page";
import { TextLink } from "@/components/ui/text-link";
import { CONTACT_EMAIL, docUrl, REPO_URL } from "@/lib/site";

export const metadata: Metadata = {
  title: "Terms of Use",
  description:
    "Terms for the ciphercut website and tool: lawful use, research software that must not protect real data, the GPL-3.0 licence, and no warranty of any kind.",
  alternates: { canonical: "/terms" },
};

const SECTIONS = [
  {
    heading: "Use of the website",
    body: "Use the site lawfully. Do not disrupt it or try to get around its protection.",
  },
  {
    heading: "Use of the tool",
    body: "ciphercut is research software for measuring leakage and cost. Do not use it to protect real data. Its attacks are meant for your own models and public test data.",
  },
  {
    heading: "Licence",
    body: (
      <>
        The source code is at <TextLink href={REPO_URL}>github.com/tanisheesh/ciphercut</TextLink>{" "}
        under the{" "}
        <TextLink href={docUrl("LICENSE")}>GNU General Public License, version 3</TextLink>{" "}
        (GPL-3.0). The photos in the demo come from the CIFAR-10 dataset by Alex Krizhevsky, Vinod
        Nair and Geoffrey Hinton.
      </>
    ),
  },
  {
    heading: "No warranty",
    body: "The website and the tool are provided as they are, without warranty of any kind. Low measured leakage does not mean that data is protected.",
  },
  {
    heading: "Contact",
    body: (
      <>
        Send questions about these terms to{" "}
        <TextLink href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</TextLink>.
      </>
    ),
  },
];

export default function TermsPage() {
  return <LegalPage title="Terms of Use" sections={SECTIONS} />;
}
