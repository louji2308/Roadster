import type { ButtonHTMLAttributes, ReactNode } from 'react';

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'filled' | 'ghost';
  size?: 'md' | 'sm';
  children: ReactNode;
}

export function Button({
  variant = 'filled',
  size = 'md',
  children,
  className,
  type = 'button',
  ...rest
}: ButtonProps) {
  const classes = ['btn', `btn--${variant}`, size === 'sm' ? 'btn--sm' : '', className]
    .filter(Boolean)
    .join(' ');
  return (
    <button type={type} className={classes} {...rest}>
      {children}
    </button>
  );
}

export interface ButtonLinkProps {
  href: string;
  variant?: 'filled' | 'ghost';
  size?: 'md' | 'sm';
  children: ReactNode;
  className?: string;
}

export function ButtonLink({
  href,
  variant = 'filled',
  size = 'md',
  children,
  className,
}: ButtonLinkProps) {
  const classes = ['btn', `btn--${variant}`, size === 'sm' ? 'btn--sm' : '', className]
    .filter(Boolean)
    .join(' ');
  return (
    <a className={classes} href={href}>
      {children}
    </a>
  );
}
