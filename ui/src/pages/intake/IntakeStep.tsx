import type { ReactNode } from 'react';

interface IntakeStepProps {
  label: string;
  children: ReactNode;
}

/** One intake step: a titled section. */
export function IntakeStep({ label, children }: IntakeStepProps) {
  return (
    <section className="page band--white" aria-label={label}>
      <div className="page__inner">
        <h1 className="section-title">{label}</h1>
        {children}
      </div>
    </section>
  );
}
