import type { ApiError } from "../types/assessment";

/** Empty string = same-origin requests via Vite dev proxy (/api → :8000). */
const DEFAULT_BASE_URL = "";

export function getApiBaseUrl(): string {
  const configured = import.meta.env.VITE_API_BASE_URL;
  if (configured !== undefined && configured.trim() !== "") {
    return configured.replace(/\/$/, "");
  }
  return DEFAULT_BASE_URL;
}

export class ApiClientError extends Error {
  status?: number;

  constructor(message: string, status?: number) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
  }
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const baseUrl = getApiBaseUrl();
  const url = `${baseUrl}${path}`;

  let response: Response;
  try {
    response = await fetch(url, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...options.headers,
      },
    });
  } catch {
    throw new ApiClientError(
      "Unable to reach the backend. Is the FastAPI server running on port 8000?",
    );
  }

  if (!response.ok) {
    let message = `Request failed with status ${response.status}`;
    try {
      const body = (await response.json()) as ApiError;
      if (body.message) {
        message = body.message;
      }
    } catch {
      // use default message
    }
    throw new ApiClientError(message, response.status);
  }

  return (await response.json()) as T;
}
