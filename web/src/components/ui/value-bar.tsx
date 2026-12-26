interface ValueBarProps {
  label: string;
  /** Between 0 and 1. */
  share: number;
}

/** A number with a bar below it. The bar repeats the number, so it is hidden from screen readers. */
export function ValueBar({ label, share }: ValueBarProps) {
  return (
    <>
      <span className="font-mono text-[15px] whitespace-nowrap tabular-nums">{label}</span>
      <span aria-hidden="true" className="mt-1.5 block h-1.5 bg-panel">
        <span className="block h-full bg-accent" style={{ width: `${share * 100}%` }} />
      </span>
    </>
  );
}
