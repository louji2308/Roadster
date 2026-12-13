import type { Anchor, Claim, Finding } from '../../api/types';
import { anchorDocument, anchorText, NOT_REPORTED } from './route-b/format';
import { canonicalFamily } from './findingTree';
import './findingCalculation.css';

/** Families whose finding is an arithmetic or length calculation over its operands. */
export const CALCULATION_FAMILIES: ReadonlySet<string> = new Set(['DERIVATION', 'ARITH-TOTAL', 'BOQ-QTY-LENGTH']);

export function isCalculation(finding: Finding): boolean {
  return CALCULATION_FAMILIES.has(canonicalFamily(finding));
}

/** "quantity" from "quantity_m", and a plain label for any attribute the run names. */
function humanize(attribute: string): string {
  const words = attribute.replace(/[_-]+/g, ' ').trim().toLowerCase();
  return words ? words.charAt(0).toUpperCase() + words.slice(1) : '';
}

function operandLabel(claim: Claim | undefined, index: number): string {
  const attribute = claim?.attribute ? humanize(claim.attribute) : '';
  const key = claim?.entity_key ?? '';
  if (!attribute && !key) return `Operand ${index + 1}`;
  return [`Operand ${index + 1}`, attribute, key].filter(Boolean).join(' · ');
}

/** The box or cell the run recorded for this operand, or null when it recorded none. */
export function recordedPlace(anchor: Anchor | undefined): string | null {
  if (!anchor) return null;
  const location = anchor.location;
  if ('sheet' in location) {
    return location.cell ? `${location.sheet} · cell ${location.cell}` : null;
  }
  if ('page' in location) {
    const box = Array.isArray(location.bbox) && location.bbox.length === 4 ? location.bbox : null;
    return box ? `p. ${location.page} · box ${box.join(', ')}` : null;
  }
  return null;
}

/** The refusal the run gave for an operand, from the claim, or "not reported". */
function refusalOf(claim: Claim | undefined): string {
  if (claim?.reason) return claim.reason;
  if (claim?.empty_state) return `No value read (${claim.empty_state.toLowerCase()})`;
  return NOT_REPORTED;
}

/**
 * The calculation as the run recorded it: the comparison statement, the rounding basis when
 * reported, and each operand labelled with the box or cell it was read from. An operand without
 * a recorded place shows its document reference and the reason it could not be placed.
 */
export function FindingCalculation({ finding, claimsById }: { finding: Finding; claimsById: ReadonlyMap<string, Claim> }) {
  const rounding = finding.rounding;
  return (
    <section className="rb-calc" aria-labelledby="finding-calc-title">
      <h2 id="finding-calc-title">Calculation</h2>
      <p className="rb-calc__statement">
        <strong>Comparison:</strong> {finding.observation_text || NOT_REPORTED}
      </p>
      {rounding && (
        <p className="rb-calc__rounding">
          Rounded to {rounding.decimal_places} decimal places, {rounding.mode.replace(/_/g, ' ').toLowerCase()}. Basis
          as reported: {rounding.stage.replace(/_/g, ' ')}.
        </p>
      )}
      {finding.values.length === 0 ? (
        <p>Operands: {NOT_REPORTED}.</p>
      ) : (
        <ol className="rb-calc__operands">
          {finding.values.map((value, index) => {
            const claim = claimsById.get(value.claim_id);
            const anchor = claim?.anchor ?? finding.evidence_pair[index];
            const place = recordedPlace(anchor);
            const unit = value.unit ? ` ${value.unit}` : '';
            return (
              <li key={`${value.claim_id}-${index}`} className="rb-calc__operand">
                <strong>{operandLabel(claim, index)}</strong>
                <span>Extracted: {value.literal || NOT_REPORTED}{unit}</span>
                <span>Normalised: {value.normalized_decimal ? `${value.normalized_decimal}${unit}` : NOT_REPORTED}</span>
                {place ? (
                  <span>Recorded place: {place}</span>
                ) : (
                  <>
                    <span>Recorded place: {NOT_REPORTED}. Reference: {anchorDocument(anchor)} · {anchorText(anchor)}</span>
                    <span>Why no place: {refusalOf(claim)}</span>
                  </>
                )}
              </li>
            );
          })}
        </ol>
      )}
    </section>
  );
}
