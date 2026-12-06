import type { DataMode } from '../../design/tokens';

export interface WatermarkProps {
  mode: DataMode;
  text?: string;
}

/** Synthetic results are watermarked and never mixed with real results. */
export function Watermark({ mode, text = 'SYNTHETIC' }: WatermarkProps) {
  if (mode !== 'SYNTHETIC') return null;
  return (
    <div className="watermark" aria-hidden="true" data-mode={mode}>
      <span className="watermark__text">{text}</span>
    </div>
  );
}
