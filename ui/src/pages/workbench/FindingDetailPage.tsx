import { useParams, useSearchParams, Link } from 'react-router-dom';
import { exportUrl } from '../../api/client';
import { DocNamesProvider } from '../../api/DocNames';
import { StatePanel } from '../../components/kit';
import { loadFindingScreen } from './findingData';
import type { FindingScreenData } from './findingData';
import { FindingPanel, useFindingReview } from './FindingPanel';
import { groupIdOf, groupLabelOf } from './findingTree';
import { TemplateSheet } from './route-b/TemplateSheet';
import { findingSheetFor } from './route-b/findingSheets';
import { MACHINE_GENERATED_BAND, REASON_OPTIONS, shortId } from './route-b/format';
import { useLoad } from './route-b/useLoad';

export interface FindingDetailPageProps {
  findingId?: string;
}

const SHEETS_WITH_ARTWORK_ACTIONS = [11, 12];

function sheetFor(screen: FindingScreenData): number {
  switch (screen.status) {
    case 'CONFIRMED':
      return 12;
    case 'FOLLOW_UP':
      return 24;
    case 'NOT_USEFUL':
      return 25;
    case 'RESOLVED':
      return 26;
    default:
      break;
  }
  switch (screen.finding.verdict) {
    case 'LEGITIMATE_DIFFERENCE':
      return 14;
    case 'AUTHORITY_CONFLICT':
      return 15;
    default:
      return 11;
  }
}

export function FindingDetailPage({ findingId }: FindingDetailPageProps) {
  const params = useParams<{ id: string }>();
  const [search] = useSearchParams();
  const id = findingId ?? params.id ?? '';
  const view = search.get('view');
  const state = useLoad(() => loadFindingScreen(id), id);
  const review = useFindingReview(() => state.reload());

  const screen = state.data;

  if (screen === undefined) {
    if (state.error) {
      return (
        <section className="rb-page">
          <section className="rb-state rb-state--alert" role="alert">
            <h2>Finding unavailable</h2>
            <p>{state.error}</p>
            <div>
              <button type="button" onClick={state.reload}>Try again</button>
            </div>
            <Link to="/workbench">Back to register</Link>
          </section>
        </section>
      );
    }
    return (
      <section className="rb-page">
        <StatePanel kind="loading" title="Loading finding" text="Reading the evidence pair." />
      </section>
    );
  }

  if (screen === null) {
    return (
      <section className="rb-page">
        <StatePanel kind="empty" title="No project loaded" text="Import a project from Intake, then run the check." />
      </section>
    );
  }

  const finding = screen.finding;
  const sheet = view === 'evidence' ? 13 : view === 'refutation' ? 30 : sheetFor(screen);
  const savedReason = review.savedReasonFor(finding.id);
  const reasonLabel = savedReason ? REASON_OPTIONS.find((option) => option.code === savedReason)?.label ?? null : null;
  const result = findingSheetFor(sheet, screen, {
    exportHref: exportUrl(screen.project.id, 'letter'),
    reasonLabel,
  });
  const showBarButtons = !SHEETS_WITH_ARTWORK_ACTIONS.includes(sheet);
  const reviewMessage = review.messageFor(finding.id);
  // The template's own region name belongs to its sample artwork; this page is named for the finding's family.
  const regionLabel = `${groupLabelOf(groupIdOf(finding))} · ${finding.rule_id}`;

  return (
    <DocNamesProvider names={screen.docNames}>
    <section className="rb-page" aria-labelledby="finding-title">
      <h1 id="finding-title" className="rb-sr-only">Finding {shortId(finding.id)} {finding.rule_id}</h1>
      <div className="rb-banner" role="note">
        <span>{MACHINE_GENERATED_BAND}</span>
        <span>Data mode {screen.mode}</span>
      </div>

      {state.stale && (
        <p className="rb-notice" role="status">
          Showing the last loaded finding. The refresh failed: {state.error}{' '}
          <button type="button" onClick={state.reload}>Try again</button>
        </p>
      )}

      {reviewMessage?.kind === 'alert' && (
        <p className="rb-notice" role="alert" data-testid="review-refusal">
          {reviewMessage.text}
        </p>
      )}

      <TemplateSheet
        label={regionLabel}
        sheet={sheet}
        copy={result.copy}
        hotspots={result.hotspots}
        overlay={result.overlay}
        cuts={result.cuts}
        onAction={(action) => review.act(finding, action)}
      />

      <FindingPanel
        finding={finding}
        status={screen.status}
        review={screen.review}
        claimsById={screen.claimsById}
        form={review}
        showBarButtons={showBarButtons}
        announce={false}
      />
    </section>
    </DocNamesProvider>
  );
}

export default FindingDetailPage;
