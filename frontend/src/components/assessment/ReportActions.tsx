interface ReportActionsProps {
  assessmentId: string;
  isMock: boolean;
}

export function ReportActions({ assessmentId, isMock }: ReportActionsProps) {
  return (
    <div className="report-actions">
      {isMock && (
        <p className="placeholder-hint">
          Report generation requires human validation and a populated assessment
          pipeline. All outputs are currently mock.
        </p>
      )}
      <div className="placeholder-actions">
        <button type="button" className="button primary" disabled title="Coming soon">
          Generate report (placeholder)
        </button>
        <button type="button" className="button secondary" disabled title="Coming soon">
          Download PDF (placeholder)
        </button>
      </div>
      <p className="item-meta">Assessment ID: {assessmentId}</p>
    </div>
  );
}
