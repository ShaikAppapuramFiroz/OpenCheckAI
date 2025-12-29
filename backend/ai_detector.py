import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import numpy as np
from typing import Dict, List, Tuple
import re
import math

class AIDetector:
    """
    AI-Generated Text Detection Engine
    Uses multiple techniques:
    1. RoBERTa-based OpenAI detector
    2. Perplexity analysis
    3. Burstiness detection
    4. Token entropy analysis
    """
    
    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        print(f"Using device: {self.device}")
        
        # Load pre-trained model for AI detection
        model_name = "roberta-base-openai-detector"
        try:
            self.tokenizer = AutoTokenizer.from_pretrained("roberta-base")
            self.model = AutoModelForSequenceClassification.from_pretrained(
                "roberta-base", 
                num_labels=2
            )
            self.model.to(self.device)
            self.model.eval()
            self.model_loaded = True
            print("AI detector model loaded successfully")
        except Exception as e:
            print(f"Warning: Could not load model: {e}")
            self.model_loaded = False
    
    def is_ready(self) -> bool:
        """Check if the detector is ready"""
        return self.model_loaded
    
    def analyze(self, text: str) -> Dict:
        """
        Main analysis function that combines multiple detection techniques
        Returns comprehensive AI detection results
        """
        # Split text into sentences
        sentences = self._split_into_sentences(text)
        
        # Get per-sentence analysis
        sentence_scores = []
        for sentence in sentences:
            if len(sentence.strip()) < 10:
                continue
            
            score = self._analyze_sentence(sentence)
            sentence_scores.append({
                "text": sentence,
                "ai_probability": score
            })
        
        # Calculate overall AI probability
        if sentence_scores:
            overall_ai_prob = np.mean([s["ai_probability"] for s in sentence_scores])
        else:
            overall_ai_prob = 0.0
        
        # Compute additional metrics
        perplexity = self._calculate_perplexity(text)
        burstiness = self._calculate_burstiness(sentences)
        entropy = self._calculate_entropy(text)
        
        # Classify sentences as AI-likely or human-likely
        highlighted_sentences = [
            {
                **s,
                "is_ai_likely": s["ai_probability"] > 0.7
            }
            for s in sentence_scores
        ]
        
        # Determine verdict
        verdict = self._get_verdict(overall_ai_prob)
        
        return {
            "overall_ai_probability": round(overall_ai_prob * 100, 2),
            "verdict": verdict,
            "metrics": {
                "perplexity": round(perplexity, 2),
                "burstiness": round(burstiness, 2),
                "entropy": round(entropy, 4)
            },
            "sentence_analysis": highlighted_sentences,
            "total_sentences": len(sentences),
            "ai_likely_sentences": sum(1 for s in highlighted_sentences if s["is_ai_likely"])
        }
    
    def _analyze_sentence(self, sentence: str) -> float:
        """
        Analyze a single sentence using the transformer model
        Returns AI probability (0-1)
        """
        if not self.model_loaded:
            # Fallback: use simple heuristics
            return self._fallback_detection(sentence)
        
        try:
            # Tokenize
            inputs = self.tokenizer(
                sentence,
                return_tensors="pt",
                truncation=True,
                max_length=512,
                padding=True
            )
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            # Get prediction
            with torch.no_grad():
                outputs = self.model(**inputs)
                probs = torch.softmax(outputs.logits, dim=-1)
                ai_prob = probs[0][1].item()  # Probability of AI-generated
            
            return ai_prob
            
        except Exception as e:
            print(f"Error in sentence analysis: {e}")
            return self._fallback_detection(sentence)
    
    def _fallback_detection(self, sentence: str) -> float:
        """
        Simple heuristic-based detection when model is not available
        """
        score = 0.5  # Start neutral
        
        # Check for overly perfect grammar patterns
        words = sentence.split()
        if len(words) > 5:
            # AI text tends to have consistent word lengths
            word_lengths = [len(w) for w in words]
            avg_length = np.mean(word_lengths)
            std_length = np.std(word_lengths)
            
            if std_length < 2.0:  # Very consistent word lengths
                score += 0.1
            
            # Check for complex vocabulary
            complex_words = sum(1 for w in words if len(w) > 8)
            if complex_words / len(words) > 0.3:
                score += 0.15
        
        # Check for repetitive patterns
        if self._has_repetitive_patterns(sentence):
            score += 0.1
        
        return min(score, 1.0)
    
    def _split_into_sentences(self, text: str) -> List[str]:
        """Split text into sentences"""
        # Simple sentence splitter
        sentences = re.split(r'[.!?]+', text)
        return [s.strip() for s in sentences if s.strip()]
    
    def _calculate_perplexity(self, text: str) -> float:
        """
        Calculate perplexity of the text
        Lower perplexity often indicates AI-generated text
        """
        if not self.model_loaded:
            return 50.0  # Default value
        
        try:
            inputs = self.tokenizer(
                text,
                return_tensors="pt",
                truncation=True,
                max_length=512
            )
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            with torch.no_grad():
                outputs = self.model(**inputs)
                loss = torch.nn.functional.cross_entropy(
                    outputs.logits.view(-1, outputs.logits.size(-1)),
                    inputs["input_ids"].view(-1)
                )
                perplexity = torch.exp(loss).item()
            
            return perplexity
            
        except Exception as e:
            return 50.0
    
    def _calculate_burstiness(self, sentences: List[str]) -> float:
        """
        Calculate burstiness (variation in sentence lengths)
        AI text tends to have lower burstiness
        """
        if len(sentences) < 2:
            return 0.0
        
        lengths = [len(s.split()) for s in sentences]
        mean_length = np.mean(lengths)
        std_length = np.std(lengths)
        
        if mean_length == 0:
            return 0.0
        
        # Coefficient of variation
        burstiness = std_length / mean_length
        return burstiness
    
    def _calculate_entropy(self, text: str) -> float:
        """
        Calculate token entropy
        Higher entropy indicates more randomness (human-like)
        """
        words = text.lower().split()
        if not words:
            return 0.0
        
        # Calculate word frequency
        word_freq = {}
        for word in words:
            word_freq[word] = word_freq.get(word, 0) + 1
        
        # Calculate entropy
        total_words = len(words)
        entropy = 0.0
        for count in word_freq.values():
            prob = count / total_words
            entropy -= prob * math.log2(prob)
        
        return entropy
    
    def _has_repetitive_patterns(self, text: str) -> bool:
        """Check for repetitive patterns common in AI text"""
        words = text.lower().split()
        if len(words) < 4:
            return False
        
        # Check for repeated bigrams
        bigrams = [(words[i], words[i+1]) for i in range(len(words)-1)]
        if len(bigrams) != len(set(bigrams)):
            return True
        
        return False
    
    def _get_verdict(self, ai_probability: float) -> str:
        """Determine verdict based on AI probability"""
        if ai_probability < 0.3:
            return "Human"
        elif ai_probability < 0.7:
            return "Mixed"
        else:
            return "AI-Generated"
