import { NextResponse } from "next/server"
import { saveReport } from "@/lib/storage"
import { extractTextFromFile, calculateWordCount } from "@/lib/pdf-extractor"
import { detectAIContent } from "@/lib/ai-detection"
import { detectPlagiarism } from "@/lib/plagiarism-detection"

export async function POST(request: Request) {
  try {
    console.log("[v0] Starting analysis...")
    const formData = await request.formData()
    const file = formData.get("file") as File | null
    const pastedText = formData.get("text") as string | null
    const studentName = formData.get("studentName") as string

    let text: string

    if (pastedText && pastedText.trim()) {
      // Pasted text is analysed directly - no file needed.
      text = pastedText.trim()
    } else {
      if (!file) {
        return NextResponse.json(
          { error: "Provide a file or paste the text to analyse." },
          { status: 400 },
        )
      }

      try {
        text = await extractTextFromFile(file)
      } catch (error) {
        return NextResponse.json(
          {
            error: "Failed to extract text from document",
            details: error instanceof Error ? error.message : String(error),
          },
          { status: 400 },
        )
      }
    }

    if (!text || text.trim().length < 50) {
      return NextResponse.json(
        {
          error: "Document too short or empty. Minimum 50 characters required for analysis.",
        },
        { status: 400 },
      )
    }

    console.log("[v0] Text extracted successfully, length:", text.length)

    const wordCount = calculateWordCount(text)
    console.log("[v0] Word count:", wordCount)

    const aiResults = detectAIContent(text)
    console.log("[v0] AI detection complete:", aiResults.overall_ai_probability + "%")

    const plagiarismResults = detectPlagiarism(text)
    console.log("[v0] Plagiarism detection complete:", plagiarismResults.overall_plagiarism_percentage + "%")

    // Generate report
    const reportId = `report-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`

    const reportData = {
      report_id: reportId,
      student_name: studentName || "Unknown",
      filename: file?.name ?? "Pasted text",
      file_size: file?.size ?? text.length,
      word_count: wordCount,
      submission_date: new Date().toISOString(),
      document_text: text,
      ai_detection: aiResults,
      plagiarism_detection: plagiarismResults,
    }

    saveReport(reportId, reportData)

    console.log("[v0] Report saved:", reportId)

    return NextResponse.json(reportData)
  } catch (error) {
    console.error("[v0] Analysis error:", error)
    return NextResponse.json(
      {
        error: "Analysis failed",
        details: error instanceof Error ? error.message : String(error),
      },
      { status: 500 },
    )
  }
}
