import type { Metadata } from "next";
import { CutExplorer } from "@/components/features/cut-explorer";
import { DemoVideo } from "@/components/features/demo-video";
import { ProjectPosts } from "@/components/features/project-posts";
import { ResultsTable } from "@/components/features/results-table";
import { ButtonLink } from "@/components/ui/button-link";
import { Section } from "@/components/ui/section";
import { TextLink } from "@/components/ui/text-link";
import {
  ENCRYPTION_FACTOR,
  LIMITS,
  NOISE,
  RELEASE_CONTENTS,
  SCORED_IMAGES,
  SPEEDUP,
  STEPS,
} from "@/data/content";
import { VIDEO } from "@/data/launch";
import {
  RELEASE_URL,
  RELEASE_VERSION,
  RELEASE_ZIP_URL,
  REPO_URL,
  TAGLINE,
  docUrl,
} from "@/lib/site";
import { homeJsonLd } from "@/lib/structured-data";

export const metadata: Metadata = { alternates: { canonical: "/" } };

const PARAGRAPH = "max-w-2xl leading-7 text-quiet";

export default function HomePage() {
  return (
    <main id="main" className="mx-auto w-full max-w-5xl flex-1 px-5">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(homeJsonLd).replace(/</g, "\\u003c") }}
      />

      <div className="pt-10 pb-8">
        <h1 className="max-w-3xl text-4xl leading-[1.1] font-semibold tracking-tight sm:text-5xl">
          {TAGLINE}
        </h1>
        <p className="mt-5 max-w-4xl text-lg leading-8 text-quiet">
          Running a whole network on encrypted data hides your photo from the server, but it is
          slow. Encrypting only the first blocks is faster. The server then sees what comes out of
          them. ciphercut measures how much of the photo that gives back.
        </p>
      </div>

      <section aria-label="Try each cut" className="pb-14 sm:pb-20">
        <CutExplorer />
        <div className="mt-8 flex flex-wrap gap-3">
          <ButtonLink href="#release">Get version {RELEASE_VERSION}</ButtonLink>
          <ButtonLink href={REPO_URL} variant="secondary">
            Source on GitHub
          </ButtonLink>
        </div>
      </section>

      <Section
        id="results"
        title="What does each cut leak and cost?"
        intro={`The first cuts are fast, and the server gets the photo back almost exactly. Scores are means over ${SCORED_IMAGES} test photos.`}
      >
        <ResultsTable />
        <p className={`mt-6 ${PARAGRAPH}`}>
          <TextLink href={docUrl("docs/RESULTS.md")}>All tables, with intervals</TextLink>
        </p>
      </Section>

      <Section id="choice" title="So where should you cut?">
        <div className={`space-y-4 ${PARAGRAPH}`}>
          <p>
            On this network, there is no good place. Only the cut after block 5 lowers the leak
            clearly, and its photos can still be recognised. By then most of the work of full
            encryption is done: it was {SPEEDUP.lowest} to {SPEEDUP.highest} times faster, depending
            on the round.
          </p>
          <p>
            If the server is willing to hand over its first blocks, let the client run them without
            encryption. The leak is the same, and the encrypted version of five blocks takes about{" "}
            {ENCRYPTION_FACTOR},000 times longer.
          </p>
          <p>
            Adding light noise before sending the output back helped a little. After block 4 it
            lowered the similarity from {NOISE.ssimWithout} to {NOISE.ssim}, for{" "}
            {NOISE.accuracyLoss} points of accuracy. Sending fewer channels did not help at similar
            accuracy.
          </p>
        </div>
      </Section>

      <Section id="video" title="Want the short version?" intro={VIDEO.description}>
        <DemoVideo />
      </Section>

      <Section id="method" title="How is it measured?">
        <ol className="grid gap-x-12 gap-y-8 sm:grid-cols-2">
          {STEPS.map(({ title, text }, index) => (
            <li key={title}>
              <h3 className="font-semibold">
                <span className="mr-2 text-accent">{index + 1}</span>
                {title}
              </h3>
              <p className="mt-2 leading-7 text-quiet">{text}</p>
            </li>
          ))}
        </ol>
      </Section>

      <Section id="limits" title="What do these numbers not show?">
        <ul className="max-w-3xl border-t border-line">
          {LIMITS.map((limit) => (
            <li key={limit} className="border-b border-line py-3 leading-7">
              {limit}
            </li>
          ))}
        </ul>
        <p className={`mt-6 ${PARAGRAPH}`}>
          The <TextLink href="/paper">paper</TextLink> and the{" "}
          <TextLink href={docUrl("docs/research/PRIOR_ART.md")}>prior-art check</TextLink> go into
          detail.
        </p>
      </Section>

      <Section
        id="release"
        title={`What is in version ${RELEASE_VERSION}?`}
        intro="ciphercut is a research project, not an app. The release is a fixed copy of the whole study, so that others can read, check and cite the same version. To see what it found, the demo at the top of this page is enough."
      >
        <ul className="max-w-3xl border-t border-line">
          {RELEASE_CONTENTS.map(({ name, text }) => (
            <li key={name} className="border-b border-line py-3 leading-7">
              <strong className="font-semibold">{name}.</strong> {text}
            </li>
          ))}
        </ul>
        <div className="mt-8 flex flex-wrap gap-3">
          <ButtonLink href={RELEASE_URL}>Release notes on GitHub</ButtonLink>
          <ButtonLink href={RELEASE_ZIP_URL} variant="secondary">
            Download as ZIP
          </ButtonLink>
        </div>
        <p className={`mt-6 ${PARAGRAPH}`}>
          Want to run it yourself? The{" "}
          <TextLink href={docUrl("docs/SETUP.md")}>setup guide</TextLink> has the steps for Linux
          and for Windows with WSL 2.
        </p>
      </Section>

      <Section
        id="posts"
        title="Where can I read more about it?"
        intro="The DEV article tells the whole story. The others are short posts about the same results."
      >
        <ProjectPosts />
      </Section>
    </main>
  );
}
