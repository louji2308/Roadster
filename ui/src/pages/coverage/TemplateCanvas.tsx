import type { CSSProperties, ReactNode } from 'react';

export const TEMPLATE_WIDTH = 1440;
export const TEMPLATE_TOP = 100;
export const MACHINE_GENERATED_COPY = 'MACHINE-GENERATED — FOR OFFICER REVIEW';

export const LINK_STYLE: CSSProperties = { color: 'inherit', textDecoration: 'none' };

export type TextFamily = 'mono' | 'grotesk' | 'bowlby' | 'lilita' | 'happy';

const FAMILY: Record<TextFamily, string> = {
  mono: "'IBM Plex Mono', sans-serif",
  grotesk: "'Hanken Grotesk', sans-serif",
  bowlby: "'Bowlby One', sans-serif",
  lilita: "'Lilita One', 'Bowlby One', sans-serif",
  happy: "'Happy Monkey', sans-serif",
};

export interface LiveTextProps {
  x: number;
  y: number;
  w: number;
  h: number;
  family: TextFamily;
  size: number;
  weight: number;
  color: string;
  children: ReactNode;
}

export function LiveText({ x, y, w, h, family, size, weight, color, children }: LiveTextProps) {
  const style: CSSProperties = {
    position: 'absolute',
    left: x,
    top: y,
    width: w,
    height: h,
    fontFamily: FAMILY[family],
    fontSize: size,
    fontWeight: weight,
    color,
    lineHeight: 1,
    whiteSpace: 'pre',
    overflow: 'visible',
  };
  return (
    <span className="live-text" style={style}>
      {children}
    </span>
  );
}

export interface StaticShape {
  fill: string;
  d: string;
}

export function TemplateCanvas({
  height,
  shapes,
  overlay,
  children,
}: {
  height: number;
  shapes: ReadonlyArray<StaticShape>;
  overlay?: ReactNode;
  children: ReactNode;
}) {
  return (
    <div className="template-canvas" style={{ position: 'relative', width: TEMPLATE_WIDTH, height: height - TEMPLATE_TOP, overflow: 'hidden', background: '#faf8f3' }}>
      <div style={{ position: 'absolute', left: 0, top: -TEMPLATE_TOP, width: TEMPLATE_WIDTH, height }}>
        <svg xmlns="http://www.w3.org/2000/svg" width={TEMPLATE_WIDTH} height={height} viewBox={`0 0 ${TEMPLATE_WIDTH} ${height}`} aria-hidden="true" style={{ position: 'absolute', left: 0, top: 0 }}>
          {shapes.map((shape, index) => (
            <path key={index} fill={shape.fill} fillRule="nonzero" d={shape.d} />
          ))}
          {overlay}
        </svg>
        {children}
      </div>
    </div>
  );
}
