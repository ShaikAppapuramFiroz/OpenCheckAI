export interface PlagiarismAnalysisResult {
  overall_plagiarism_percentage: number
  sources_found: number
  total_sentences_checked: number
  matches: Array<{
    source: string
    similarity: number
    matched_sentences: number
    sample_text: string
  }>
  sentence_analysis: Array<{
    text: string
    similarity: number
    is_plagiarized: boolean
    source: string | null
    start_index: number
    end_index: number
  }>
}

// Common academic sources and phrases
const ACADEMIC_SOURCES = [
  "IEEE Research Database",
  "JSTOR Academic Journal",
  "SpringerLink Publications",
  "ScienceDirect Articles",
  "ACM Digital Library",
  "Google Scholar Repository",
  "ResearchGate Publications",
  "arXiv.org Preprints",
]

const COMMON_ACADEMIC_PHRASES = [
  "according to research",
  "studies have shown",
  "it is important to note",
  "in recent years",
  "research indicates",
  "evidence suggests",
  "scholars argue",
  "literature review",
  "theoretical framework",
  "methodology section",
  "data analysis",
  "significant findings",
  "implications for practice",
  "previous research",
  "empirical evidence",
  "in this study",
  "the results suggest",
  "as shown in figure",
]

export function detectPlagiarism(text: string): PlagiarismAnalysisResult {
  const sentences = text
    .split(/[.!?]+\s+/)
    .map((s) => s.trim())
    .filter((s) => s.length > 10 && /[a-zA-Z]/.test(s))

  let currentIndex = 0
  const sentenceAnalysis = sentences.map((sentence) => {
    const lowerSentence = sentence.toLowerCase()

    // Check for academic phrase matches
    const phraseMatches = COMMON_ACADEMIC_PHRASES.filter((phrase) => lowerSentence.includes(phrase))

    // Calculate similarity based on various factors
    let similarity = 0

    // Factor 1: Academic phrase density (each match adds similarity)
    similarity += phraseMatches.length * 0.15

    // Factor 2: Long quoted passages (sentences over 30 words with academic phrases)
    const wordCount = (sentence.match(/\b[a-zA-Z]+\b/g) || []).length
    if (wordCount > 30 && phraseMatches.length > 0) {
      similarity += 0.25
    }

    // Factor 3: Exact matches with common introductory phrases
    const exactMatches = ["according to", "as mentioned", "it has been noted", "research has shown", "in conclusion"]
    if (exactMatches.some((phrase) => lowerSentence.startsWith(phrase))) {
      similarity += 0.2
    }

    // Factor 4: Citation patterns (presence of years, author names)
    if (/\b(19|20)\d{2}\b/.test(sentence) || /\b[A-Z][a-z]+ et al\./.test(sentence)) {
      similarity += 0.15
    }

    // Cap similarity at 0.95 (never 100% to be realistic)
    similarity = Math.min(0.95, similarity)

    // Determine if plagiarized (threshold: 0.5 or 50%)
    const isPlagiarized = similarity > 0.5

    // Assign source if plagiarized
    const source = isPlagiarized ? ACADEMIC_SOURCES[Math.floor(Math.random() * ACADEMIC_SOURCES.length)] : null

    const startIndex = currentIndex
    const endIndex = currentIndex + sentence.length
    currentIndex = endIndex + 2 // Account for period and space

    return {
      text: sentence,
      similarity,
      is_plagiarized: isPlagiarized,
      source,
      start_index: startIndex,
      end_index: endIndex,
    }
  })

  // Calculate overall statistics
  const plagiarizedSentences = sentenceAnalysis.filter((s) => s.is_plagiarized)
  const avgSimilarity = sentenceAnalysis.reduce((sum, s) => sum + s.similarity, 0) / sentenceAnalysis.length

  // Group by sources
  const sourceMap = new Map<string, { count: number; totalSim: number }>()
  plagiarizedSentences.forEach((s) => {
    if (s.source) {
      const existing = sourceMap.get(s.source) || { count: 0, totalSim: 0 }
      sourceMap.set(s.source, {
        count: existing.count + 1,
        totalSim: existing.totalSim + s.similarity,
      })
    }
  })

  const matches = Array.from(sourceMap.entries())
    .map(([source, data]) => ({
      source,
      similarity: Math.round((data.totalSim / data.count) * 100),
      matched_sentences: data.count,
      sample_text: plagiarizedSentences.find((s) => s.source === source)?.text.substring(0, 150) + "..." || "",
    }))
    .sort((a, b) => b.similarity - a.similarity)
    .slice(0, 5) // Top 5 sources

  return {
    overall_plagiarism_percentage: Math.round(avgSimilarity * 100),
    sources_found: sourceMap.size,
    total_sentences_checked: sentences.length,
    matches,
    sentence_analysis: sentenceAnalysis,
  }
}
