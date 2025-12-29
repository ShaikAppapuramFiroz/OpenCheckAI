import * as pdfjsLib from "pdfjs-dist"

// Configure PDF.js worker
if (typeof window !== "undefined") {
  pdfjsLib.GlobalWorkerOptions.workerSrc = `//cdnjs.cloudflare.com/ajax/libs/pdf.js/${pdfjsLib.version}/pdf.worker.min.js`
}

export async function extractTextFromPDF(file: File): Promise<string> {
  try {
    const arrayBuffer = await file.arrayBuffer()

    // Load PDF document using PDF.js
    const loadingTask = pdfjsLib.getDocument({ data: arrayBuffer })
    const pdf = await loadingTask.promise

    console.log("[v0] PDF loaded, pages:", pdf.numPages)

    const textParts: string[] = []

    // Extract text from each page
    for (let pageNum = 1; pageNum <= pdf.numPages; pageNum++) {
      const page = await pdf.getPage(pageNum)
      const textContent = await page.getTextContent()

      // Combine text items with proper spacing
      const pageText = textContent.items
        .map((item: any) => item.str)
        .join(" ")
        .replace(/\s+/g, " ")
        .trim()

      if (pageText.length > 0) {
        textParts.push(pageText)
      }
    }

    const extractedText = textParts.join("\n").trim()

    console.log("[v0] Extracted text length:", extractedText.length)

    if (extractedText.length < 50) {
      throw new Error("Could not extract sufficient text from PDF. The document may be image-based or encrypted.")
    }

    return extractedText
  } catch (error) {
    console.error("[v0] PDF extraction error:", error)
    throw new Error(`Failed to extract text from PDF: ${error instanceof Error ? error.message : String(error)}`)
  }
}

export async function extractTextFromFile(file: File): Promise<string> {
  const extension = file.name.split(".").pop()?.toLowerCase()

  if (extension === "pdf") {
    return extractTextFromPDF(file)
  } else if (extension === "txt") {
    return await file.text()
  } else if (extension === "docx") {
    // For DOCX, extract as plain text
    const text = await file.text()
    return text
      .replace(/[^\x20-\x7E\n]/g, " ")
      .replace(/\s+/g, " ")
      .trim()
  }

  throw new Error(`Unsupported file type: ${extension}`)
}

export function calculateWordCount(text: string): number {
  // Count actual words (sequences of letters)
  const words = text.match(/\b[a-zA-Z]+\b/g) || []
  return words.length
}

export function splitIntoSentences(text: string): string[] {
  // Split on sentence boundaries
  return text
    .split(/[.!?]+\s+/)
    .map((s) => s.trim())
    .filter((s) => s.length > 10 && /[a-zA-Z]/.test(s))
}
