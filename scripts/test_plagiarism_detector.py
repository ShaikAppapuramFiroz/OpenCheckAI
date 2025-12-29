"""
Test script for Plagiarism Detection Engine
"""

import sys
sys.path.append('..')

from backend.plagiarism_detector import PlagiarismDetector

def test_plagiarism_detector():
    print("=" * 60)
    print("Testing Plagiarism Detection Engine")
    print("=" * 60)
    print()
    
    # Initialize detector
    print("Initializing plagiarism detector...")
    detector = PlagiarismDetector()
    
    if not detector.is_ready():
        print("Warning: Sentence model not loaded, using TF-IDF only")
    
    print(f"Corpus size: {detector.get_corpus_size()} documents")
    print()
    
    # Test original text
    original_text = """
    Quantum computing represents a revolutionary approach to information processing
    that leverages quantum mechanical phenomena. Unlike classical bits that exist in
    states of 0 or 1, quantum bits or qubits can exist in superposition states.
    This property enables quantum computers to process vast amounts of information
    simultaneously, potentially solving problems that are intractable for classical computers.
    """
    
    # Test plagiarized text (similar to corpus)
    plagiarized_text = """
    Machine learning is a subset of artificial intelligence that focuses on developing
    algorithms and statistical models. These algorithms enable computers to improve
    performance on specific tasks through experience. The field includes supervised
    learning, unsupervised learning, and reinforcement learning approaches.
    """
    
    # Test original text
    print("Testing Original Text:")
    print("-" * 60)
    print(original_text.strip())
    print("-" * 60)
    results = detector.analyze(original_text)
    print(f"Plagiarism Percentage: {results['overall_plagiarism_percentage']}%")
    print(f"Sources Found: {results['sources_found']}")
    if results['matches']:
        print("Matches:")
        for match in results['matches']:
            print(f"  - {match['source']}: {match['similarity']}% similarity")
    print()
    
    # Test plagiarized text
    print("Testing Potentially Plagiarized Text:")
    print("-" * 60)
    print(plagiarized_text.strip())
    print("-" * 60)
    results = detector.analyze(plagiarized_text)
    print(f"Plagiarism Percentage: {results['overall_plagiarism_percentage']}%")
    print(f"Sources Found: {results['sources_found']}")
    if results['matches']:
        print("Matches:")
        for match in results['matches']:
            print(f"  - {match['source']}: {match['similarity']}% similarity")
            print(f"    Matched sentences: {match['matched_sentences']}")
    print()
    
    print("=" * 60)
    print("Plagiarism detector test complete!")
    print("=" * 60)

if __name__ == "__main__":
    test_plagiarism_detector()
