import { Link, useLocation, useParams } from "react-router-dom";

import { CitationsTable } from "../components/assessment/CitationsTable";
import { GapFindingsList } from "../components/assessment/GapFindingsList";
import { HumanValidationPanel } from "../components/assessment/HumanValidationPanel";
import { ObligationsList } from "../components/assessment/ObligationsList";
import {
  PipelineOverview,
  PipelineStep,
} from "../components/assessment/PipelineStep";
import { ProfileSection } from "../components/assessment/ProfileSection";
import { ReportActions } from "../components/assessment/ReportActions";
import { RiskTierCard } from "../components/assessment/RiskTierCard";
import type { AssessmentResult } from "../types/assessment";
import { getAssessmentResult } from "../utils/assessmentStorage";

interface LocationState {
  assessment?: AssessmentResult;
}

export function AssessmentResultPage() {
  const { assessmentId } = useParams<{ assessmentId: string }>();
  const location = useLocation();
  const state = location.state as LocationState | null;

  const assessment =
    state?.assessment ??
    (assessmentId ? getAssessmentResult(assessmentId) : null);

  if (!assessmentId || !assessment) {
    return (
      <section className="page">
        <h1>Assessment Result</h1>
        <p className="muted">
          No assessment found for this ID. Submit a new assessment or check that
          the backend persistence endpoint is available.
        </p>
        <Link to="/assessments/new" className="button primary">
          New Assessment
        </Link>
      </section>
    );
  }

  const systemLabel =
    assessment.input.system_name ??
    assessment.profile?.system_name ??
    "Unnamed system";

  return (
    <section className="page">
      <div className="result-header">
        <div>
          <h1>Assessment Result</h1>
          <p className="lead">{systemLabel}</p>
        </div>
        {assessment.is_mock && (
          <span className="badge mock">MOCK OUTPUT</span>
        )}
      </div>

      {assessment.is_mock && (
        <div className="alert warning">
          Demo data only — not a legal conclusion. Profiling, RAG classification,
          obligations graph, and gap analysis are not yet implemented.
        </div>
      )}

      <PipelineOverview />

      <PipelineStep step={1} title="Input">
        <dl className="summary-grid">
          <dt>Assessment ID</dt>
          <dd>{assessment.assessment_id}</dd>
          <dt>System name</dt>
          <dd>{systemLabel}</dd>
          <dt>Input type</dt>
          <dd>{assessment.input.input_type ?? "text"}</dd>
          <dt>Description</dt>
          <dd className="description-block">{assessment.input.description}</dd>
          <dt>Current step</dt>
          <dd>{assessment.current_step}</dd>
          {assessment.errors.length > 0 && (
            <>
              <dt>Errors</dt>
              <dd>{assessment.errors.join("; ")}</dd>
            </>
          )}
        </dl>
      </PipelineStep>

      <PipelineStep step={2} title="Profile">
        {assessment.profile ? (
          <ProfileSection
            profile={assessment.profile}
            isMock={assessment.is_mock}
          />
        ) : (
          <p className="muted">Profile not available yet.</p>
        )}
      </PipelineStep>

      <PipelineStep step={3} title="Risk Classification">
        {assessment.classification ? (
          <RiskTierCard
            classification={assessment.classification}
            isMock={assessment.is_mock}
          />
        ) : (
          <p className="muted">Classification not available yet.</p>
        )}
      </PipelineStep>

      <PipelineStep step={4} title="Legal Citations">
        <CitationsTable
          citations={assessment.classification?.legal_basis ?? []}
        />
      </PipelineStep>

      <PipelineStep step={5} title="Obligations">
        <ObligationsList obligations={assessment.obligations} />
      </PipelineStep>

      <PipelineStep step={6} title="Gap Analysis">
        <GapFindingsList gaps={assessment.gaps} />
      </PipelineStep>

      <PipelineStep step={7} title="Human Validation">
        {assessment.human_validation ? (
          <HumanValidationPanel validation={assessment.human_validation} />
        ) : (
          <p className="muted">Human validation not initialized.</p>
        )}
      </PipelineStep>

      <PipelineStep step={8} title="Report">
        <ReportActions
          assessmentId={assessment.assessment_id}
          isMock={assessment.is_mock}
        />
      </PipelineStep>

      <div className="page-actions">
        <Link to="/assessments/new" className="button secondary">
          Run Another Assessment
        </Link>
        <Link to="/" className="button secondary">
          Back to Home
        </Link>
      </div>
    </section>
  );
}
