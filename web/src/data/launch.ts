export const VIDEO = {
  src: "/ciphercut-demo.mp4",
  poster: "/ciphercut-demo.jpg",
  title: "ciphercut in 20 seconds",
  description:
    "What a server can rebuild from a partly encrypted network, and how long the encryption takes at each cut. The video has music and no speech.",
  uploaded: "2026-12-27",
  duration: "PT20S",
} as const;

export const POSTS = [
  {
    site: "DEV",
    href: "https://dev.to/tanisheesh/i-encrypted-part-of-a-neural-network-the-photos-still-leaked-4408",
  },
  {
    site: "LinkedIn",
    href: "https://www.linkedin.com/feed/update/urn:li:share:7542647163873587200",
  },
  { site: "X", href: "https://x.com/tanisheeshh/status/2136885749224230970" },
  { site: "Threads", href: "https://www.threads.com/@tanisheesh/post/Dha7JgmEQiE" },
  {
    site: "Bluesky",
    href: "https://bsky.app/profile/tanisheesh.bsky.social/post/3n5lkli3mik2a",
  },
  { site: "Mastodon", href: "https://mastodon.social/@tanisheesh/117853611472073475" },
  { site: "Reddit", href: "https://www.reddit.com/user/tanisheesh/comments/1yu621o" },
] as const;
