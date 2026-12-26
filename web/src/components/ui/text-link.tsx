import type { ReactNode } from "react";

export function TextLink({ href, children }: { href: string; children: ReactNode }) {
  return (
    <a href={href} className="text-ink underline decoration-accent decoration-1 underline-offset-4">
      {children}
    </a>
  );
}
