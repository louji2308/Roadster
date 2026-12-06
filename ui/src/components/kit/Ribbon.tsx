import { useId } from 'react';

export interface RibbonProps {
  label?: string;
}

/**
 * Flat-colour SVG ribbon with a grain overlay (feTurbulence), never a gradient.
 * Used only behind display type on landing / section banners.
 */
export function Ribbon({ label = 'Roadster' }: RibbonProps) {
  const grainId = `grain-${useId().replace(/:/g, '')}`;
  return (
    <svg className="ribbon" viewBox="0 0 560 200" role="img" aria-label={`${label} ribbon`}>
      <defs>
        <filter id={grainId} x="-5%" y="-5%" width="110%" height="110%">
          <feTurbulence type="fractalNoise" baseFrequency="0.75" numOctaves="3" seed="4" result="noise" />
          <feColorMatrix in="noise" type="saturate" values="0" result="mono" />
          <feComponentTransfer in="mono" result="specks">
            <feFuncA type="linear" slope="0.7" intercept="0" />
          </feComponentTransfer>
          <feComposite in="specks" in2="SourceGraphic" operator="in" />
        </filter>
      </defs>
      <path
        className="ribbon__fill"
        d="M18 44h430l-26 54h104l-72 58H150l30-58H18Z"
      />
      <path
        className="ribbon__ink"
        d="M18 44h430l-26 54h104l-72 58H150l30-58H18Z"
        fill="none"
        strokeWidth="3"
      />
      <path
        className="ribbon__grain"
        d="M18 44h430l-26 54h104l-72 58H150l30-58H18Z"
        filter={`url(#${grainId})`}
      />
    </svg>
  );
}
