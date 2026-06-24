import { Link } from "react-router-dom";

export function HomePage() {
  return (
    <section className="page">
      <h1>EU AI Act Readiness Pre-Assessment</h1>
      <p className="lead">
        Internal EY Consulting AI &amp; Data prototype — structured pre-assessment
        of AI systems against the EU AI Act with human-validated reporting.
      </p>

      <div className="card">
        <h2>Assessment pipeline</h2>
        <ol className="pipeline-list">
          <li>Input — system description, PDF, or model card</li>
          <li>Profile — purpose, domain, users, data, autonomy</li>
          <li>Risk classification — tier with legal citations (RAG)</li>
          <li>Obligations — deterministic graph mapping</li>
          <li>Gap analysis — documentation vs. obligations</li>
          <li>Human validation — consultant review gate</li>
          <li>Report — dated PDF with disclaimer and evidence table</li>
        </ol>
      </div>

      <div className="card">
        <h2>MVP capabilities</h2>
        <ul className="feature-list">
          <li>
            <strong>AI system profiling</strong> — structured extraction from
            system documentation.
          </li>
          <li>
            <strong>AI Act risk classification with citations</strong> — RAG
            over the AI Act text with article-level traceability.
          </li>
          <li>
            <strong>Human-validated readiness report</strong> — consultant
            sign-off before PDF export.
          </li>
        </ul>
      </div>

      <p className="mock-notice">
        Demo mode: all pipeline outputs are mock placeholders until RAG,
        LangGraph, and the obligations graph are implemented.
      </p>

      <Link to="/assessments/new" className="button primary">
        Start New Assessment
      </Link>
    </section>
  );
}
