import type { Chart } from "../api";

// Fixed South-Indian grid: sign index -> [row, col] in a 4x4.
const GRID: Record<number, [number, number]> = {
  11: [0, 0], 0: [0, 1], 1: [0, 2], 2: [0, 3],
  10: [1, 0], 3: [1, 3],
  9: [2, 0], 4: [2, 3],
  8: [3, 0], 7: [3, 1], 6: [3, 2], 5: [3, 3],
};

const SIGN_ABBR = [
  "Ari", "Tau", "Gem", "Can", "Leo", "Vir",
  "Lib", "Sco", "Sag", "Cap", "Aqu", "Pis",
];
const PLANET_ABBR: Record<string, string> = {
  Sun: "Su", Moon: "Mo", Mars: "Ma", Mercury: "Me", Jupiter: "Ju",
  Venus: "Ve", Saturn: "Sa", Rahu: "Ra", Ketu: "Ke",
};

const FULL_SIGNS = [
  "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
  "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
];
const SIGN_INDEX: Record<string, number> = {};
FULL_SIGNS.forEach((s, i) => (SIGN_INDEX[s] = i));

export function SouthChart({ chart, title }: { chart: Chart; title: string }) {
  const cell = 84;
  const size = cell * 4;
  const ascIdx = chart.ascendant_sign_index;

  // Group bodies by sign index.
  const bySign: Record<number, string[]> = {};
  Object.values(chart.bodies).forEach((b) => {
    const idx = SIGN_INDEX[b.sign];
    (bySign[idx] ??= []).push(
      PLANET_ABBR[b.name] + (b.retrograde ? "ʳ" : "")
    );
  });

  return (
    <svg viewBox={`0 0 ${size} ${size}`} className="south-chart" role="img"
         aria-label={`${title} chart`}>
      <rect x={0} y={0} width={size} height={size} className="sc-frame" />
      {Array.from({ length: 12 }, (_, idx) => {
        const [r, c] = GRID[idx];
        const x = c * cell;
        const y = r * cell;
        const isAsc = idx === ascIdx;
        return (
          <g key={idx}>
            <rect x={x} y={y} width={cell} height={cell}
                  className={isAsc ? "sc-cell sc-asc" : "sc-cell"} />
            <text x={x + 5} y={y + 14} className="sc-sign">{SIGN_ABBR[idx]}</text>
            {isAsc && <text x={x + cell - 5} y={y + 14} className="sc-asc-tag"
                            textAnchor="end">Asc</text>}
            {(bySign[idx] ?? []).map((p, i) => (
              <text key={p} x={x + cell / 2}
                    y={y + 36 + Math.floor(i / 2) * 18}
                    dx={(i % 2 === 0 ? -1 : 1) * (bySign[idx].length > 1 ? 18 : 0)}
                    className="sc-planet" textAnchor="middle">{p}</text>
            ))}
          </g>
        );
      })}
      <text x={size / 2} y={size / 2 - 6} className="sc-title" textAnchor="middle">
        {title}
      </text>
      <text x={size / 2} y={size / 2 + 14} className="sc-subtitle" textAnchor="middle">
        Asc: {chart.ascendant_sign}
      </text>
    </svg>
  );
}
