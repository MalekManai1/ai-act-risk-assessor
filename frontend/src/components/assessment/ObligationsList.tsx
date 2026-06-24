import type { Obligation } from "../../types/assessment";

interface ObligationsListProps {
  obligations: Obligation[];
}

export function ObligationsList({ obligations }: ObligationsListProps) {
  if (obligations.length === 0) {
    return (
      <p className="muted">
        No obligations mapped yet. The deterministic obligation graph will be
        implemented in a later sprint.
      </p>
    );
  }

  return (
    <ul className="obligation-list">
      {obligations.map((obligation) => (
        <li key={`${obligation.article}-${obligation.title}`}>
          <div className="list-item-header">
            <strong>{obligation.article}</strong> — {obligation.title}
            <span className={`severity-badge severity-${obligation.severity}`}>
              {obligation.severity}
            </span>
          </div>
          <p className="item-meta">Source: {obligation.source}</p>
          {obligation.required_evidence.length > 0 && (
            <p>
              <strong>Required evidence:</strong>{" "}
              {obligation.required_evidence.join(", ")}
            </p>
          )}
        </li>
      ))}
    </ul>
  );
}
