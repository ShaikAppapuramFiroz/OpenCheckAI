/**
 * Typed client for the OpenCheckAI FastAPI backend.
 *
 * The backend runs on a separate port, so requests are routed through the
 * Next.js proxy at `/api/backend/*`.  That keeps the browser on a single
 * origin (important for the sandbox preview iframe) and lets the server
 * attach the auth token without exposing it in client bundles.
 */

export const API_BASE = "/api/backend";

import type { AIAnalysisResult } from "@/lib/ai-detection";
import type { PlagiarismAnalysisResult } from "@/lib/plagiarism-detection";

export interface User {
  id: number;
  email: string;
  full_name: string;
  institution: string | null;
  created_at: string;
  last_login_at: string | null;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface DocumentRecord {
  id: number;
  filename: string;
  doc_type: "paper" | "reference";
  file_type: string;
  size_bytes: number;
  word_count: number;
  char_count: number;
  paragraph_count: number;
  status: string;
  created_at: string;
}

export interface Match {
  passage_index: number;
  passage_text: string;
  matched_text: string;
  source_document_id: number | null;
  source_document_name: string;
  score: number;
  tfidf_score: number;
  semantic_score: number;
  jaccard_score: number;
  level: "high" | "medium" | "low";
}

export interface SourceBreakdown {
  source_document_id: number | null;
  source_document_name: string;
  matched_passages: number;
  max_similarity: number;
  avg_similarity: number;
  sample_text: string;
}

export interface SentenceMatch {
  start: number;
  end: number;
  text: string;
  score: number;
  tfidf_score: number;
  jaccard_score: number;
  shared_shingles: number;
  level: "high" | "medium" | "low";
  source_document_id: number | null;
  source_document_name: string;
  source_text: string;
}

export interface Analysis {
  id: number;
  public_id: string;
  status: "queued" | "processing" | "completed" | "failed";
  error_message: string | null;
  document_id: number;
  document_name: string;
  document_type: string;
  comparison_document_id: number | null;
  comparison_document_name: string | null;
  overall_similarity: number;
  originality_score: number;
  max_similarity: number;
  matched_passages: number;
  matched_documents: number;
  total_passages: number;
  high_count: number;
  medium_count: number;
  low_count: number;
  processing_ms: number;
  distribution: Record<string, number>;
  source_breakdown: SourceBreakdown[];
  methodology: {
    pipeline?: string[];
    weights?: Record<string, number>;
    thresholds?: Record<string, number>;
    embedding_model?: string | null;
    reference_documents?: number;
    candidate_passages?: number;
    limitations?: string;
    scoring_note?: string;
  };
  matches: Match[];
  sentence_matches: SentenceMatch[];
  ai_detection: AIDetectionResult;
  created_at: string;
  completed_at: string | null;
}

export interface DashboardStats {
  total_documents: number;
  total_analyses: number;
  average_similarity: number;
  highest_similarity: number;
  flagged_analyses: number;
  corpus_size: number;
  recent_analyses: Analysis[];
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function request<T>(
  path: string,
  options: RequestInit & { token?: string | null } = {},
): Promise<T> {
  const { token, headers, ...rest } = options;
  const finalHeaders = new Headers(headers);
  if (token) finalHeaders.set("Authorization", `Bearer ${token}`);

  const response = await fetch(`${API_BASE}${path}`, {
    ...rest,
    headers: finalHeaders,
  });

  if (!response.ok) {
    let detail = `Request failed with status ${response.status}`;
    try {
      const body = await response.json();
      if (typeof body?.detail === "string") {
        detail = body.detail;
      } else if (Array.isArray(body?.detail)) {
        // FastAPI validation errors
        detail = body.detail
          .map((d: { msg?: string; loc?: string[] }) =>
            `${d.loc?.slice(1).join(".") || "field"}: ${d.msg || "invalid"}`
          )
          .join("; ");
      }
    } catch {
      /* keep the default message */
    }
    throw new ApiError(detail, response.status);
  }

  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

/* ------------------------------------------------------------------ auth */
export const authApi = {
  register: (payload: {
    email: string;
    password: string;
    full_name: string;
    institution?: string | null;
  }) =>
    request<TokenResponse>("/api/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  login: (payload: { email: string; password: string }) =>
    request<TokenResponse>("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  me: (token: string) => request<User>("/api/auth/me", { token }),

  updateProfile: (
    token: string,
    payload: {
      full_name?: string;
      institution?: string;
      password?: string;
      current_password?: string;
    },
  ) =>
    request<User>("/api/auth/profile", {
      method: "PUT",
      token,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
};

/* -------------------------------------------------------------- documents */
export const documentsApi = {
  list: (token: string, docType?: "paper" | "reference") =>
    request<{ documents: DocumentRecord[]; total: number }>(
      `/api/documents${docType ? `?doc_type=${docType}` : ""}`,
      { token },
    ),

  upload: (token: string, file: File, docType: "paper" | "reference") => {
    const form = new FormData();
    form.append("file", file);
    form.append("doc_type", docType);
    return request<{ document: DocumentRecord; message: string }>(
      "/api/documents/upload",
      { method: "POST", token, body: form },
    );
  },

  remove: (token: string, id: number) =>
    request<{ message: string; id: number }>(`/api/documents/${id}`, {
      method: "DELETE",
      token,
    }),

  /** Store pasted text as a document so it can be analysed and reported on. */
  createFromText: (
    token: string,
    text: string,
    title?: string,
    docType: "paper" | "reference" = "paper",
  ) =>
    request<{ document: DocumentRecord; message: string }>("/api/documents/text", {
      method: "POST",
      token,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, title, doc_type: docType }),
    }),

  text: (token: string, id: number) =>
    request<{ id: number; filename: string; text: string; word_count: number }>(
      `/api/documents/${id}/text`,
      { token },
    ),
};

/* ------------------------------------------------------------------ corpus */
export const corpusApi = {
  list: (token: string) =>
    request<{
      total: number;
      documents: { id: number | null; name: string; word_count: number }[];
      note: string;
    }>("/api/corpus", { token }),
};

/* ---------------------------------------------------------------- analysis */
export interface TextAnalysisResult {
  word_count: number;
  char_count: number;
  processing_ms: number;
  highlights: HighlightSegment[];
  similarity: {
    overall_similarity: number;
    originality_score: number;
    max_similarity: number;
    matched_passages: number;
    matched_documents: number;
    total_passages: number;
    high_count: number;
    medium_count: number;
    low_count: number;
    distribution: Record<string, number>;
    source_breakdown: SourceBreakdown[];
    methodology: Record<string, unknown>;
    matches: Match[];
    sentence_matches: SentenceMatch[];
  };
  ai_detection: AIDetectionResult;
}

export interface HighlightSegment {
  start: number;
  end: number;
  text: string;
  ai_probability: number;
  is_ai_likely: boolean;
  plagiarism: {
    score: number;
    level: "high" | "medium" | "low";
    source_document_id: number | null;
    source_document_name: string;
    source_text: string;
  } | null;
}

export interface HighlightsResponse {
  public_id: string;
  document_name: string;
  text: string;
  segments: HighlightSegment[];
  ai_sentence_count: number;
  plagiarism_sentence_count: number;
  ai_detection: AIDetectionResult;
  legend: { key: string; label: string; description: string }[];
}

export const analysisApi = {
  compare: (
    token: string,
    payload: {
      document_id: number;
      comparison_document_id?: number | null;
      scope?: "corpus" | "documents" | "all";
    },
  ) =>
    request<Analysis>("/api/analysis/compare", {
      method: "POST",
      token,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  get: (token: string, publicId: string) =>
    request<Analysis>(`/api/analysis/${publicId}`, { token }),

  history: (token: string, limit = 50) =>
    request<{ analyses: Analysis[]; total: number }>(
      `/api/analysis/history?limit=${limit}`,
      { token },
    ),

  remove: (token: string, publicId: string) =>
    request<{ message: string; id: string }>(`/api/analysis/${publicId}`, {
      method: "DELETE",
      token,
    }),

  dashboard: (token: string) => request<DashboardStats>("/api/dashboard", { token }),

  aiDetection: (token: string, publicId: string) =>
    request<AIDetectionResult>(`/api/analysis/${publicId}/ai-detection`, { token }),

  /** The annotated text of an analysis, ready for inline highlighting. */
  highlights: (token: string, publicId: string) =>
    request<HighlightsResponse>(`/api/analysis/${publicId}/highlights`, { token }),

  /** Analyse pasted text without storing it as a document. */
  analyzeText: (token: string, text: string) =>
    request<TextAnalysisResult>("/api/analysis/text", {
      method: "POST",
      token,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    }),
};

export interface AISentence {
  index?: number;
  text: string;
  start?: number;
  end?: number;
  ai_probability: number;
  label?: string;
  is_ai_likely?: boolean;
}

export interface AIDetectionResult {
  overall_ai_probability: number;
  verdict: string;
  confidence?: string;
  metrics?: Record<string, number>;
  sentence_analysis?: AISentence[];
  total_sentences?: number;
  ai_likely_sentences?: number;
  caveat?: string;
}

/* ----------------------------------------------------------------- reports */
export async function downloadReport(token: string, publicId: string) {
  const response = await fetch(`${API_BASE}/api/reports/${publicId}/download`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!response.ok) {
    throw new ApiError("The report could not be downloaded.", response.status);
  }
  return response.blob();
}

/* ------------------------------------------------------- quick check (v0) */
/**
 * Client for the instant, account-free check served by the Next.js routes at
 * `/api/analyze` and `/api/report/*`.  It runs local heuristics only.
 */
export interface AnalysisResponse {
  report_id: string;
  filename: string;
  file_size: number;
  word_count: number;
  submission_date: string;
  document_text: string;
  ai_detection: AIAnalysisResult;
  plagiarism_detection: PlagiarismAnalysisResult;
}

export const apiClient = {
  analyzeDocument: async (input: {
    token: string;
    file?: File;
    text?: string;
    includeAiCheck?: boolean;
    includePlagiarismCheck?: boolean;
  }): Promise<AnalysisResponse> => {
    const form = new FormData();
    if (input.file) form.append("file", input.file);
    if (input.text) form.append("text", input.text);

    const response = await fetch("/api/analyze", {
      method: "POST",
      body: form,
      headers: { Authorization: `Bearer ${input.token}` },
    });
    const body = await response.json().catch(() => null);
    if (!response.ok) {
      throw new ApiError(
        body?.error ?? "The document could not be analysed.",
        response.status,
      );
    }
    return body as AnalysisResponse;
  },

  getReport: async (reportId: string, token: string): Promise<AnalysisResponse> => {
    const response = await fetch(`/api/report/${reportId}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    const body = await response.json().catch(() => null);
    if (!response.ok) {
      throw new ApiError(body?.error ?? "Report not found", response.status);
    }
    return body as AnalysisResponse;
  },

  downloadPdf: async (reportId: string, token: string): Promise<Blob> => {
    const response = await fetch(`/api/report/${reportId}/download`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!response.ok) {
      throw new ApiError(
        "The report could not be downloaded.",
        response.status,
      );
    }
    return response.blob();
  },
};
