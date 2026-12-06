export const MACHINE_GENERATED_COPY = 'MACHINE-GENERATED — FOR OFFICER REVIEW';

export function StampBand({ text = MACHINE_GENERATED_COPY }: { text?: string }) {
  return (
    <div className="stamp-band" role="note">
      {text}
    </div>
  );
}
