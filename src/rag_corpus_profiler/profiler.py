from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator, ConfigDict
import pandas as pd
import numpy as np
import torch
from sentence_transformers import SentenceTransformer, util
from rag_corpus_profiler.report import ReportGenerator
from rag_corpus_profiler.pii import PIIScanner
import os
import sys
import json
import argparse

# --- optional imports ---
try:
    import docx
except ImportError:
    docx = None

class Document(BaseModel):
    id: str = Field(..., description="Unique identifier")
    content: str = Field(..., description="Text content")
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    # Analysis fields
    embedding: Optional[Any] = Field(default=None, exclude=True) 
    duplicate_of: Optional[str] = None
    similarity_score: float = 0.0 
    quality_score: float = 1.0
    pii_detected: List[str] = Field(default_factory=list)
    token_count: int = 0

    model_config = ConfigDict(arbitrary_types_allowed=True)

    @field_validator('content')
    @classmethod
    def content_must_not_be_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Empty content')
        return v

class CorpusProfile:
    def __init__(self, documents: List[Dict[str, Any]], model_name: str = 'all-MiniLM-L6-v2'):
        print(f"🔄 Validating {len(documents)} chunks...")
        self.documents = [Document(**doc) for doc in documents]
        
        print(f"🧠 Loading embedding model: {model_name}...")
        self.model = SentenceTransformer(model_name)
        self.pii_scanner = PIIScanner()
        self.analysis_df = None
        self.coverage_report = [] 

    def analyze(self, duplicate_threshold: float = 0.85):
        self._check_quality_and_pii()
        self._compute_embeddings()
        self._detect_semantic_duplicates(threshold=duplicate_threshold)
        self.analysis_df = self.generate_summary()
        return self.analysis_df

    def analyze_coverage(self, queries: List[str], threshold: float = 0.60):
        """
        Checks if the provided queries are answered by the corpus.
        GAP = No document has similarity > threshold.
        """
        print(f"🕵️  Analyzing coverage for {len(queries)} queries...")
        
        # 1. Embed Queries
        device = "mps" if torch.backends.mps.is_available() else "cpu"
        query_embeddings = self.model.encode(queries, convert_to_tensor=True, device=device, show_progress_bar=True)
        
        # FIX: Move to CPU immediately to match document embeddings (Prevents Crash)
        query_embeddings = query_embeddings.cpu()
        
        # 2. Get Document Embeddings Matrix (Already on CPU)
        doc_embeddings = torch.stack([doc.embedding for doc in self.documents])
        
        # 3. Compute Similarity (CPU vs CPU)
        cosine_scores = util.cos_sim(query_embeddings, doc_embeddings)
        
        # 4. Find best match for each query
        self.coverage_report = []
        
        for i, query in enumerate(queries):
            best_score = torch.max(cosine_scores[i]).item()
            status = "COVERED" if best_score >= threshold else "GAP"
            
            self.coverage_report.append({
                "query": query,
                "best_score": round(best_score, 3),
                "status": status
            })
            
        gaps = [r for r in self.coverage_report if r['status'] == 'GAP']
        print(f"⚠️  Identified {len(gaps)} Coverage Gaps.")

    def save_report(self, filename: str = "corpus_health.html"):
        if self.analysis_df is None:
            raise ValueError("Run .analyze() first.")
        print(f"🎨 Generating report: {filename}...")
        ReportGenerator(self.analysis_df, self.coverage_report).generate(filename)

    def _check_quality_and_pii(self):
        print("🔍 Scanning for PII, density, and token usage...")
        for doc in self.documents:
            word_count = len(doc.content.split())
            doc.token_count = int(word_count * 1.3)

            if len(doc.content) < 50:
                doc.quality_score -= 0.5
            
            findings = self.pii_scanner.scan(doc.content)
            if findings:
                doc.pii_detected = findings
                doc.quality_score -= 0.8 
                print(f"   ⚠️  PII Found in {doc.id}: {findings}")

    def _compute_embeddings(self):
        print("⚗️  Computing embeddings...")
        texts = [doc.content for doc in self.documents]
        device = "mps" if torch.backends.mps.is_available() else "cpu"
        embeddings = self.model.encode(texts, convert_to_tensor=True, device=device, show_progress_bar=True)
        
        # Store on CPU to save GPU memory
        embeddings_cpu = embeddings.cpu()
        for i, doc in enumerate(self.documents):
            doc.embedding = embeddings_cpu[i]

    def _detect_semantic_duplicates(self, threshold: float):
        print(f"👯 Detecting duplicates (Threshold: {threshold})...")
        embeddings_list = [doc.embedding for doc in self.documents]
        if not embeddings_list: return

        embeddings_matrix = torch.stack(embeddings_list)
        cosine_scores = util.cos_sim(embeddings_matrix, embeddings_matrix)
        rows, cols = cosine_scores.shape
        duplicates_found = 0
        for i in range(rows):
            if self.documents[i].duplicate_of: continue
            for j in range(i + 1, cols):
                score = cosine_scores[i][j].item()
                if score > threshold:
                    self.documents[j].duplicate_of = self.documents[i].id
                    self.documents[j].similarity_score = score
                    self.documents[j].quality_score = 0.0 
                    duplicates_found += 1
        print(f"✅ Found {duplicates_found} duplicates.")

    def generate_summary(self) -> pd.DataFrame:
        data = [doc.model_dump() for doc in self.documents]
        df = pd.DataFrame(data)
        def get_status(row):
            if row['duplicate_of']: return 'DUPLICATE'
            if row['pii_detected']: return 'SENSITIVE'
            if row['quality_score'] < 0.7: return 'LOW_QUALITY'
            return 'OK'
        df['status'] = df.apply(get_status, axis=1)
        return df

# --- Ingestion ---
def read_docx(file_path: str) -> str:
    if docx is None: raise ImportError("Run 'pip install python-docx'")
    doc = docx.Document(file_path)
    full_text = [p.text for p in doc.paragraphs if p.text.strip()]
    return "\n\n".join(full_text)

def chunk_text(text: str) -> List[Dict[str, Any]]:
    paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
    chunks = []
    for i, p in enumerate(paragraphs):
        chunks.append({"id": f"chunk_{i:04d}", "content": p, "metadata": {"source": "file"}})
    return chunks

# --- Main Entry Point ---
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="RAG Corpus Profiler")
    parser.add_argument("path", help="Path to input file (.json, .txt, .docx)")
    parser.add_argument("--queries", help="Path to query file", default=None)
    parser.add_argument("--threshold", type=float, default=0.85, help="Similarity threshold")
    parser.add_argument("--out", default="report.html", help="Report filename")
    parser.add_argument("--strict", action="store_true", help="CI/CD mode")
    
    args = parser.parse_args()
    
    try:
        if args.path.endswith('.json'):
            with open(args.path, 'r') as f: docs = json.load(f)
        elif args.path.endswith('.docx'):
            docs = chunk_text(read_docx(args.path))
        else:
            with open(args.path, 'r', encoding='utf-8') as f: docs = chunk_text(f.read())
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)

    profiler = CorpusProfile(docs)
    df = profiler.analyze(duplicate_threshold=args.threshold)
    
    # 3. Analyze Coverage
    if args.queries:
        try:
            with open(args.queries, 'r') as f:
                queries = [line.strip() for line in f if line.strip()]
            profiler.analyze_coverage(queries)
        except Exception as e:
            print(f"⚠️ Error loading queries: {e}")

    # 4. Stats & Report
    total_tokens = df['token_count'].sum()
    
    # --- FIX: Ensure variable name matches the print statement ---
    duplicate_tokens = df[df['status'] == 'DUPLICATE']['token_count'].sum()
    
    savings_pct = (duplicate_tokens / total_tokens * 100) if total_tokens > 0 else 0
    pii_count = len(df[df['status'] == 'SENSITIVE'])
    
    print("\n📊 ROI & IMPACT REPORT:")
    print(f"   💰 Total Tokens:      {total_tokens:,}")
    print(f"   🗑️  Wasted Tokens:     {duplicate_tokens:,} ({savings_pct:.1f}% Savings)")
    print(f"   🚨 PII Violations:    {pii_count}")
    
    profiler.save_report(args.out)

    if args.strict:
        if pii_count > 0: sys.exit(1)
        if savings_pct > 20: sys.exit(1)
        sys.exit(0)