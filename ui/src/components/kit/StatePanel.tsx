import { Button } from './Button';

export type StateKind = 'loading' | 'empty' | 'error';

export interface StatePanelProps {
  kind: StateKind;
  title: string;
  text: string;
  actionLabel?: string;
  onAction?: () => void;
}

const TITLE_PREFIX: Record<StateKind, string> = {
  loading: 'Working',
  empty: 'Nothing here yet',
  error: 'Action needed',
};

export function StatePanel({ kind, title, text, actionLabel, onAction }: StatePanelProps) {
  return (
    <section
      className={`state-panel state-panel--${kind}`}
      data-state={kind}
      aria-live={kind === 'loading' ? 'polite' : undefined}
      aria-busy={kind === 'loading' ? 'true' : undefined}
    >
      <span className="eyebrow">{TITLE_PREFIX[kind]}</span>
      <h3 className="state-panel__title">{title}</h3>
      <p className="state-panel__text">{text}</p>
      {actionLabel && onAction && (
        <Button variant={kind === 'error' ? 'filled' : 'ghost'} size="sm" onClick={onAction}>
          {actionLabel}
        </Button>
      )}
    </section>
  );
}
