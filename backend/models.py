"""
Pydantic models for request/response validation
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class AnalysisRequest(BaseModel):
    student_name: Optional[str] = None
    include_ai_check: bool = True
    include_plagiarism_check: bool = True

class SentenceAnalysis(BaseModel):
    text: str
    ai_probability: Optional[float] = None
    is_ai_likely: Optional[bool] = None
    is_plagiarized: Optional[bool] = None
    similarity: Optional[float] = None
    source: Optional[str] = None

class AIMetrics(BaseModel):
    perplexity: float
    burstiness: float
    entropy: float

class AIDetectionResult(BaseModel):
    overall_ai_probability: float
    verdict: str
    metrics: AIMetrics
    sentence_analysis: List[SentenceAnalysis]
    total_sentences: int
    ai_likely_sentences: int

class PlagiarismMatch(BaseModel):
    source: str
    similarity: float
    matched_sentences: int
    sample_text: str

class PlagiarismDetectionResult(BaseModel):
    overall_plagiarism_percentage: float
    sources_found: int
    matches: List[PlagiarismMatch]
    sentence_analysis: List[SentenceAnalysis]
    total_sentences_checked: int

class AnalysisResponse(BaseModel):
    report_id: str
    filename: str
    student_name: str
    submission_date: str
    word_count: int
    character_count: int
    ai_detection: Optional[AIDetectionResult] = None
    plagiarism_detection: Optional[PlagiarismDetectionResult] = None

class HealthResponse(BaseModel):
    status: str
    ai_detector: bool
    plagiarism_detector: bool
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())

class CorpusUploadResponse(BaseModel):
    message: str
    filename: str
    corpus_size: int
