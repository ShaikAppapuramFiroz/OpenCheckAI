from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer
import numpy as np
from typing import Dict, List, Tuple
import os
import json
import re

class PlagiarismDetector:
    """
    Plagiarism Detection Engine
    Uses multiple techniques:
    1. TF-IDF + Cosine Similarity
    2. Sentence-BERT embeddings
    3. Shingling + Jaccard similarity
    """
    
    def __init__(self):
        print("Initializing Plagiarism Detector...")
        
        # Load sentence transformer for semantic similarity
        try:
            self.sentence_model = SentenceTransformer('all-MiniLM-L6-v2')
            self.sentence_model_loaded = True
            print("✓ Sentence transformer loaded")
        except Exception as e:
            print(f"Warning: Could not load sentence transformer: {e}")
            self.sentence_model_loaded = False
        
        # TF-IDF vectorizer
        self.tfidf_vectorizer = TfidfVectorizer(
            max_features=5000,
            ngram_range=(1, 3),
            stop_words='english'
        )
        
        # Corpus storage
        self.corpus_dir = "corpus"
        os.makedirs(self.corpus_dir, exist_ok=True)
        
        self.corpus_index_file = os.path.join(self.corpus_dir, "index.json")
        self.corpus = self._load_corpus()
        
        print(f"✓ Plagiarism detector initialized with {len(self.corpus)} documents")
    
    def is_ready(self) -> bool:
        """Check if the detector is ready"""
        return self.sentence_model_loaded
    
    def analyze(self, text: str) -> Dict:
        """
        Main analysis function for plagiarism detection
        Returns comprehensive plagiarism results
        """
        if not text or len(text.strip()) < 20:
            return {
                "overall_plagiarism_percentage": 0.0,
                "sources_found": 0,
                "matches": [],
                "sentence_analysis": []
            }
        
        # Split into sentences
        sentences = self._split_into_sentences(text)
        
        # Check against corpus
        matches = []
        sentence_analysis = []
        
        for sentence in sentences:
            if len(sentence.split()) < 5:
                continue
            
            # Find similar documents
            similar_docs = self._find_similar_documents(sentence)
            
            max_similarity = 0.0
            best_match = None
            
            for doc_name, similarity, matching_text in similar_docs:
                if similarity > max_similarity:
                    max_similarity = similarity
                    best_match = {
                        "source": doc_name,
                        "similarity": similarity,
                        "matching_text": matching_text
                    }
            
            # Consider it plagiarized if similarity > 0.75
            is_plagiarized = max_similarity > 0.75
            
            sentence_analysis.append({
                "text": sentence,
                "is_plagiarized": is_plagiarized,
                "similarity": round(max_similarity * 100, 2),
                "source": best_match["source"] if best_match else None
            })
            
            if is_plagiarized and best_match:
                # Check if this source already exists in matches
                existing = next((m for m in matches if m["source"] == best_match["source"]), None)
                if existing:
                    existing["similarity"] = max(existing["similarity"], max_similarity)
                    existing["matched_sentences"] += 1
                else:
                    matches.append({
                        "source": best_match["source"],
                        "similarity": round(max_similarity * 100, 2),
                        "matched_sentences": 1,
                        "sample_text": matching_text[:200]
                    })
        
        # Calculate overall plagiarism percentage
        if sentence_analysis:
            plagiarized_count = sum(1 for s in sentence_analysis if s["is_plagiarized"])
            overall_percentage = (plagiarized_count / len(sentence_analysis)) * 100
        else:
            overall_percentage = 0.0
        
        # Sort matches by similarity
        matches.sort(key=lambda x: x["similarity"], reverse=True)
        
        return {
            "overall_plagiarism_percentage": round(overall_percentage, 2),
            "sources_found": len(matches),
            "matches": matches[:10],  # Top 10 matches
            "sentence_analysis": sentence_analysis,
            "total_sentences_checked": len(sentence_analysis)
        }
    
    def _find_similar_documents(self, query: str) -> List[Tuple[str, float, str]]:
        """
        Find documents similar to the query text
        Returns list of (document_name, similarity_score, matching_text)
        """
        results = []
        
        if not self.corpus:
            return results
        
        # Method 1: TF-IDF + Cosine Similarity
        try:
            corpus_texts = [doc["text"] for doc in self.corpus]
            corpus_names = [doc["name"] for doc in self.corpus]
            
            # Fit and transform
            all_texts = corpus_texts + [query]
            tfidf_matrix = self.tfidf_vectorizer.fit_transform(all_texts)
            
            # Calculate similarity
            query_vector = tfidf_matrix[-1]
            corpus_vectors = tfidf_matrix[:-1]
            
            similarities = cosine_similarity(query_vector, corpus_vectors).flatten()
            
            for name, similarity, text in zip(corpus_names, similarities, corpus_texts):
                if similarity > 0.5:
                    # Find the most similar sentence in the document
                    matching_text = self._find_matching_segment(query, text)
                    results.append((name, similarity, matching_text))
        
        except Exception as e:
            print(f"Error in TF-IDF similarity: {e}")
        
        # Method 2: Sentence embeddings (if available)
        if self.sentence_model_loaded and len(results) < 3:
            try:
                query_embedding = self.sentence_model.encode([query])[0]
                
                for doc in self.corpus:
                    doc_embedding = self.sentence_model.encode([doc["text"][:500]])[0]
                    similarity = np.dot(query_embedding, doc_embedding) / (
                        np.linalg.norm(query_embedding) * np.linalg.norm(doc_embedding)
                    )
                    
                    if similarity > 0.6:
                        matching_text = self._find_matching_segment(query, doc["text"])
                        results.append((doc["name"], similarity, matching_text))
            
            except Exception as e:
                print(f"Error in semantic similarity: {e}")
        
        # Method 3: Shingling (for exact/near-exact matches)
        for doc in self.corpus:
            jaccard = self._jaccard_similarity(query, doc["text"])
            if jaccard > 0.5:
                matching_text = self._find_matching_segment(query, doc["text"])
                results.append((doc["name"], jaccard, matching_text))
        
        # Remove duplicates and sort
        results = list(set(results))
        results.sort(key=lambda x: x[1], reverse=True)
        
        return results[:5]
    
    def _find_matching_segment(self, query: str, document: str) -> str:
        """Find the segment in document that best matches query"""
        doc_sentences = self._split_into_sentences(document)
        
        if not doc_sentences:
            return document[:200]
        
        # Find sentence with most word overlap
        query_words = set(query.lower().split())
        best_match = doc_sentences[0]
        best_overlap = 0
        
        for sentence in doc_sentences:
            sentence_words = set(sentence.lower().split())
            overlap = len(query_words & sentence_words)
            
            if overlap > best_overlap:
                best_overlap = overlap
                best_match = sentence
        
        return best_match
    
    def _jaccard_similarity(self, text1: str, text2: str, shingle_size: int = 3) -> float:
        """
        Calculate Jaccard similarity using shingling
        """
        shingles1 = self._create_shingles(text1, shingle_size)
        shingles2 = self._create_shingles(text2, shingle_size)
        
        if not shingles1 or not shingles2:
            return 0.0
        
        intersection = len(shingles1 & shingles2)
        union = len(shingles1 | shingles2)
        
        return intersection / union if union > 0 else 0.0
    
    def _create_shingles(self, text: str, k: int) -> set:
        """Create k-shingles from text"""
        text = text.lower()
        words = text.split()
        
        if len(words) < k:
            return {text}
        
        shingles = set()
        for i in range(len(words) - k + 1):
            shingle = ' '.join(words[i:i+k])
            shingles.add(shingle)
        
        return shingles
    
    def _split_into_sentences(self, text: str) -> List[str]:
        """Split text into sentences"""
        sentences = re.split(r'[.!?]+', text)
        return [s.strip() for s in sentences if s.strip() and len(s.split()) > 3]
    
    def add_to_corpus(self, document_name: str, text: str):
        """Add a document to the corpus"""
        self.corpus.append({
            "name": document_name,
            "text": text
        })
        self._save_corpus()
        print(f"Added '{document_name}' to corpus")
    
    def get_corpus_size(self) -> int:
        """Get number of documents in corpus"""
        return len(self.corpus)
    
    def _load_corpus(self) -> List[Dict]:
        """Load corpus from disk"""
        if os.path.exists(self.corpus_index_file):
            try:
                with open(self.corpus_index_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Error loading corpus: {e}")
        
        # If no index exists, scan corpus directory
        corpus = []
        for filename in os.listdir(self.corpus_dir):
            if filename.endswith('.txt'):
                file_path = os.path.join(self.corpus_dir, filename)
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        text = f.read()
                        corpus.append({
                            "name": filename,
                            "text": text
                        })
                except Exception as e:
                    print(f"Error reading {filename}: {e}")
        
        return corpus
    
    def _save_corpus(self):
        """Save corpus index to disk"""
        try:
            with open(self.corpus_index_file, 'w') as f:
                json.dump(self.corpus, f, indent=2)
        except Exception as e:
            print(f"Error saving corpus: {e}")
