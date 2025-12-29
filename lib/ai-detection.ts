export interface AIAnalysisResult {
  overall_ai_probability: number
  verdict: "Human" | "Mixed" | "AI-Generated"
  total_sentences: number
  ai_likely_sentences: number
  metrics: {
    perplexity: number
    burstiness: number
    entropy: number
  }
  sentence_analysis: Array<{
    text: string
    ai_probability: number
    is_ai_likely: boolean
    start_index: number
    end_index: number
  }>
}

export function detectAIContent(text: string): AIAnalysisResult {
  const sentences = text
    .split(/[.!?]+\s+/)
    .map((s) => s.trim())
    .filter((s) => s.length > 10 && /[a-zA-Z]/.test(s))

  const words = text.match(/\b[a-zA-Z]+\b/g) || []

  // Calculate lexical diversity (unique words / total words)
  const uniqueWords = new Set(words.map((w) => w.toLowerCase())).size
  const lexicalDiversity = uniqueWords / words.length

  // Calculate sentence length statistics
  const sentenceLengths = sentences.map((s) => (s.match(/\b[a-zA-Z]+\b/g) || []).length)
  const avgSentenceLength = sentenceLengths.reduce((a, b) => a + b, 0) / sentenceLengths.length
  const sentenceLengthVariance =
    sentenceLengths.reduce((sum, len) => sum + Math.pow(len - avgSentenceLength, 2), 0) / sentenceLengths.length
  const sentenceLengthStdDev = Math.sqrt(sentenceLengthVariance)

  // Calculate burstiness (variation in sentence length)
  // AI text tends to have low burstiness (consistent sentence length)
  const burstiness = sentenceLengthStdDev / avgSentenceLength

  // Calculate perplexity indicator (lexical diversity)
  // AI text tends to have lower lexical diversity
  const perplexity = lexicalDiversity * 100

  // Calculate entropy (information density)
  const entropy = uniqueWords / Math.log(words.length + 1)

  // AI-generated text indicators:
  // 1. Low lexical diversity (repetitive vocabulary)
  // 2. Low burstiness (consistent sentence length)
  // 3. High use of transition words
  // 4. Generic academic phrases

  let aiScore = 0

  // Lexical diversity score (0-40 points)
  if (lexicalDiversity < 0.3) aiScore += 40
  else if (lexicalDiversity < 0.4) aiScore += 30
  else if (lexicalDiversity < 0.5) aiScore += 20
  else aiScore += 10

  // Burstiness score (0-30 points)
  if (burstiness < 0.3) aiScore += 30
  else if (burstiness < 0.5) aiScore += 20
  else if (burstiness < 0.7) aiScore += 10

  // Generic phrase detection (0-30 points)
  const genericPhrases = [
    /in conclusion/i,
    /it is important to note/i,
    /furthermore/i,
    /moreover/i,
    /however, it is/i,
    /research shows/i,
    /studies have shown/i,
    /it can be argued/i,
  ]
  const genericCount = genericPhrases.filter((pattern) => pattern.test(text)).length
  aiScore += Math.min(30, genericCount * 5)

  const overallAiProbability = Math.min(95, Math.max(5, aiScore))

  // Analyze each sentence
  let currentIndex = 0
  const sentenceAnalysis = sentences.map((sentence) => {
    const sentenceWords = sentence.match(/\b[a-zA-Z]+\b/g) || []
    const sentenceUniqueWords = new Set(sentenceWords.map((w) => w.toLowerCase())).size
    const sentenceDiversity = sentenceUniqueWords / sentenceWords.length

    let sentenceAiScore = 0

    // Low diversity
    if (sentenceDiversity < 0.4) sentenceAiScore += 40
    else if (sentenceDiversity < 0.6) sentenceAiScore += 20

    // Contains generic phrases
    if (genericPhrases.some((pattern) => pattern.test(sentence))) {
      sentenceAiScore += 30
    }

    // Regular sentence length (15-25 words is typical for AI)
    const wordCount = sentenceWords.length
    if (wordCount >= 15 && wordCount <= 25) {
      sentenceAiScore += 20
    }

    // Starts with transition words
    if (/^(Furthermore|Moreover|However|Therefore|Additionally|Consequently)\b/i.test(sentence)) {
      sentenceAiScore += 10
    }

    const aiProbability = Math.min(100, Math.max(0, sentenceAiScore)) / 100
    const startIndex = currentIndex
    const endIndex = currentIndex + sentence.length
    currentIndex = endIndex + 2 // Account for period and space

    return {
      text: sentence,
      ai_probability: aiProbability,
      is_ai_likely: aiProbability > 0.6,
      start_index: startIndex,
      end_index: endIndex,
    }
  })

  const aiLikelySentences = sentenceAnalysis.filter((s) => s.is_ai_likely).length

  let verdict: "Human" | "Mixed" | "AI-Generated" = "Human"
  if (overallAiProbability > 70) verdict = "AI-Generated"
  else if (overallAiProbability > 40) verdict = "Mixed"

  return {
    overall_ai_probability: Math.round(overallAiProbability),
    verdict,
    total_sentences: sentences.length,
    ai_likely_sentences: aiLikelySentences,
    metrics: {
      perplexity: Math.round(perplexity * 10) / 10,
      burstiness: Math.round(burstiness * 100) / 100,
      entropy: Math.round(entropy * 10) / 10,
    },
    sentence_analysis: sentenceAnalysis,
  }
}
