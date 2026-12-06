import type { ReactNode } from 'react';
import type { DataMode } from '../../../design/tokens';
import { Watermark } from '../../../components/kit';
import { bindSampleCopy, useTemplateData } from '../../../design/templateData';
import type { TemplateSpec, TextOverrides } from './types';
import './template.css';

export interface TemplateScreenProps {
  id?: string;
  label: string;
  spec: TemplateSpec;
  text?: TextOverrides;
  mode?: DataMode;
  children?: ReactNode;
}

export function TemplateScreen({ id, label, spec, text = {}, mode, children }: TemplateScreenProps) {
  const data = useTemplateData();
  return (
    <section id={id} className="tpl-screen" aria-label={label} style={{ height: spec.height }}>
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
      <div className="tpl-screen__chrome" aria-hidden="true" />
      {children}
      {mode && <Watermark mode={mode} />}
    </section>
  );
}
