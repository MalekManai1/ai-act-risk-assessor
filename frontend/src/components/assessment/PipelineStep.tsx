import type { ReactNode } from "react";

interface PipelineStepProps {
  step: number;
  title: string;
  children: ReactNode;
}

export function PipelineStep({ step, title, children }: PipelineStepProps) {
  return (
    <section className="pipeline-step">
      <div className="pipeline-step-header">
        <span className="pipeline-step-number">{step}</span>
        <h2>{title}</h2>
      </div>
      <div className="pipeline-step-body">{children}</div>
    </section>
  );
}

const PIPELINE_STEPS = [
  "Input",
  "Profile",
  "Risk Classification",
  "Legal Citations",
  "Obligations",
  "Gap Analysis",
  "Human Validation",
  "Report",
] as const;

export function PipelineOverview() {
  return (
    <nav className="pipeline-overview" aria-label="Assessment pipeline">
      {PIPELINE_STEPS.map((label, index) => (
        <span key={label} className="pipeline-overview-item">
          <span className="pipeline-overview-number">{index + 1}</span>
          {label}
          {index < PIPELINE_STEPS.length - 1 && (
            <span className="pipeline-overview-arrow" aria-hidden="true">
              →
            </span>
          )}
        </span>
      ))}
    </nav>
  );
}
