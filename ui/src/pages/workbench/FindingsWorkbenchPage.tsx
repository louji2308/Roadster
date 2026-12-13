import { useEffect, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import type { FindingFilter } from '../../api/client';
import type { Finding } from '../../api/types';
import { isNotRunMessage, NOT_RUN_COPY } from '../../api/workspace';
import { DocNamesProvider } from '../../api/DocNames';
import { readableText } from '../../api/labels';
import { SEVERITIES, VERDICTS, VERDICT_LABEL } from '../../design/tokens';
import type { ReviewStatus } from '../../design/tokens';
import { StatePanel } from '../../components/kit';
import { loadWorkbench } from './findingData';
import { FindingPanel, useFindingReview } from './FindingPanel';
import { FindingsTree } from './FindingsTree';
import { buildFindingTree } from './findingTree';
import { RunOverview } from './RunOverview';
import { TemplateSheet } from './route-b/TemplateSheet';
import {
  DOCUMENT_CUTS,
  documentSheet,
  overviewSheet,
  PAGE_SIZE,
  REGISTER_CUTS,
  registerSheet,
  ROW_Y,
} from './route-b/registerCopy';
import {
  findingChainage,
  findingPlace,
  MACHINE_GENERATED_BAND,
  reviewLabel,
  severityLabel,
  shortId,
} from './route-b/format';
import { useLoad } from './route-b/useLoad';

const REVIEW_FILTERS: ReviewStatus[] = ['OPEN', 'CONFIRMED', 'FOLLOW_UP', 'NOT_USEFUL', 'RESOLVED'];

function findingRules(finding: Finding): string[] {
  return finding.rule_id === 'ATTR-DRIFT' && finding.prediction_at_dpr_stage
    ? [finding.rule_id, 'PREC-AMBIGUOUS']
    : [finding.rule_id];
}

function rowMeta(finding: Finding): string {
  return `${findingRules(finding).join(' + ')}   ·   ${VERDICT_LABEL[finding.verdict]}   ·   confidence ${finding.confidence_level}`;
}

export function FindingsWorkbenchPage() {
  const [filter, setFilter] = useState<FindingFilter>({});
  const [page, setPage] = useState(0);
  const [listView, setListView] = useState(false);
  const [search, setSearch] = useSearchParams();
  const selectedId = search.get('finding');
  const state = useLoad(() => loadWorkbench(filter), JSON.stringify(filter));
  const data = state.data;
  const review = useFindingReview(() => state.reload());
  const runId = data?.runId ?? null;

  /** Moves the list into view; a filter picked from the strip at the page bottom would otherwise change something out of sight. */
  function showList() {
    window.setTimeout(() => {
      const list = document.getElementById('findings-list');
      list?.scrollIntoView({ behavior: 'smooth', block: 'start' });
      list?.focus({ preventScroll: true });
    }, 0);
  }

  function clearSelection() {
    const next = new URLSearchParams(search);
    next.delete('finding');
    setSearch(next, { replace: true });
  }

  // A selection that belongs to another run is cleared: either the run identity changed while this page
  // was open, or the identified run does not contain the selected finding.
  const seenRunId = useRef<string | null>(null);
  useEffect(() => {
    if (!runId) return;
    const previous = seenRunId.current;
    seenRunId.current = runId;
    if (previous !== null && previous !== runId && selectedId) clearSelection();
  }, [runId]);

  useEffect(() => {
    if (!data || !selectedId || !runId) return;
    if (!data.all.some((finding) => finding.id === selectedId)) clearSelection();
  }, [data, selectedId, runId]);

  if (data === undefined) {
    if (isNotRunMessage(state.error)) {
      return (
        <section className="rb-page">
          <StatePanel kind="empty" title="Not run" text={NOT_RUN_COPY} />
        </section>
      );
    }
    if (state.error) {
      return (
        <section className="rb-page">
          <section className="rb-state rb-state--alert" role="alert">
            <h2>Findings unavailable</h2>
            <p>{state.error}</p>
            <div>
              <button type="button" onClick={state.reload}>Try again</button>
            </div>
          </section>
        </section>
      );
    }
    return (
      <section className="rb-page">
        <StatePanel kind="loading" title="Loading findings" text="Reading the latest run from the API." />
      </section>
    );
  }

  if (data === null) {
    return (
      <section className="rb-page">
        <StatePanel kind="empty" title="No project loaded" text="Import a project from Intake, then run the check." />
      </section>
    );
  }

  const pages = Math.max(1, Math.ceil(data.items.length / PAGE_SIZE));
  const safePage = Math.min(page, pages - 1);
  const shown = data.items.slice(safePage * PAGE_SIZE, safePage * PAGE_SIZE + PAGE_SIZE);
  const rules = [...new Set(data.all.flatMap(findingRules))].sort();
  const register = registerSheet(data, safePage);
  const overview = overviewSheet(data);
  const documents = documentSheet(data);
  const filtered = Object.values(filter).some(Boolean);
  const tree = buildFindingTree(data.all, data.items, data.statusById);
  const selected = selectedId ? data.all.find((finding) => finding.id === selectedId) ?? null : null;
  const selectedShown = selected ? data.items.some((finding) => finding.id === selected.id) : false;
  const selectedStatus: ReviewStatus = selected ? data.statusById.get(selected.id) ?? 'OPEN' : 'OPEN';
  const selectedPlace = selected ? findingPlace(selected, data.claimsById) : null;

  function changeFilter(next: FindingFilter) {
    setPage(0);
    setFilter(next);
  }

  const tableArea = listView ? (
    <TemplateSheet sheet={10} copy={register.copy} hotspots={register.hotspots} cuts={[...REGISTER_CUTS, ...register.cuts]}>
      <ol className="rb-rows" aria-label="Findings">
        {shown.map((finding, index) => (
          <li key={finding.id} style={{ top: ROW_Y[index] - 12 }}>
            <Link
              to={`/findings/${encodeURIComponent(finding.id)}`}
              aria-label={`Open finding ${shortId(finding.id)} ${finding.rule_id}`}
            />
            <span className="rb-row__cell rb-row__id">{shortId(finding.id)}</span>
            <span className="rb-row__cell rb-row__text">{readableText(finding.observation_text, data.docNames)}</span>
            <span className="rb-row__cell rb-row__meta">{rowMeta(finding)}</span>
            <span className="rb-row__cell rb-row__chainage">{findingChainage(finding, data.claimsById)}</span>
            <span className="rb-row__cell rb-row__severity">{severityLabel(finding.severity)}</span>
            <span className="rb-row__cell rb-row__state">{reviewLabel(data.statusById.get(finding.id))}</span>
          </li>
        ))}
      </ol>
    </TemplateSheet>
  ) : (
    <div className="findings-workspace" id="findings-workspace">
      <div className="findings-workspace__tree">
        <div className="findings-workspace__head">
          <h2 className="findings-workspace__title">Findings tree</h2>
          {selected && <a className="findings-workspace__jump" href="#selected-finding">Go to selected finding</a>}
        </div>
        <p className="findings-workspace__note">
          Open means status OPEN. Follow-up is counted separately. Each finding appears once.
        </p>
        <FindingsTree tree={tree} statusById={data.statusById} selected={selected} filtered={filtered} />
      </div>

      <div className="findings-workspace__panel" id="selected-finding" aria-labelledby="selected-finding-title">
        {selected === null ? (
          <div className="findings-workspace__empty">
            <h2 id="selected-finding-title" className="findings-workspace__title">Selected finding</h2>
            <p>Choose a finding in the tree to see its evidence, its calculation where it has one, and the review controls.</p>
          </div>
        ) : (
          <>
            {!selectedShown && (
              <div className="findings-workspace__selection-notice" role="status">
                <p>This finding is outside the current filters.</p>
                <div>
                  <button type="button" onClick={() => changeFilter({})}>Clear filters</button>
                </div>
              </div>
            )}
            <h2 id="selected-finding-title" className="findings-workspace__title">
              Finding {shortId(selected.id)} · {selected.rule_id}
            </h2>
            <p className="findings-workspace__note">
              {severityLabel(selected.severity)} · {VERDICT_LABEL[selected.verdict]} · {reviewLabel(selectedStatus)}
              {' · '}
              {selectedPlace && `${selectedPlace.label} ${selectedPlace.value}`}
            </p>
            <FindingPanel
              finding={selected}
              status={selectedStatus}
              review={data.reviews.get(selected.id) ?? null}
              claimsById={data.claimsById}
              form={review}
              showBarButtons
            />
          </>
        )}
      </div>
    </div>
  );

  return (
    <DocNamesProvider names={data.docNames}>
    <section className="rb-page" aria-labelledby="workbench-title">
      <h1 id="workbench-title" className="rb-sr-only">Officer Workbench</h1>
      <div className="rb-banner" role="note">
        <span>{MACHINE_GENERATED_BAND}</span>
        <span>Data mode {data.mode}</span>
      </div>

      {state.stale && (
        <p className="rb-notice" role="status">
          Showing the last loaded findings. The refresh failed: {state.error}{' '}
          <button type="button" onClick={state.reload}>Try again</button>
        </p>
      )}

      <form className="rb-toolbar" role="search" aria-label="Filter findings" onSubmit={(e) => e.preventDefault()}>
        <label>
          Severity
          <select value={filter.severity ?? ''} onChange={(e) => changeFilter({ ...filter, severity: e.target.value || undefined })}>
            <option value="">All</option>
            {SEVERITIES.map((s) => (
              <option key={s} value={s}>{severityLabel(s)}</option>
            ))}
          </select>
        </label>
        <label>
          Verdict
          <select value={filter.verdict ?? ''} onChange={(e) => changeFilter({ ...filter, verdict: e.target.value || undefined })}>
            <option value="">All</option>
            {VERDICTS.map((v) => (
              <option key={v} value={v}>{VERDICT_LABEL[v]}</option>
            ))}
          </select>
        </label>
        <label>
          Rule
          <select value={filter.rule ?? ''} onChange={(e) => changeFilter({ ...filter, rule: e.target.value || undefined })}>
            <option value="">All</option>
            {rules.map((rule) => (
              <option key={rule} value={rule}>{rule}</option>
            ))}
          </select>
        </label>
        <label>
          Review status
          <select value={filter.status ?? ''} onChange={(e) => changeFilter({ ...filter, status: e.target.value || undefined })}>
            <option value="">All</option>
            {REVIEW_FILTERS.map((s) => (
              <option key={s} value={s}>{reviewLabel(s)}</option>
            ))}
          </select>
        </label>
        <label>
          Search
          <input
            type="search"
            placeholder="Search values"
            value={filter.q ?? ''}
            onChange={(e) => changeFilter({ ...filter, q: e.target.value || undefined })}
          />
        </label>
        <button type="button" onClick={() => changeFilter({})}>Clear filters</button>
        <button type="button" aria-pressed={listView} onClick={() => setListView((value) => !value)}>
          List view
        </button>
        {listView && (
          <>
            <span className="rb-toolbar__page">Page {safePage + 1} of {pages}</span>
            <button type="button" onClick={() => setPage(safePage - 1)} disabled={safePage === 0}>Previous</button>
            <button type="button" onClick={() => setPage(safePage + 1)} disabled={safePage >= pages - 1}>Next</button>
          </>
        )}
      </form>

      {data.all.length === 0 ? (
        <StatePanel kind="empty" title="No findings for this run" text="The latest run raised no observations." />
      ) : data.items.length === 0 && !listView ? (
        <StatePanel
          kind="empty"
          title="No findings match"
          text="Clear the filters to see every observation in the run."
          actionLabel="Clear filters"
          onAction={() => changeFilter({})}
        />
      ) : null}

      {listView || data.all.length > 0 ? (
        <div id="findings-list" tabIndex={-1}>{tableArea}</div>
      ) : null}

      <TemplateSheet sheet={8} copy={overview.copy} hotspots={overview.hotspots} overlay={overview.overlay} cuts={overview.cuts} />
      <TemplateSheet
        sheet={9}
        copy={documents.copy}
        hotspots={documents.hotspots}
        overlay={documents.overlay}
        cuts={DOCUMENT_CUTS}
      />
      <RunOverview
        overview={data.overview}
        filter={filter}
        rules={rules}
        onFilter={(next) => {
          changeFilter(next);
          showList();
        }}
      />
    </section>
    </DocNamesProvider>
  );
}

export default FindingsWorkbenchPage;
