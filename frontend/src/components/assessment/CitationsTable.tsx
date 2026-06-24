import type { LegalCitation } from "../../types/assessment";

interface CitationsTableProps {
  citations: LegalCitation[];
}

export function CitationsTable({ citations }: CitationsTableProps) {
  if (citations.length === 0) {
    return (
      <p className="muted">
        No citations available yet. RAG grounding will be implemented in a
        later sprint.
      </p>
    );
  }

  return (
    <div className="table-scroll">
      <table className="data-table">
        <thead>
          <tr>
            <th>Article</th>
            <th>Title</th>
            <th>Source</th>
            <th>Relevance</th>
            <th>KB version</th>
          </tr>
        </thead>
        <tbody>
          {citations.map((citation) => (
            <tr key={`${citation.article}-${citation.source}`}>
              <td>{citation.article}</td>
              <td>{citation.title}</td>
              <td>{citation.source}</td>
              <td>{citation.relevance}</td>
              <td>{citation.kb_version}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
