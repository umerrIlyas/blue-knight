/** Minimal inline SVG icons (no icon dependency). */
type P = { size?: number; className?: string };
const base = (size: number) => ({
  width: size,
  height: size,
  viewBox: "0 0 24 24",
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 1.8,
  strokeLinecap: "round" as const,
  strokeLinejoin: "round" as const,
});

export const Plus = ({ size = 16, className }: P) => (
  <svg {...base(size)} className={className}>
    <path d="M12 5v14M5 12h14" />
  </svg>
);

export const Send = ({ size = 16, className }: P) => (
  <svg {...base(size)} className={className}>
    <path d="M22 2 11 13M22 2l-7 20-4-9-9-4 20-7Z" />
  </svg>
);

export const Eye = ({ size = 15, className }: P) => (
  <svg {...base(size)} className={className}>
    <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z" />
    <circle cx="12" cy="12" r="3" />
  </svg>
);

export const Revert = ({ size = 15, className }: P) => (
  <svg {...base(size)} className={className}>
    <path d="M3 7v6h6" />
    <path d="M3.5 13a9 9 0 1 0 2.5-8.5L3 7" />
  </svg>
);

export const Trash = ({ size = 14, className }: P) => (
  <svg {...base(size)} className={className}>
    <path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6" />
  </svg>
);

export const ArrowLeft = ({ size = 15, className }: P) => (
  <svg {...base(size)} className={className}>
    <path d="M19 12H5M12 19l-7-7 7-7" />
  </svg>
);

export const Knight = ({ size = 20, className }: P) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="currentColor" className={className}>
    <path d="M7 21h11v-2H7v2Zm12.5-9.2c-.4-2.6-2-4.8-4.4-5.9l-.6-2.4-2 .8.3 1.1c-2.5-.3-5 .8-6.3 3L4 9l1 2 2-1 .8.6L6 13.5c-.6.9-1 2-1 3.1V17h13v-2c0-1.4-.2-2.2-.5-3.2Z" />
  </svg>
);
