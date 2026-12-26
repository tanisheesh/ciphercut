/** SSIM with three digits, as in docs/RESULTS.md. */
export function formatSsim(value: number): string {
  return value.toFixed(3);
}

export function formatSeconds(value: number): string {
  return `${value.toFixed(2)} s`;
}

export function formatMemory(mebibytes: number): string {
  return `${(mebibytes / 1024).toFixed(1)} GiB`;
}

export function formatPercent(share: number, digits = 1): string {
  return `${(share * 100).toFixed(digits)}%`;
}
