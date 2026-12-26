"use client";

import { Lock } from "lucide-react";
import { useState } from "react";
import { PhotoStrip } from "@/components/ui/photo-strip";
import { AVERAGE_IMAGE_SSIM, DEFAULT_OPTION, OPTIONS } from "@/data/content";
import { formatSeconds, formatSsim } from "@/lib/format";

const STRIP_LABEL = "mb-1.5 text-sm text-quiet";

export function CutExplorer() {
  const [selectedId, setSelectedId] = useState(DEFAULT_OPTION);
  const selectedIndex = OPTIONS.findIndex(({ id }) => id === selectedId);
  const selected = OPTIONS[selectedIndex];
  if (!selected) return null;

  return (
    <div>
      <fieldset>
        <legend className="mb-3 font-medium">Encrypt the network up to block</legend>
        <div className="grid grid-cols-6 overflow-hidden rounded-md border border-line">
          {OPTIONS.map(({ id }, index) => {
            const encrypted = index <= selectedIndex;
            return (
              <label
                key={id}
                className={`relative flex min-h-14 cursor-pointer items-center justify-center gap-2 border-line text-lg font-medium transition-colors not-first:border-l has-focus-visible:z-10 has-focus-visible:outline-2 has-focus-visible:-outline-offset-4 has-focus-visible:outline-current ${
                  encrypted ? "bg-accent text-accent-ink" : "bg-panel text-ink hover:bg-line"
                }`}
              >
                <input
                  type="radio"
                  name="cut"
                  value={id}
                  checked={id === selectedId}
                  onChange={() => setSelectedId(id)}
                  className="sr-only"
                />
                {encrypted ? (
                  <Lock aria-hidden="true" size={16} strokeWidth={1.75} className="max-sm:hidden" />
                ) : null}
                {id === "all" ? "All" : id}
              </label>
            );
          })}
        </div>
      </fieldset>

      <div className="mt-5 grid gap-4">
        <figure>
          <figcaption className={STRIP_LABEL}>Photos on the client</figcaption>
          <PhotoStrip
            src="/rebuilt/original.webp"
            alt="Test photos from CIFAR-10, among them a ship, a bird and a rider on a horse"
          />
        </figure>
        <figure>
          <figcaption className={STRIP_LABEL}>What the server can rebuild</figcaption>
          {selected.picture ? (
            <PhotoStrip
              src={selected.picture}
              alt={`The same photos, rebuilt by the attack from the output of block ${selected.id}`}
            />
          ) : (
            <p className="flex aspect-4/1 items-center justify-center bg-panel px-5 text-center text-quiet sm:aspect-6/1">
              Nothing to attack: the server only handles ciphertext.
            </p>
          )}
        </figure>
      </div>

      <p aria-live="polite" className="mt-5 text-lg leading-8">
        {selected.ssim === null ? (
          <>
            Encrypting everything takes{" "}
            <strong className="font-semibold">{formatSeconds(selected.seconds)}</strong> per photo.
          </>
        ) : (
          <>
            Similarity to the real photo:{" "}
            <strong className="font-semibold">{formatSsim(selected.ssim)}</strong>. Time per photo:{" "}
            <strong className="font-semibold">{formatSeconds(selected.seconds)}</strong>.
          </>
        )}
      </p>
      <p className="mt-1 max-w-2xl text-sm leading-6 text-quiet">
        Similarity is mean SSIM: 1 is an exact copy, and always guessing the average photo scores{" "}
        {formatSsim(AVERAGE_IMAGE_SSIM)}.
      </p>
    </div>
  );
}
