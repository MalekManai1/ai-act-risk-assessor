import type { GapFinding } from "../../types/assessment";

interface GapFindingsListProps {
  gaps: GapFinding[];
}

export function GapFindingsList({ gaps }: GapFindingsListProps) {
  if (gaps.length === 0) {
    return <p className="muted">No gap analysis available yet.</p>;
  }

  return (
    <ul className="gap-list">
      {gaps.map((gap) => (
        <li key={`${gap.obligation_article}-${gap.obligation_title}`}>
          <div className="list-item-header">
            <strong>{gap.obligation_article}</strong>
            <span className={`status-badge status-${gap.status}`}>
              {gap.status}
            </span>
            <span className={`severity-badge severity-${gap.severity}`}>
              {gap.severity}
            </span>
          </div>
          <p className="item-meta">{gap.obligation_title}</p>
          {gap.evidence_found.length > 0 && (
            <p>
              <strong>Evidence found:</strong> {gap.evidence_found.join(", ")}
            </p>
          )}
          {gap.missing_evidence.length > 0 && (
            <p>
              <strong>Missing evidence:</strong>{" "}
              {gap.missing_evidence.join(", ")}
            </p>
          )}
          {gap.recommendation && (
            <p>
              <strong>Recommendation:</strong> {gap.recommendation}
            </p>
          )}
        </li>
      ))}
    </ul>
  );
}
