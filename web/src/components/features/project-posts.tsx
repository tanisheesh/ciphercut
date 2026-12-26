import { TextLink } from "@/components/ui/text-link";
import { POSTS } from "@/data/launch";

export function ProjectPosts() {
  return (
    <ul className="flex flex-wrap gap-x-6 gap-y-3">
      {POSTS.map(({ site, href }) => (
        <li key={site}>
          <TextLink href={href}>Read it on {site}</TextLink>
        </li>
      ))}
    </ul>
  );
}
