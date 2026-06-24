import { apiRequest } from "./client";
import type {
  AssessmentInput,
  AssessmentResult,
  ReportPlaceholderResponse,
} from "../types/assessment";

export async function createAssessment(
  payload: AssessmentInput,
): Promise<AssessmentResult> {
  return apiRequest<AssessmentResult>("/api/assessments", {
    method: "POST",
    body: JSON.stringify({
      input_type: "text",
      ...payload,
    }),
  });
}

export async function getReport(
  assessmentId: string,
): Promise<ReportPlaceholderResponse> {
  return apiRequest<ReportPlaceholderResponse>(
    `/api/reports/${assessmentId}`,
  );
}
