export interface MarqueeProps {
  text: string;
  repeat?: number;
}

export function Marquee({ text, repeat = 4 }: MarqueeProps) {
  const items = Array.from({ length: repeat }, (_, index) => (
    <span className="marquee__item" key={index} aria-hidden={index > 0 ? 'true' : undefined}>
      {text}
    </span>
  ));
  return (
    <div className="marquee" role="marquee" aria-label={text}>
      <div className="marquee__track">
        {items}
        <span className="marquee__item" aria-hidden="true">
          {text}
        </span>
      </div>
    </div>
  );
}
