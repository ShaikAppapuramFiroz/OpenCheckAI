import { NextResponse } from "next/server"
import { getReport } from "@/lib/storage"
import { jsPDF } from "jspdf"

export async function GET(
  request: Request,
  { params }: { params: Promise<{ reportId: string }> },
) {
  try {
    const { reportId } = await params
    const report = getReport(reportId)

    if (!report) {
      return NextResponse.json({ error: "Report not found" }, { status: 404 })
    }

    console.log("[v0] Generating Turnitin-style PDF for:", reportId)

    // Generate PDF with jsPDF
    const pdf = new jsPDF({
      orientation: "portrait",
      unit: "mm",
      format: "a4",
    })

    let yPosition = 20

    // Header
    pdf.setFontSize(24)
    pdf.setFont("helvetica", "bold")
    pdf.text("OpenCheckAI Analysis Report", 20, yPosition)
    yPosition += 15

    // Document information box
    pdf.setFillColor(240, 240, 240)
    pdf.rect(20, yPosition, 170, 35, "F")
    pdf.setFontSize(10)
    pdf.setFont("helvetica", "normal")
    yPosition += 8
    pdf.text(`Student: ${report.student_name}`, 25, yPosition)
    yPosition += 7
    pdf.text(`Document: ${report.filename}`, 25, yPosition)
    yPosition += 7
    pdf.text(`Word Count: ${report.word_count}`, 25, yPosition)
    yPosition += 7
    pdf.text(`Submission Date: ${new Date(report.submission_date).toLocaleDateString()}`, 25, yPosition)
    yPosition += 15

    // AI Detection Score Box (Turnitin-style colored box)
    const aiScore = report.ai_detection.overall_ai_probability
    const aiColor: [number, number, number] =
      aiScore > 70 ? [220, 53, 69] : aiScore > 40 ? [255, 193, 7] : [40, 167, 69]

    pdf.setFillColor(...aiColor)
    pdf.rect(20, yPosition, 80, 40, "F")
    pdf.setTextColor(255, 255, 255)
    pdf.setFontSize(14)
    pdf.setFont("helvetica", "bold")
    pdf.text("AI DETECTION", 25, yPosition + 10)
    pdf.setFontSize(32)
    pdf.text(`${aiScore}%`, 25, yPosition + 25)
    pdf.setFontSize(10)
    pdf.setFont("helvetica", "normal")
    pdf.text(report.ai_detection.verdict, 25, yPosition + 35)

    // Plagiarism Detection Score Box
    const plagScore = report.plagiarism_detection.overall_plagiarism_percentage
    const plagColor: [number, number, number] =
      plagScore > 50 ? [220, 53, 69] : plagScore > 20 ? [255, 193, 7] : [40, 167, 69]

    pdf.setFillColor(...plagColor)
    pdf.rect(110, yPosition, 80, 40, "F")
    pdf.setTextColor(255, 255, 255)
    pdf.setFontSize(14)
    pdf.setFont("helvetica", "bold")
    pdf.text("PLAGIARISM", 115, yPosition + 10)
    pdf.setFontSize(32)
    pdf.text(`${plagScore}%`, 115, yPosition + 25)
    pdf.setFontSize(10)
    pdf.setFont("helvetica", "normal")
    pdf.text(`${report.plagiarism_detection.sources_found} sources`, 115, yPosition + 35)

    yPosition += 50
    pdf.setTextColor(0, 0, 0)

    // Metrics section
    pdf.setFontSize(12)
    pdf.setFont("helvetica", "bold")
    pdf.text("Analysis Metrics", 20, yPosition)
    yPosition += 8

    pdf.setFontSize(9)
    pdf.setFont("helvetica", "normal")
    pdf.text(`Total Sentences: ${report.ai_detection.total_sentences}`, 20, yPosition)
    pdf.text(`AI-Likely: ${report.ai_detection.ai_likely_sentences}`, 80, yPosition)
    pdf.text(
      `Plagiarized: ${report.plagiarism_detection.sentence_analysis.filter((s: any) => s.is_plagiarized).length}`,
      140,
      yPosition,
    )
    yPosition += 7
    pdf.text(`Perplexity: ${report.ai_detection.metrics.perplexity}`, 20, yPosition)
    pdf.text(`Burstiness: ${report.ai_detection.metrics.burstiness}`, 80, yPosition)
    pdf.text(`Entropy: ${report.ai_detection.metrics.entropy}`, 140, yPosition)
    yPosition += 12

    // Legend
    pdf.setFontSize(10)
    pdf.setFont("helvetica", "bold")
    pdf.text("Highlight Legend:", 20, yPosition)
    yPosition += 7
    pdf.setFont("helvetica", "normal")
    pdf.setFillColor(255, 200, 200)
    pdf.rect(20, yPosition - 3, 8, 4, "F")
    pdf.text("AI-Generated Content", 30, yPosition)
    yPosition += 6
    pdf.setFillColor(255, 255, 200)
    pdf.rect(20, yPosition - 3, 8, 4, "F")
    pdf.text("Plagiarized Content", 30, yPosition)
    yPosition += 10

    // Document text with highlights
    pdf.setFontSize(12)
    pdf.setFont("helvetica", "bold")
    pdf.text("Document Analysis", 20, yPosition)
    yPosition += 8

    // Add new page for content
    pdf.addPage()
    yPosition = 20

    pdf.setFontSize(9)
    pdf.setFont("helvetica", "normal")

    // Combine AI and plagiarism analysis
    const allSentences = report.ai_detection.sentence_analysis.map((aiSent: any, idx: number) => {
      const plagSent = report.plagiarism_detection.sentence_analysis[idx]
      return {
        text: aiSent.text,
        isAI: aiSent.is_ai_likely,
        isPlagiarized: plagSent?.is_plagiarized || false,
        source: plagSent?.source || null,
      }
    })

    // Render sentences with highlighting
    allSentences.forEach((sent: any, index: number) => {
      const maxWidth = 170
      const lines = pdf.splitTextToSize(sent.text, maxWidth)

      // Check if we need a new page
      if (yPosition + lines.length * 5 > 280) {
        pdf.addPage()
        yPosition = 20
      }

      // Draw highlight background
      if (sent.isAI || sent.isPlagiarized) {
        if (sent.isAI && sent.isPlagiarized) {
          // Both - use orange
          pdf.setFillColor(255, 220, 200)
        } else if (sent.isAI) {
          // AI - use red
          pdf.setFillColor(255, 200, 200)
        } else {
          // Plagiarism - use yellow
          pdf.setFillColor(255, 255, 200)
        }
        pdf.rect(18, yPosition - 3, maxWidth + 4, lines.length * 5, "F")
      }

      // Draw text
      pdf.text(lines, 20, yPosition)

      // Add source annotation for plagiarism
      if (sent.isPlagiarized && sent.source) {
        pdf.setFontSize(7)
        pdf.setTextColor(100, 100, 100)
        pdf.text(`[Source: ${sent.source}]`, 20, yPosition + lines.length * 5 + 2)
        pdf.setFontSize(9)
        pdf.setTextColor(0, 0, 0)
        yPosition += 3
      }

      yPosition += lines.length * 5 + 3
    })

    // Footer on last page
    pdf.setFontSize(8)
    pdf.setTextColor(128, 128, 128)
    pdf.text("Generated by OpenCheckAI - Open Source Plagiarism & AI Detection", 20, 285)
    pdf.text(`Report ID: ${reportId}`, 20, 290)

    // Generate PDF buffer
    const pdfBuffer = Buffer.from(pdf.output("arraybuffer"))

    console.log("[v0] PDF generated successfully, size:", pdfBuffer.length)

    return new NextResponse(pdfBuffer, {
      headers: {
        "Content-Type": "application/pdf",
        "Content-Disposition": `attachment; filename="OpenCheckAI_Report_${reportId}.pdf"`,
      },
    })
  } catch (error) {
    console.error("[v0] PDF generation error:", error)
    return NextResponse.json(
      {
        error: "Failed to generate PDF",
        details: error instanceof Error ? error.message : String(error),
      },
      { status: 500 },
    )
  }
}
