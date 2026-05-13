type Slice = { label: string; value: number; color?: string };

type Props = {
  data: Slice[];
  size?: number;
};

const DEFAULT_PALETTE = [
  "#3b82f6",
  "#f59e0b",
  "#10b981",
  "#ef4444",
  "#8b5cf6",
  "#06b6d4",
];

const RAD = Math.PI / 180;

function polar(cx: number, cy: number, r: number, deg: number): [number, number] {
  return [cx + r * Math.cos((deg - 90) * RAD), cy + r * Math.sin((deg - 90) * RAD)];
}

function arcPath(
  cx: number,
  cy: number,
  rOuter: number,
  rInner: number,
  startDeg: number,
  endDeg: number,
): string {
  const large = endDeg - startDeg > 180 ? 1 : 0;
  const [x1, y1] = polar(cx, cy, rOuter, startDeg);
  const [x2, y2] = polar(cx, cy, rOuter, endDeg);
  const [x3, y3] = polar(cx, cy, rInner, endDeg);
  const [x4, y4] = polar(cx, cy, rInner, startDeg);
  return `M ${x1} ${y1} A ${rOuter} ${rOuter} 0 ${large} 1 ${x2} ${y2} L ${x3} ${y3} A ${rInner} ${rInner} 0 ${large} 0 ${x4} ${y4} Z`;
}

export function DonutChart({ data, size = 200 }: Props) {
  const nonZero = data.filter((d) => d.value > 0);
  const total = nonZero.reduce((s, d) => s + d.value, 0);
  if (nonZero.length === 0 || total === 0) {
    return (
      <div
        data-testid="donut-chart-empty"
        className="text-xs text-slate-500 text-center py-10"
      >
        데이터 없음
      </div>
    );
  }
  const cx = size / 2;
  const cy = size / 2;
  const rOuter = size / 2 - 4;
  const rInner = rOuter * 0.6;

  let cursor = 0;
  const slices = nonZero.map((d, i) => {
    const angle = (d.value / total) * 360;
    const start = cursor;
    const end = cursor + angle;
    cursor = end;
    const color = d.color ?? DEFAULT_PALETTE[i % DEFAULT_PALETTE.length]!;
    return { d, angle, start, end, color };
  });

  return (
    <svg
      data-testid="donut-chart"
      width={size}
      height={size}
      viewBox={`0 0 ${size} ${size}`}
      role="img"
      aria-label="API 별 비용 분포"
    >
      {slices.map((s, i) => (
        <path
          key={s.d.label}
          d={arcPath(cx, cy, rOuter, rInner, s.start, s.end)}
          fill={s.color}
          data-slice={s.d.label}
          data-angle={s.angle.toFixed(4)}
          data-index={i}
        />
      ))}
    </svg>
  );
}
