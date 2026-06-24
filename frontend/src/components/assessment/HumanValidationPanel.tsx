import type { HumanValidation, ValidationStatus } from "../../types/assessment";

interface HumanValidationPanelProps {
  validation: HumanValidation;
}

const STATUS_LABELS: Record<ValidationStatus, string> = {
  pending: "Pending review",
  validated: "Validated",
  corrected: "Corrected",
  rejected: "Rejected",
};

export function HumanValidationPanel({ validation }: HumanValidationPanelProps) {
  return (
    <div className="validation-panel">
      <dl className="summary-grid">
        <dt>Current status</dt>
        <dd>
          <span
            className={`validation-badge status-${validation.validation_status}`}
          >
            {STATUS_LABELS[validation.validation_status]}
          </span>
        </dd>
        {validation.validated_by && (
          <>
            <dt>Validated by</dt>
            <dd>{validation.validated_by}</dd>
          </>
        )}
      </dl>

      {validation.notes && (
        <p className="explanation">{validation.notes}</p>
      )}

      <div className="placeholder-actions">
        <button type="button" className="button secondary" disabled title="Coming soon">
          Validate (placeholder)
        </button>
        <button type="button" className="button secondary" disabled title="Coming soon">
          Correct (placeholder)
        </button>
      </div>

      <label htmlFor="validation-notes" className="placeholder-label">
        Consultant notes (placeholder)
      </label>
      <textarea
        id="validation-notes"
        className="placeholder-textarea"
        rows={3}
        placeholder="Notes will be saved after human validation is implemented..."
        disabled
      />
      <p className="placeholder-hint">
        Human validation workflow is not yet implemented. Buttons are disabled.
      </p>
    </div>
  );
}
