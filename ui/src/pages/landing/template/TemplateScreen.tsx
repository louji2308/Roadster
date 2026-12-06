import type { ReactNode } from 'react';
import type { DataMode } from '../../../design/tokens';
import { Watermark } from '../../../components/kit';
import { bindSampleCopy, useTemplateData } from '../../../design/templateData';
import type { TemplateSpec, TextOverrides } from './types';
import './template.css';

/** The mode word is never shown in a template band. */
const HIDDEN_TEXT = 'SYNTHETIC DEMONSTRATION';

export interface TemplateScreenProps {
  id?: string;
  label: string;
  spec: TemplateSpec;
  text?: TextOverrides;
  mode?: DataMode;
  /** landing: no dark band; the drawing sits under the nav with equal gaps (see template.css). */
  layout?: 'landing';
  children?: ReactNode;
}

export function TemplateScreen({ id, label, spec, text = {}, mode, layout, children }: TemplateScreenProps) {
  const data = useTemplateData();
  const drawing = (
    <>
      <svg
        className="tpl-screen__drawing"
        width={1440}
        height={spec.height}
        viewBox={`0 0 1440 ${spec.height}`}
        aria-hidden="true"
        focusable="false"
      >
        {spec.shapes.map((shape, index) => (
          <path key={index} d={shape.d} fill={shape.fill} fillRule={shape.rule === 'evenodd' ? 'evenodd' : 'nonzero'} />
        ))}
      </svg>
      <div className="tpl-screen__text">
        {spec.texts.map((item) => {
          const override = text[item.id];
          if (override === null) return null;
          if (override === undefined && item.text === HIDDEN_TEXT) return null;
          return (
            <span
              key={item.id}
              className="tpl-text"
              style={{
                left: item.x,
                top: item.y,
                width: item.w,
                height: item.h,
                fontFamily: `'${item.family}', sans-serif`,
                fontSize: item.size,
                fontWeight: item.weight,
                color: item.color,
              }}
            >
              {override === undefined ? bindSampleCopy(item.text, data) : override}
            </span>
          );
        })}
      </div>
      {layout && children}
    </>
  );
  return (
    <section
      id={id}
      className={layout ? `tpl-screen tpl-screen--${layout}` : 'tpl-screen'}
      aria-label={label}
      style={{ height: spec.height }}
    >
      {layout ? (
        <div className="tpl-screen__clip">
          <div className="tpl-screen__shift" style={{ height: spec.height }}>
            {drawing}
          </div>
        </div>
      ) : (
        drawing
      )}
      <div
        className={layout ? `tpl-screen__chrome tpl-screen__chrome--${layout}` : 'tpl-screen__chrome'}
        aria-hidden="true"
      />
      {!layout && children}
      {mode && <Watermark mode={mode} />}
    </section>
  );
}
