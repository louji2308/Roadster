import type { CSSProperties, ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { TEMPLATE_SHEETS } from './templateSheets';
import type { TemplateSpan } from './templateSheets';
import { NOT_REPORTED } from './format';
import { isStructuralLabel, labelKey } from './templateLabels';
import './route-b.css';

/** The template's 95px header band is replaced by the application shell header. */
export const APP_HEADER_CUT = 95;

/** Spans above this y are the template's header and navigation, which the application shell replaces. */
const CHROME_BELOW_Y = 150;

/**
 * Text for a span the sheet does not bind: its structural label, or "not reported" for any other
 * template copy. Null hides the span (template-only chrome and sample-only footers).
 */
export function unboundText(span: TemplateSpan): string | null {
  const [, y, , , , , , , text] = span;
  if (y < CHROME_BELOW_Y || text === null) return null;
  return isStructuralLabel(text) ? labelKey(text) : NOT_REPORTED;
}

export type CopyValue =
  | string
  | null
  | { text: string; width?: number; family?: string; weight?: number; size?: number };
/** Copy keyed by the span's template position, "x,y". `null` hides the span. */
export type CopyMap = Record<string, CopyValue>;

export type HotspotAction = 'confirm' | 'followUp' | 'notUseful' | 'resolved';

export interface Hotspot {
  key: string;
  x: number;
  y: number;
  w: number;
  h: number;
  label: string;
  to?: string;
  href?: string;
  action?: HotspotAction;
  disabled?: boolean;
}

const FONT_STACK: Record<string, string> = {
  'Bowlby One': "'Bowlby One', sans-serif",
  'Happy Monkey': "'Happy Monkey', sans-serif",
  'Hanken Grotesk': "'Hanken Grotesk', Arial, sans-serif",
  'IBM Plex Mono': "'IBM Plex Mono', monospace",
  'Lilita One': "'Lilita One', 'Happy Monkey', sans-serif",
  'Abril Fatface': "'Bowlby One', sans-serif",
  Caladea: "'Hanken Grotesk', Arial, sans-serif",
};

export function spanKey(span: TemplateSpan): string {
  return `${span[0]},${span[1]}`;
}

/** A template-space rectangle that is removed from the sheet: its artwork is covered and its text is not drawn. */
export interface CutRect {
  x: number;
  y: number;
  w: number;
  h: number;
  /** The colour of the card the cut sits on; the page background when omitted. */
  fill?: string;
}

function inCut(span: TemplateSpan, cuts: CutRect[]): boolean {
  const [x, y] = span;
  return cuts.some((cut) => x >= cut.x && x < cut.x + cut.w && y >= cut.y && y < cut.y + cut.h);
}

interface SheetProps {
  sheet: number;
  copy?: CopyMap;
  hotspots?: Hotspot[];
  onAction?: (action: NonNullable<Hotspot['action']>) => void;
  /** Rendered inside the artboard's coordinate space (for example, a list of rows). */
  children?: ReactNode;
  /** Template-space y ranges to hide (for example, sample-only artwork regions). */
  overlay?: ReactNode;
  /** Template-only artwork and text removed from the sheet (for example, decorative placeholders). */
  cuts?: CutRect[];
  /** The region's accessible name. The template's own label names sample artwork, so a page that has its own name passes it. */
  label?: string;
}

export function TemplateSheet({ sheet, copy = {}, hotspots = [], onAction, children, overlay, cuts = [], label }: SheetProps) {
  const data = TEMPLATE_SHEETS[sheet];
  return (
    <div
      className="rb-window"
      role="region"
      aria-label={label ?? data.label}
      data-sheet={sheet}
      style={{ height: data.height - APP_HEADER_CUT }}
    >
      <div className="rb-sheet" style={{ height: data.height, top: -APP_HEADER_CUT }}>
        <svg
          className="rb-art"
          width={1440}
          height={data.height}
          viewBox={`0 0 1440 ${data.height}`}
          aria-hidden="true"
          focusable="false"
          dangerouslySetInnerHTML={{ __html: data.art }}
        />
        {data.spans.map((span, index) => (
          inCut(span, cuts) ? null : <SheetText key={index} span={span} copy={copy[spanKey(span)]} />
        ))}
        {cuts.map((cut) => (
          <div
            key={`${cut.x},${cut.y}`}
            aria-hidden="true"
            style={{ position: 'absolute', left: cut.x, top: cut.y, width: cut.w, height: cut.h, background: cut.fill ?? 'var(--paper)' }}
          />
        ))}
        {overlay}
        {children}
        {hotspots.map((spot) => (
          <HotspotControl key={spot.key} spot={spot} onAction={onAction} />
        ))}
      </div>
    </div>
  );
}

function SheetText({ span, copy }: { span: TemplateSpan; copy: CopyValue | undefined }) {
  if (copy === null) return null;
  const [x, y, , h, family, size, weight, color] = span;
  const raw = copy === undefined ? unboundText(span) : typeof copy === 'string' ? copy : copy.text;
  if (raw === null) return null;
  // A line break inside a value (a table cell that wrapped in the PDF) would print as a second line on a one-line sheet.
  const content = raw.replace(/\s*[\r\n]+\s*/g, ' ').trim();
  const style: CSSProperties = {
    left: x,
    top: y,
    height: h,
    fontFamily: FONT_STACK[family] ?? family,
    fontSize: size,
    fontWeight: weight,
    color,
  };
  if (copy && typeof copy !== 'string') {
    if (copy.family) style.fontFamily = FONT_STACK[copy.family] ?? copy.family;
    if (copy.weight) style.fontWeight = copy.weight;
    if (copy.size) {
      style.fontSize = copy.size;
      style.lineHeight = `${h}px`;
    }
    if (copy.width) {
      style.width = copy.width;
      style.overflow = 'hidden';
      style.textOverflow = 'ellipsis';
      style.display = 'block';
    }
  }
  return (
    <span
      className="rb-text"
      style={style}
      title={copy && typeof copy !== 'string' && copy.width ? content : undefined}
    >
      {content}
    </span>
  );
}

function HotspotControl({
  spot,
  onAction,
}: {
  spot: Hotspot;
  onAction?: (action: NonNullable<Hotspot['action']>) => void;
}) {
  // A pill-shaped control gets a pill-shaped hover, so the hover tint follows the drawn button.
  const style: CSSProperties = { left: spot.x, top: spot.y, width: spot.w, height: spot.h, borderRadius: spot.h <= 64 ? spot.h / 2 : 10 };
  if (spot.to && !spot.disabled) {
    return <Link className="rb-hotspot" style={style} to={spot.to} aria-label={spot.label} />;
  }
  if (spot.href && !spot.disabled) {
    return <a className="rb-hotspot" style={style} href={spot.href} aria-label={spot.label} />;
  }
  if (spot.action) {
    const action = spot.action;
    return (
      <button
        type="button"
        className="rb-hotspot"
        style={style}
        aria-label={spot.label}
        disabled={spot.disabled}
        onClick={() => onAction?.(action)}
      />
    );
  }
  return <span className="rb-hotspot rb-hotspot--off" style={style} aria-label={spot.label} />;
}
