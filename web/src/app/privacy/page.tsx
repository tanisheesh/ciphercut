import type { Metadata } from "next";
import { LegalPage } from "@/components/ui/legal-page";
import { TextLink } from "@/components/ui/text-link";
import { CONTACT_EMAIL } from "@/lib/site";

export const metadata: Metadata = {
  title: "Privacy Policy",
  description:
    "The ciphercut website has no accounts, cookies or analytics. The tool runs on your machine and uploads nothing. This page explains hosting logs and contact.",
  alternates: { canonical: "/privacy" },
};

const SECTIONS = [
  {
    heading: "What this website collects",
    body: "Nothing that you enter, because there is nothing to enter. There are no accounts, forms, uploads, analytics or advertising trackers. The demo shows saved results and keeps your choice only in the open page.",
  },
  {
    heading: "What the tool collects",
    body: "ciphercut runs on your own machine and sends none of your data anywhere. The command ciphercut train downloads the CIFAR-10 dataset from the University of Toronto, which sees your IP address like any other website.",
  },
  {
    heading: "Hosting and third parties",
    body: "The site is hosted by Vercel, which processes technical data such as IP address, browser and time of a request to deliver and protect it. The API Docs page also loads one script from the jsDelivr network, which sees the same kind of data.",
  },
  {
    heading: "Cookies and local storage",
    body: "This website sets no cookies. The API Docs page may keep its display settings in the local storage of your browser.",
  },
  {
    heading: "Contact",
    body: (
      <>
        For questions about your data, write to{" "}
        <TextLink href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</TextLink>.
      </>
    ),
  },
];

export default function PrivacyPage() {
  return <LegalPage title="Privacy Policy" sections={SECTIONS} />;
}
