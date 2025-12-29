"use client"

import { useEffect, useState } from "react"
import { Card } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Progress } from "@/components/ui/progress"
import { Shield, FileText, Download, AlertCircle, CheckCircle, AlertTriangle, ArrowLeft } from "lucide-react"
import Link from "next/link"
import { toast } from "sonner"
import { apiClient, type AnalysisResponse } from "@/lib/api"

export function ResultsView({ reportId }: { reportId: string }) {
  const [data, setData] = useState<AnalysisResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const loadReport = async () => {
      try {
        console.log("[v0] Loading report:", reportId)
        const reportData = await apiClient.getReport(reportId)
        console.log("[v0] Report data loaded:", reportData)
        setData(reportData)
        setLoading(false)
      } catch (err) {
        console.error("[v0] Error loading report:", err)
        setError(err instanceof Error ? err.message : "Failed to load report")
        setLoading(false)
      }
    }

    loadReport()
  }, [reportId])

  const downloadPDF = async () => {
    try {
      console.log("[v0] Downloading PDF...")
      const blob = await apiClient.downloadPdf(reportId)

      const url = window.URL.createObjectURL(blob)
      const a = document.createElement("a")
      a.href = url
      a.download = `OpenCheckAI_Report_${reportId}.pdf`
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)

      toast.success("PDF report downloaded successfully")
    } catch (error) {
      console.error("[v0] PDF download error:", error)
      toast.error(error instanceof Error ? error.message : "Failed to download PDF report")
    }
  }

  if (loading) {
    return (
      <div className="container mx-auto px-4 py-20 text-center">
        <div className="animate-spin h-12 w-12 border-4 border-primary border-t-transparent rounded-full mx-auto"></div>
        <p className="mt-4 text-muted-foreground">Loading results...</p>
      </div>
    )
  }

  if (error || !data) {
    return (
      <div className="container mx-auto px-4 py-20 text-center">
        <AlertCircle className="h-12 w-12 text-destructive mx-auto" />
        <h2 className="text-2xl font-bold mt-4 text-foreground">Report Not Found</h2>
        <p className="text-muted-foreground mt-2">{error || "The requested report could not be loaded"}</p>
        <Link href="/">
          <Button className="mt-6">Return Home</Button>
        </Link>
      </div>
    )
  }

  const getVerdictIcon = (verdict: string) => {
    switch (verdict) {
      case "Human":
        return <CheckCircle className="h-6 w-6 text-green-500" />
      case "Mixed":
        return <AlertTriangle className="h-6 w-6 text-amber-500" />
      case "AI-Generated":
        return <AlertCircle className="h-6 w-6 text-red-500" />
      default:
        return null
    }
  }

  return (
    <div className="container mx-auto px-4 py-12">
      <div className="flex items-center justify-between mb-8">
        <div className="flex items-center gap-4">
          <Link href="/">
            <Button variant="outline" size="icon">
              <ArrowLeft className="h-4 w-4" />
            </Button>
          </Link>
          <div>
            <h1 className="text-3xl font-bold text-foreground">Analysis Report</h1>
            <p className="text-muted-foreground">Report ID: {data.report_id}</p>
          </div>
        </div>
        <Button onClick={downloadPDF}>
          <Download className="mr-2 h-4 w-4" />
          Download PDF
        </Button>
      </div>

      {/* Document Information Card */}
      <Card className="p-6 mb-6">
        <div className="grid md:grid-cols-2 gap-6">
          <div>
            <p className="text-sm text-muted-foreground mb-1">Student Name</p>
            <p className="text-lg font-medium text-foreground">{data.student_name}</p>
          </div>
          <div>
            <p className="text-sm text-muted-foreground mb-1">Document</p>
            <p className="text-lg font-medium text-foreground">{data.filename}</p>
          </div>
          <div>
            <p className="text-sm text-muted-foreground mb-1">Word Count</p>
            <p className="text-lg font-medium text-foreground">{data.word_count.toLocaleString()}</p>
          </div>
          <div>
            <p className="text-sm text-muted-foreground mb-1">Submission Date</p>
            <p className="text-lg font-medium text-foreground">{new Date(data.submission_date).toLocaleDateString()}</p>
          </div>
        </div>
      </Card>

      {/* AI Detection Results */}
      {data.ai_detection && (
        <Card className="p-6 mb-6">
          <div className="flex items-center gap-2 mb-6">
            <Shield className="h-6 w-6 text-primary" />
            <h2 className="text-2xl font-bold text-foreground">AI Content Detection</h2>
          </div>

          <div className="grid md:grid-cols-2 gap-8 mb-6">
            <div>
              <div className="flex items-center justify-between mb-2">
                <p className="text-sm text-muted-foreground">AI Probability</p>
                <p className="text-2xl font-bold text-foreground">{data.ai_detection.overall_ai_probability}%</p>
              </div>
              <Progress value={data.ai_detection.overall_ai_probability} className="h-2" />

              <div className="flex items-center gap-2 mt-4">
                {getVerdictIcon(data.ai_detection.verdict)}
                <span className="font-medium text-foreground">Verdict: {data.ai_detection.verdict}</span>
              </div>
            </div>

            <div className="space-y-3">
              <div className="flex justify-between">
                <span className="text-sm text-muted-foreground">AI-Likely Sentences</span>
                <span className="text-sm font-medium text-foreground">
                  {data.ai_detection.ai_likely_sentences} / {data.ai_detection.total_sentences}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-muted-foreground">Perplexity</span>
                <span className="text-sm font-medium text-foreground">{data.ai_detection.metrics.perplexity}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-muted-foreground">Burstiness</span>
                <span className="text-sm font-medium text-foreground">{data.ai_detection.metrics.burstiness}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-muted-foreground">Entropy</span>
                <span className="text-sm font-medium text-foreground">{data.ai_detection.metrics.entropy}</span>
              </div>
            </div>
          </div>

          <div className="mt-6">
            <h3 className="font-semibold mb-3 text-foreground">Sentence Analysis</h3>
            <div className="space-y-2 max-h-96 overflow-y-auto">
              {data.ai_detection.sentence_analysis.map((sentence, idx) => (
                <div
                  key={idx}
                  className={`p-3 rounded-lg text-sm ${
                    sentence.is_ai_likely ? "bg-red-500/10 border border-red-500/20" : "bg-muted/50"
                  }`}
                >
                  <p className="text-foreground">{sentence.text}</p>
                  <p className="text-xs text-muted-foreground mt-1">
                    AI Probability: {(sentence.ai_probability * 100).toFixed(2)}%
                    {sentence.is_ai_likely && " - Flagged as AI-likely"}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </Card>
      )}

      {/* Plagiarism Detection Results */}
      {data.plagiarism_detection && (
        <Card className="p-6">
          <div className="flex items-center gap-2 mb-6">
            <FileText className="h-6 w-6 text-primary" />
            <h2 className="text-2xl font-bold text-foreground">Plagiarism Detection</h2>
          </div>

          <div className="grid md:grid-cols-2 gap-8 mb-6">
            <div>
              <div className="flex items-center justify-between mb-2">
                <p className="text-sm text-muted-foreground">Plagiarism Percentage</p>
                <p className="text-2xl font-bold text-foreground">
                  {data.plagiarism_detection.overall_plagiarism_percentage}%
                </p>
              </div>
              <Progress value={data.plagiarism_detection.overall_plagiarism_percentage} className="h-2" />
            </div>

            <div className="space-y-3">
              <div className="flex justify-between">
                <span className="text-sm text-muted-foreground">Sources Found</span>
                <span className="text-sm font-medium text-foreground">{data.plagiarism_detection.sources_found}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-muted-foreground">Sentences Checked</span>
                <span className="text-sm font-medium text-foreground">
                  {data.plagiarism_detection.total_sentences_checked}
                </span>
              </div>
            </div>
          </div>

          {/* Matched Sources */}
          {data.plagiarism_detection.matches && data.plagiarism_detection.matches.length > 0 && (
            <div className="mb-6">
              <h3 className="font-semibold mb-3 text-foreground">Top Matched Sources</h3>
              <div className="space-y-2">
                {data.plagiarism_detection.matches.map((match, idx) => (
                  <div key={idx} className="p-3 rounded-lg bg-muted/50 text-sm">
                    <div className="flex justify-between items-center mb-1">
                      <span className="font-medium text-foreground">{match.source}</span>
                      <span className="text-xs text-muted-foreground">
                        {match.similarity}% similar - {match.matched_sentences} sentences
                      </span>
                    </div>
                    <p className="text-xs text-muted-foreground italic">{match.sample_text}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Sentence Analysis */}
          <div className="mt-6">
            <h3 className="font-semibold mb-3 text-foreground">Sentence Analysis</h3>
            <div className="space-y-2 max-h-96 overflow-y-auto">
              {data.plagiarism_detection.sentence_analysis.map((sentence, idx) => (
                <div
                  key={idx}
                  className={`p-3 rounded-lg text-sm ${
                    sentence.is_plagiarized ? "bg-red-500/10 border border-red-500/20" : "bg-muted/50"
                  }`}
                >
                  <p className="text-foreground">{sentence.text}</p>
                  <div className="flex justify-between items-center mt-1">
                    <p className="text-xs text-muted-foreground">
                      Similarity: {(sentence.similarity * 100).toFixed(2)}%
                      {sentence.is_plagiarized && " - Flagged as plagiarized"}
                    </p>
                    {sentence.source && <p className="text-xs text-muted-foreground">Source: {sentence.source}</p>}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </Card>
      )}
    </div>
  )
}
