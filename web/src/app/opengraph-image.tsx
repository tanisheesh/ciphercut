import { ImageResponse } from "next/og";
import { OPTIONS } from "@/data/content";
import { formatSeconds, formatSsim } from "@/lib/format";
import { SITE_NAME, SITE_URL, TAGLINE } from "@/lib/site";

export const alt = `${SITE_NAME}: ${TAGLINE}`;
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

const ACCENT = "#5CC9BB";
const QUIET = "#9DB0AB";
const COLUMN = { display: "flex", flexDirection: "column", width: 173 } as const;

export default function OpengraphImage() {
  return new ImageResponse(
    <div
      style={{
        width: "100%",
        height: "100%",
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
        padding: "64px 80px",
        backgroundColor: "#0E1514",
        color: "#E4ECEA",
      }}
    >
      <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
        <div style={{ display: "flex", fontSize: 34, color: ACCENT }}>{SITE_NAME}</div>
        <div style={{ display: "flex", fontSize: 66, lineHeight: 1.1, letterSpacing: -2 }}>
          {TAGLINE}
        </div>
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
        <div style={{ display: "flex", fontSize: 26, color: QUIET }}>
          Similarity of the rebuilt photo, and time per photo, by encrypted blocks
        </div>
        <div style={{ display: "flex", borderTop: "1px solid #2B3936", paddingTop: 18 }}>
          {OPTIONS.map(({ id, ssim, seconds }) => (
            <div key={id} style={COLUMN}>
              <div style={{ display: "flex", fontSize: 26, color: ACCENT }}>
                {id === "all" ? "all" : id}
              </div>
              <div style={{ display: "flex", fontSize: 42 }}>
                {ssim === null ? "none" : formatSsim(ssim)}
              </div>
              <div style={{ display: "flex", fontSize: 26, color: QUIET }}>
                {formatSeconds(seconds)}
              </div>
            </div>
          ))}
        </div>
      </div>
      <div style={{ display: "flex", justifyContent: "space-between", fontSize: 26 }}>
        <div style={{ display: "flex", color: ACCENT }}>{new URL(SITE_URL).host}</div>
        <div style={{ display: "flex", color: QUIET }}>by Tanish Poddar</div>
      </div>
    </div>,
    size,
  );
}
