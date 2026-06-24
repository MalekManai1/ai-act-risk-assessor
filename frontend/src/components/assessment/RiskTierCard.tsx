import type { RiskClassification, RiskTier } from "../../types/assessment";

interface RiskTierCardProps {
  classification: RiskClassification;
  isMock: boolean;
}

const TIER_LABELS: Record<RiskTier, string> = {
  prohibited: "Prohibited",
  "high-risk": "High risk",
  "limited-risk": "Limited risk",
  "minimal-risk": "Minimal risk",
  gpai: "GPAI",
  unknown: "Unknown",
};

export function RiskTierCard({ classification, isMock }: RiskTierCardProps) {
  const tierClass = classification.risk_tier.replace(/-/g, "_");

  return (
    <div className="card risk-tier-card-wrapper">
      <div className="section-header">
        <h3>Risk tier</h3>
        {isMock && <span className="badge mock">MOCK</span>}
      </div>

      <div className={`risk-tier-card tier-${tierClass}`}>
        <span className="risk-tier-label">Classification</span>
        <span className="risk-tier-value">
          {TIER_LABELS[classification.risk_tier]}
        </span>
      </div>

      <dl className="summary-grid">
        <dt>Confidence</dt>
        <dd>{(classification.confidence * 100).toFixed(0)}%</dd>
        <dt>Borderline case</dt>
        <dd>{classification.borderline ? "Yes" : "No"}</dd>
        <dt>Human review required</dt>
        <dd>{classification.requires_human_review ? "Yes" : "No"}</dd>
      </dl>

      {classification.explanation && (
        <p className="explanation">{classification.explanation}</p>
      )}
    </div>
  );
}
