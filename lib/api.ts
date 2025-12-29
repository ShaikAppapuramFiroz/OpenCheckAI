const API_BASE_URL = "/api"

export interface AnalysisRequest {
  file: File
  studentName?: string
  includeAiCheck?: boolean
  includePlagiarismCheck?: boolean
}

export interface AnalysisResponse {
  report_id: string
  filename: string
  student_name: string
  submission_date: string
  word_count: number
  character_count: number
  full_text: string
  ai_detection?: {
    overall_ai_probability: number
    verdict: string
    metrics: {
      perplexity: number
      burstiness: number
      entropy: number
    }
    sentence_analysis: Array<{
      text: string
      ai_probability: number
      is_ai_likely: boolean
    }>
    total_sentences: number
    ai_likely_sentences: number
  }
  plagiarism_detection?: {
    overall_plagiarism_percentage: number
    sources_found: number
    matches: Array<{
      source: string
      similarity: number
      matched_sentences: number
      sample_text: string
    }>
    sentence_analysis: Array<{
      text: string
      is_plagiarized: boolean
      similarity: number
      source: string | null
    }>
    total_sentences_checked: number
  }
}

export class ApiClient {
  private baseUrl: string

  constructor(baseUrl = API_BASE_URL) {
    this.baseUrl = baseUrl
  }

  async checkHealth(): Promise<boolean> {
    return true
  }

  async analyzeDocument(request: AnalysisRequest): Promise<AnalysisResponse> {
    console.log("[v0] Starting document analysis...")
    const formData = new FormData()
    formData.append("file", request.file)

    if (request.studentName) {
      formData.append("studentName", request.studentName)
    }

    const response = await fetch(`${this.baseUrl}/analyze`, {
      method: "POST",
      body: formData,
    })

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}))
      console.log("[v0] Analysis failed:", errorData)
      throw new Error(errorData.error || "Analysis failed")
    }

    const data = await response.json()
    console.log("[v0] Analysis complete:", data)
    return data
  }

  async getReport(reportId: string): Promise<AnalysisResponse> {
    console.log("[v0] Fetching report:", reportId)
    const response = await fetch(`${this.baseUrl}/report/${reportId}`)

    if (!response.ok) {
      throw new Error("Failed to fetch report")
    }

    return response.json()
  }

  async downloadPdf(reportId: string): Promise<Blob> {
    console.log("[v0] Downloading PDF for report:", reportId)
    const response = await fetch(`${this.baseUrl}/report/${reportId}/download`)

    if (!response.ok) {
      throw new Error("Failed to generate PDF")
    }

    return response.blob()
  }
}

export const apiClient = new ApiClient()
