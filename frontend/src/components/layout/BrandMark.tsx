type Props = { className?: string };

export function BrandMark({ className }: Props) {
  return (
    <svg
      viewBox="0 0 56 40"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      <circle
        cx="20"
        cy="20"
        r="13"
        fill="none"
        stroke="hsl(var(--ink-300))"
        strokeWidth="1.6"
      />
      <circle
        cx="34"
        cy="20"
        r="13"
        fill="none"
        stroke="hsl(var(--cta-500))"
        strokeWidth="2"
      />
      <path
        d="M27 9.5A13 13 0 0 1 27 30.5A13 13 0 0 1 27 9.5Z"
        fill="hsl(var(--cta-500) / 0.1)"
      />
      <circle cx="27" cy="20" r="1.6" fill="hsl(var(--cta-500))" />
    </svg>
  );
}
