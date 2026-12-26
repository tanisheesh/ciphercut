import Image from "next/image";

/** Six photos side by side. Small screens show the first four, so that they stay readable. */
export function PhotoStrip({ src, alt }: { src: string; alt: string }) {
  return (
    <Image
      src={src}
      alt={alt}
      width={192}
      height={32}
      unoptimized
      loading="eager"
      className="photo-strip aspect-4/1 w-full object-cover object-left sm:aspect-6/1"
    />
  );
}
