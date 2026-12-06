import type { StickerName, StickerTone } from '../../design/tokens';

export interface StickerProps {
  name: StickerName;
  tone?: StickerTone;
  size?: 'sm' | 'md' | 'lg';
  label?: string;
}

const DEFAULT_LABEL: Record<StickerName, string> = {
  'road-sign': 'Road sign sticker',
  bridge: 'Bridge sticker',
  culvert: 'Culvert sticker',
  'km-stone': 'Kilometre stone sticker',
  cone: 'Traffic cone sticker',
  magnifier: 'Magnifier sticker',
  checkmark: 'Verified checkmark sticker',
  scales: 'Scales of precedence sticker',
};

function Glyph({ name }: { name: StickerName }) {
  const common = {
    fill: 'none',
    stroke: 'currentColor',
    strokeWidth: 3,
    strokeLinecap: 'round' as const,
    strokeLinejoin: 'round' as const,
  };
  switch (name) {
    case 'road-sign':
      return (
        <svg viewBox="0 0 48 48" aria-hidden="true">
          <path d="M24 5 44 41H4Z" {...common} />
          <path d="M24 17v12M24 34v.5" {...common} />
        </svg>
      );
    case 'bridge':
      return (
        <svg viewBox="0 0 48 48" aria-hidden="true">
          <path d="M5 34h38M8 34c0-11 7-19 16-19s16 8 16 19" {...common} />
          <path d="M16 34V22M24 34V17M32 34V22" {...common} />
        </svg>
      );
    case 'culvert':
      return (
        <svg viewBox="0 0 48 48" aria-hidden="true">
          <path d="M5 39h38M9 39V17h30v22" {...common} />
          <circle cx="24" cy="29" r="7" {...common} />
        </svg>
      );
    case 'km-stone':
      return (
        <svg viewBox="0 0 48 48" aria-hidden="true">
          <path d="M15 43V13l9-6 9 6v30" {...common} />
          <path d="M20 20h8M20 27h8M24 15v.5" {...common} />
        </svg>
      );
    case 'cone':
      return (
        <svg viewBox="0 0 48 48" aria-hidden="true">
          <path d="M24 6 36 40H12Z" {...common} />
          <path d="M19 24h10M17 31h14" {...common} />
          <path d="M8 43h32" {...common} />
        </svg>
      );
    case 'magnifier':
      return (
        <svg viewBox="0 0 48 48" aria-hidden="true">
          <circle cx="21" cy="21" r="12" {...common} />
          <path d="M30 30l10 10" {...common} />
        </svg>
      );
    case 'checkmark':
      return (
        <svg viewBox="0 0 48 48" aria-hidden="true">
          <path d="M10 25l9 9 19-20" {...common} />
        </svg>
      );
    case 'scales':
      return (
        <svg viewBox="0 0 48 48" aria-hidden="true">
          <path d="M24 7v34M12 41h24M10 13h28M24 7l-14 6M24 7l14 6" {...common} />
          <path d="M4 27a6 6 0 0 0 12 0L10 13ZM32 27a6 6 0 0 0 12 0L38 13Z" {...common} />
        </svg>
      );
  }
}

export function Sticker({ name, tone = 'blue', size = 'md', label }: StickerProps) {
  const classes = ['sticker', `sticker--${tone}`, size === 'sm' ? 'sticker--sm' : '', size === 'lg' ? 'sticker--lg' : '']
    .filter(Boolean)
    .join(' ');
  return (
    <span className={classes} role="img" aria-label={label ?? DEFAULT_LABEL[name]}>
      <Glyph name={name} />
    </span>
  );
}
