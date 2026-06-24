import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { createAssessment } from "../api/assessmentApi";
import { ApiClientError } from "../api/client";
import {
  AssessmentInputForm,
  type AssessmentFormValues,
} from "../components/assessment/AssessmentInputForm";
import { saveAssessmentResult } from "../utils/assessmentStorage";

export function NewAssessmentPage() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(values: AssessmentFormValues) {
    setError(null);
    setLoading(true);

    try {
      const result = await createAssessment({
        system_name: values.system_name || null,
        description: values.description,
        input_type: values.input_type,
      });

      saveAssessmentResult(result);

      navigate(`/assessments/${result.assessment_id}`, {
        state: { assessment: result },
      });
    } catch (err) {
      const message =
        err instanceof ApiClientError
          ? err.message
          : "An unexpected error occurred.";
      setError(message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="page">
      <h1>New Assessment</h1>
      <p className="lead">
        Submit a system description to run the assessment pipeline. The backend
        returns mock structured data following the real schema until AI logic is
        wired in.
      </p>

      {error && (
        <div className="alert error" role="alert">
          {error}
        </div>
      )}

      <AssessmentInputForm onSubmit={handleSubmit} loading={loading} />
    </section>
  );
}
