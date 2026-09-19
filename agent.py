import os
import json
import time
from pathlib import Path
from typing import Dict, List
from dataclasses import dataclass, asdict
from sentence_transformers import SentenceTransformer
from groq import Groq
from dotenv import load_dotenv

load_dotenv()


@dataclass
class RetrievalResult:
    doc_id: str
    content: str
    score: float


@dataclass
class RAGAnswer:
    answer: str
    cited_doc_ids: List[str]
    confidence: str
    
    def to_dict(self):
        return asdict(self)


class RunbookCorpus:
    
    def __init__(self, runbooks_dir: str = "./runbooks"):
        self.runbooks_dir = Path(runbooks_dir)
        self.documents = {}
        self.embedder = SentenceTransformer('all-MiniLM-L6-v2')
        self.embeddings = None
        self.doc_ids = []
        
        self._load_documents()
    
    def _load_documents(self):
        files = sorted(self.runbooks_dir.glob("RB-*.md"))
        
        for filepath in files:
            doc_id = filepath.stem.split("_")[0]
            with open(filepath, 'r') as f:
                content = f.read()
            
            self.documents[doc_id] = content
            self.doc_ids.append(doc_id)
            print(f"  ✓ Loaded {doc_id}")
        
        print(f"✓ Loaded {len(self.documents)} runbooks\n")
        
        contents = [self.documents[doc_id] for doc_id in self.doc_ids]
        self.embeddings = self.embedder.encode(contents)
    
    def retrieve(self, query: str, top_k: int = 5) -> List[RetrievalResult]:
        query_embedding = self.embedder.encode(query)
        
        scores = []
        for i, embedding in enumerate(self.embeddings):
            similarity = self._cosine_similarity(query_embedding, embedding)
            scores.append((self.doc_ids[i], similarity))
        
        scores.sort(key=lambda x: x[1], reverse=True)
        
        results = []
        for doc_id, score in scores[:top_k]:
            results.append(RetrievalResult(
                doc_id=doc_id,
                content=self.documents[doc_id],
                score=score
            ))
        
        return results
    
    @staticmethod
    def _cosine_similarity(vec1, vec2):
        import numpy as np
        return np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))


class GroqRAGAgent:
    
    def __init__(self, runbooks_dir: str = "./runbooks", model: str = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")):
        print("🚀 Initializing Groq RAG Agent...\n")
        
        self.corpus = RunbookCorpus(runbooks_dir)
        self.model = model
        
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY not set. Get key: https://console.groq.com")
        
        self.client = Groq(api_key=api_key)
        print(f"✓ Model: {model}")
        print(f"✓ Ready to answer questions!\n")
    
    def answer_question(self, question: str) -> Dict:
        start_time = time.time()
        
        print(f"📖 Processing: {question[:60]}...\n")
        
        docs = self.corpus.retrieve(question, top_k=5)
        print(f"  ✓ Retrieved {len(docs)} documents")
        for doc in docs:
            print(f"    - {doc.doc_id} (score: {doc.score:.3f})")
        
        context = self._format_context(docs)
        system_prompt = """You are a helpful assistant for operational runbooks.

Answer based on provided excerpts. Cite which docs (RB-001, etc.) you use.

Return JSON:
{
    "answer": "...",
    "cited_doc_ids": ["RB-001"],
    "confidence": "high"  // high, medium, low, or no_match
}"""
        
        user_message = f"""Runbooks:

{context}

---

Question: {question}

Respond ONLY with JSON."""
        
        print("  ✓ Prompt built")
        
        print("  ✓ Calling Groq...")
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            temperature=0.7,
            max_tokens=1024
        )
        
        groq_response = response.choices[0].message.content
        tokens = response.usage.prompt_tokens + response.usage.completion_tokens
        print(f"  ✓ Response received ({tokens} tokens)")
        
        try:
            cleaned = groq_response.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.split("```")[1]
                if cleaned.startswith("json"):
                    cleaned = cleaned[4:]
            
            parsed = json.loads(cleaned)
        except:
            parsed = {
                "answer": "Failed to parse response",
                "cited_doc_ids": [],
                "confidence": "no_match"
            }
        
        valid_ids = {doc.doc_id for doc in docs}
        cited = [id for id in parsed.get("cited_doc_ids", []) if id in valid_ids]
        
        
        return RAGAnswer(
            answer=parsed.get("answer", "No answer"),
            cited_doc_ids=cited,
            confidence=parsed.get("confidence", "low")
        ).to_dict()
    
    def _format_context(self, docs: List[RetrievalResult]) -> str:
        context = ""
        for i, doc in enumerate(docs, 1):
            summary = doc.content[:800]
            if len(doc.content) > 800:
                summary += "\n... [truncated]"
            
            context += f"\n### {i}. {doc.doc_id}\nScore: {doc.score:.2f}\n\n{summary}\n\n---\n"
        
        return context.strip()


if __name__ == "__main__":
    try:
        if not os.getenv("GROQ_API_KEY"):
            raise ValueError("GROQ_API_KEY not set")
        
        agent = GroqRAGAgent()
        
        print("="*70)
        print("RAG AGENT - INTERACTIVE CHAT")
        print("="*70)
        print("Type 'exit' to quit\n")
        
        while True:
            try:
                user_input = input("You: ").strip()
                
                if user_input.lower() == "exit":
                    print("\nGoodbye!")
                    break
                
                if not user_input:
                    continue
                
                print()
                result = agent.answer_question(user_input)
                
                print("\nAgent:")
                print(result["answer"])
                print(f"\nCited: {result['cited_doc_ids']}")
                print(f"Confidence: {result['confidence']}")
                print("="*70 + "\n")
                
            except KeyboardInterrupt:
                print("\n\nGoodbye!")
                break
            except Exception as e:
                print(f"Error: {e}\n")
    
    except Exception as e:
        print(f"Fatal: {e}")
        exit(1)