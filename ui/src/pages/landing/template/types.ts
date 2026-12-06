import type { ReactNode } from 'react';

export interface TemplateShape {
  d: string;
  fill: string;
  rule: string;
}

export interface TemplateText {
  id: string;
  x: number;
  y: number;
  w: number;
  h: number;
  family: string;
  size: number;
  weight: number;
  color: string;
  text: string;
}

export interface TemplateSpec {
  height: number;
  shapes: TemplateShape[];
  texts: TemplateText[];
}

/** Replacement for a template text span, keyed by span id. `null` hides the span. */
export type TextOverrides = Record<string, ReactNode | null>;
