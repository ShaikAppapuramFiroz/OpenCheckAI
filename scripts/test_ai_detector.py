"""
Test script for AI Detection Engine
Tests the AI detector with sample texts
"""

import sys
sys.path.append('..')

from backend.ai_detector import AIDetector

def test_ai_detector():
    print("=" * 60)
    print("Testing AI Detection Engine")
    print("=" * 60)
    print()
    
    # Initialize detector
    print("Initializing AI detector...")
    detector = AIDetector()
    
    if not detector.is_ready():
        print("Warning: Model not fully loaded, using fallback detection")
    
    print()
    
    # Test texts
    human_text = """
    I went to the store yesterday and it was crazy busy. There were like so many people! 
    I couldn't find what I needed. The lines were super long too. Anyway, I just left 
    and went home. Maybe I'll try again tomorrow.
    """
    
    ai_text = """
    The implementation of artificial intelligence in modern society presents numerous 
    opportunities and challenges. Organizations must carefully consider the ethical 
    implications while leveraging technological advancements. Furthermore, the integration 
    of AI systems requires comprehensive frameworks to ensure optimal outcomes and 
    maintain societal benefits.
    """
    
    # Test human text
    print("Testing Human-Written Text:")
    print("-" * 60)
    print(human_text.strip())
    print("-" * 60)
    results = detector.analyze(human_text)
    print(f"AI Probability: {results['overall_ai_probability']}%")
    print(f"Verdict: {results['verdict']}")
    print(f"Metrics: Perplexity={results['metrics']['perplexity']}, "
          f"Burstiness={results['metrics']['burstiness']}, "
          f"Entropy={results['metrics']['entropy']}")
    print()
    
    # Test AI text
    print("Testing AI-Generated Text:")
    print("-" * 60)
    print(ai_text.strip())
    print("-" * 60)
    results = detector.analyze(ai_text)
    print(f"AI Probability: {results['overall_ai_probability']}%")
    print(f"Verdict: {results['verdict']}")
    print(f"Metrics: Perplexity={results['metrics']['perplexity']}, "
          f"Burstiness={results['metrics']['burstiness']}, "
          f"Entropy={results['metrics']['entropy']}")
    print()
    
    print("=" * 60)
    print("AI Detector test complete!")
    print("=" * 60)

if __name__ == "__main__":
    test_ai_detector()
