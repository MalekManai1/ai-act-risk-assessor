import { FormEvent, useState } from "react";

import type { InputType } from "../../types/assessment";

export interface AssessmentFormValues {
  system_name: string;
  description: string;
  input_type: InputType;
}

interface AssessmentInputFormProps {
  onSubmit: (values: AssessmentFormValues) => void | Promise<void>;
  loading: boolean;
}

export function AssessmentInputForm({
  onSubmit,
  loading,
}: AssessmentInputFormProps) {
  const [systemName, setSystemName] = useState("");
  const [description, setDescription] = useState("");
  const [inputType, setInputType] = useState<InputType>("text");
  const [validationError, setValidationError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmedDescription = description.trim();

    if (!trimmedDescription) {
      setValidationError("Description is required and cannot be empty.");
      return;
    }

    setValidationError(null);
    await onSubmit({
      system_name: systemName.trim(),
      description: trimmedDescription,
      input_type: inputType,
    });
  }

  return (
    <form className="card form-card" onSubmit={handleSubmit} noValidate>
      {validationError && (
        <div className="alert error" role="alert">
          {validationError}
        </div>
      )}

      <label htmlFor="system-name">System name (optional)</label>
      <input
        id="system-name"
        type="text"
        value={systemName}
        onChange={(event) => setSystemName(event.target.value)}
        placeholder="e.g. Customer Support Chatbot"
        disabled={loading}
      />

      <label htmlFor="input-type">Input type</label>
      <select
        id="input-type"
        value={inputType}
        onChange={(event) => setInputType(event.target.value as InputType)}
        disabled={loading}
      >
        <option value="text">Text description</option>
        <option value="pdf">PDF document (upload coming soon)</option>
        <option value="model_card">Model card (upload coming soon)</option>
      </select>

      <label htmlFor="description">System description</label>
      <textarea
        id="description"
        value={description}
        onChange={(event) => {
          setDescription(event.target.value);
          if (validationError && event.target.value.trim()) {
            setValidationError(null);
          }
        }}
        placeholder="Describe the AI system's purpose, users, data, and deployment context..."
        rows={8}
        disabled={loading}
      />

      <button type="submit" className="button primary" disabled={loading}>
        {loading ? "Submitting..." : "Submit Assessment"}
      </button>
    </form>
  );
}
