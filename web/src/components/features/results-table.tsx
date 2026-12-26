import { ValueBar } from "@/components/ui/value-bar";
import { OPTIONS } from "@/data/content";
import { formatMemory, formatSeconds, formatSsim } from "@/lib/format";

const HEAD = "py-2 font-medium";
const longest = Math.max(...OPTIONS.map(({ seconds }) => seconds));

export function ResultsTable() {
  return (
    <table className="w-full border-collapse text-left">
      <caption className="sr-only">
        Best reconstruction, time per photo and peak memory for each cut
      </caption>
      <thead>
        <tr className="border-b border-line text-sm text-quiet">
          <th scope="col" className={`${HEAD} pr-4`}>
            Encrypted
          </th>
          <th scope="col" className={`${HEAD} w-[30%] pr-4`}>
            Similarity (SSIM)
          </th>
          <th scope="col" className={`${HEAD} w-[30%] pr-4`}>
            Time per photo
          </th>
          <th scope="col" className={`${HEAD} text-right max-sm:hidden`}>
            Peak memory
          </th>
        </tr>
      </thead>
      <tbody>
        {OPTIONS.map(({ id, blocks, ssim, seconds, peakMib }) => (
          <tr key={id} className="border-b border-line align-top">
            <th scope="row" className="py-3 pr-4 font-normal">
              {blocks}
            </th>
            <td className="py-3 pr-4">
              {ssim === null ? (
                <span className="text-[15px] text-quiet">nothing revealed</span>
              ) : (
                <ValueBar label={formatSsim(ssim)} share={ssim} />
              )}
            </td>
            <td className="py-3 pr-4">
              <ValueBar label={formatSeconds(seconds)} share={seconds / longest} />
            </td>
            <td className="py-3 text-right font-mono text-[15px] whitespace-nowrap tabular-nums max-sm:hidden">
              {formatMemory(peakMib)}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
