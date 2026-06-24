import type { AssessmentResult } from "../types/assessment";

const STORAGE_KEY = "ai-act-assessments";

type AssessmentStore = Record<string, AssessmentResult>;

function readStore(): AssessmentStore {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) {
      return {};
    }
    return JSON.parse(raw) as AssessmentStore;
  } catch {
    return {};
  }
}

function writeStore(store: AssessmentStore): void {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(store));
}

/** Persist assessment until backend GET /api/assessments/:id is available. */
export function saveAssessmentResult(result: AssessmentResult): void {
  const store = readStore();
  store[result.assessment_id] = result;
  writeStore(store);
}

export function getAssessmentResult(
  assessmentId: string,
): AssessmentResult | null {
  const store = readStore();
  return store[assessmentId] ?? null;
}

export function clearAssessmentStore(): void {
  localStorage.removeItem(STORAGE_KEY);
}
