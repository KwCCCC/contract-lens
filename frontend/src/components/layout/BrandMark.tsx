type Props = { className?: string };

export function BrandMark({ className }: Props) {
  return (
    <svg
      viewBox="0 0 40 40"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      <rect
        x="6"
        y="4"
        width="22"
        height="28"
        rx="2"
        fill="hsl(var(--paper))"
        stroke="hsl(var(--ink-700))"
        strokeWidth="1.5"
      />
      <line x1="10" y1="11" x2="24" y2="11" stroke="hsl(var(--ink-300))" strokeWidth="1.5" strokeLinecap="round" />
      <line x1="10" y1="16" x2="22" y2="16" stroke="hsl(var(--ink-300))" strokeWidth="1.5" strokeLinecap="round" />
      <line x1="10" y1="21" x2="20" y2="21" stroke="hsl(var(--ink-300))" strokeWidth="1.5" strokeLinecap="round" />
      <circle
        cx="26"
        cy="26"
        r="7"
        fill="hsl(var(--paper))"
        stroke="hsl(var(--cta-500))"
        strokeWidth="2.5"
      />
      <line
        x1="31.5"
        y1="31.5"
        x2="36"
        y2="36"
        stroke="hsl(var(--cta-500))"
        strokeWidth="2.5"
        strokeLinecap="round"
      />
    </svg>
  );
}
