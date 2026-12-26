import { VIDEO } from "@/data/launch";

export function DemoVideo() {
  return (
    <video
      controls
      playsInline
      preload="none"
      poster={VIDEO.poster}
      aria-label={VIDEO.title}
      className="aspect-video w-full rounded-md border border-line bg-panel"
    >
      <source src={VIDEO.src} type="video/mp4" />
    </video>
  );
}
