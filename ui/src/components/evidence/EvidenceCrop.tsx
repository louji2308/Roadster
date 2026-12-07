import { useEffect, useState, type CSSProperties } from 'react';
import { fetchEvidenceCrop } from '../../api/client';

type CropState =
  | { status: 'loading' }
  | { status: 'ready'; url: string }
  | { status: 'refused'; message: string };

const FRAME: CSSProperties = {
  background: '#ffffff',
  border: '1px solid #202722',
  borderRadius: 10,
  boxSizing: 'border-box',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  overflow: 'hidden',
  padding: 16,
};

/** The real cited page region for one claim, or the reason the server could not render it. */
export function EvidenceCrop({ claimId, style }: { claimId: string; style: CSSProperties }) {
  const [state, setState] = useState<CropState>({ status: 'loading' });

  useEffect(() => {
    let active = true;
    let objectUrl: string | null = null;
    setState({ status: 'loading' });
    fetchEvidenceCrop(claimId)
      .then((url) => {
        objectUrl = url;
        if (active) setState({ status: 'ready', url });
      })
      .catch((error: unknown) => {
        if (active) {
          setState({
            status: 'refused',
            message: error instanceof Error ? error.message : 'The crop could not be loaded.',
          });
        }
      });
    return () => {
      active = false;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [claimId]);

  if (state.status === 'ready') {
    return (
      <div className="rb-crop" style={{ ...FRAME, ...style }}>
        <img
          src={state.url}
          alt="Source page crop with the cited region outlined"
          style={{ maxWidth: '100%', maxHeight: '100%', objectFit: 'contain' }}
        />
      </div>
    );
  }
  return (
    <div className="rb-crop" style={{ ...FRAME, ...style }}>
      <p role="status" style={{ margin: 0, font: '400 14px/1.4 Inter, sans-serif', color: '#202722' }}>
        {state.status === 'loading'
          ? 'Rendering the cited page region from the package.'
          : `Crop not shown. ${state.message}`}
      </p>
    </div>
  );
}
