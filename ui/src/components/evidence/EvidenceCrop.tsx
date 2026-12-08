import { useEffect, useState } from 'react';
import { fetchEvidenceCrop } from '../../api/client';

type CropState =
  | { status: 'loading' }
  | { status: 'ready'; url: string }
  | { status: 'unavailable'; message: string };

function reasonOf(error: unknown): string {
  return error instanceof Error ? error.message : 'the evidence page could not be read';
}

/** The cited page region for one value. A refusal is shown with the API's reason, never blank. */
export function EvidenceCrop({ claimId, label }: { claimId: string; label: string }) {
  const [state, setState] = useState<CropState>({ status: 'loading' });

  useEffect(() => {
    let active = true;
    let url: string | null = null;
    setState({ status: 'loading' });
    fetchEvidenceCrop(claimId)
      .then((blob) => {
        if (!active) return;
        url = URL.createObjectURL(blob);
        setState({ status: 'ready', url });
      })
      .catch((caught: unknown) => {
        if (active) setState({ status: 'unavailable', message: reasonOf(caught) });
      });
    return () => {
      active = false;
      if (url) URL.revokeObjectURL(url);
    };
  }, [claimId]);

  if (state.status === 'loading') {
    return <p className="rb-evidence__note">Loading the evidence page.</p>;
  }
  if (state.status === 'unavailable') {
    return (
      <p className="rb-evidence__note" role="status">
        Evidence page unavailable: {state.message}
      </p>
    );
  }
  return (
    <img
      className="rb-evidence__image"
      src={state.url}
      alt={`Cited page region for ${label}, with the extracted value outlined`}
    />
  );
}
