import type { ReactNode } from 'react';
import { Watermark } from '../../components/kit';

interface IntakeStepProps {
  label: string;
  watermark?: 'SYNTHETIC';
  children: ReactNode;
}

/** One intake step: a titled section, watermarked when the data is synthetic. */
export function IntakeStep({ label, watermark, children }: IntakeStepProps) {
  return (
    <section className="page band--white" aria-label={label}>
      <div className="page__inner">
        <h1 className="section-title">{label}</h1>
        {children}
      </div>
      {watermark && <Watermark mode={watermark} />}
    </section>
  );
}
