import type { ReactNode } from 'react';

export interface CardProps {
  title?: ReactNode;
  eyebrow?: ReactNode;
  tone?: 'paper' | 'sky' | 'gray' | 'lavender' | 'sunburst' | 'ink';
  size?: 'sm' | 'md' | 'lg';
  footnote?: ReactNode;
  children: ReactNode;
  className?: string;
}

const TONE_CLASS: Record<NonNullable<CardProps['tone']>, string> = {
  paper: '',
  sky: 'card--sky',
  gray: 'card--gray',
  lavender: 'card--lavender',
  sunburst: 'card--sunburst',
  ink: 'card--ink',
};

export function Card({
  title,
  eyebrow,
  tone = 'paper',
  size = 'md',
  footnote,
  children,
  className,
}: CardProps) {
  const classes = [
    'card',
    TONE_CLASS[tone],
    size === 'sm' ? 'card--sm' : '',
    size === 'lg' ? 'card--lg' : '',
    className,
  ]
    .filter(Boolean)
    .join(' ');
  return (
    <section className={classes}>
      {(title || eyebrow) && (
        <header className="card__head">
          <div className="kit-stack">
            {eyebrow && <span className="eyebrow">{eyebrow}</span>}
            {title && <h3 className="card__title">{title}</h3>}
          </div>
        </header>
      )}
      <div className="card__body">{children}</div>
      {footnote && <footer className="card__foot">{footnote}</footer>}
    </section>
  );
}
