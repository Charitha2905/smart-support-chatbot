"""Hybrid lexical and semantic retrieval over Acme's Markdown knowledge base."""

from __future__ import annotations

import logging
import re

from app.core.config import GEMINI_API_KEY, GEMINI_EMBEDDING_MODEL, KNOWLEDGE_DIR

log = logging.getLogger(__name__)

STOP_WORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "do", "does", "did", "i", "you", "we", "they", "he", "she", "it",
    "my", "your", "our", "their", "this", "that", "these", "those", "what",
    "which", "who", "when", "where", "why", "how", "can", "could", "would",
    "should", "will", "shall", "have", "has", "had", "if", "in", "on", "at",
    "to", "for", "of", "and", "or", "but", "with", "from", "by", "about",
    "me", "please", "tell", "give", "help", "much", "long", "time",
    "get", "getting", "usually", "typically", "standard", "business",
}

CANONICAL = {
    "delivery": "shipping", "deliveries": "shipping", "delivered": "shipping",
    "deliver": "shipping", "arrive": "shipping", "arrives": "shipping",
    "receive": "shipping", "received": "shipping", "receipt": "shipping",
    "arrival": "shipping", "arriving": "shipping", "late": "delay",
    "delayed": "delay", "delaying": "delay", "delays": "delay",
    "package": "order", "parcel": "order", "shipment": "shipping",
    "shipments": "shipping", "shipped": "dispatch", "dispatching": "dispatch",
    "dispatched": "dispatch", "orders": "order", "products": "product",
}

INTENT_TERMS = {
    "shipping": {"ship", "shipping", "dispatch", "order", "delay", "tracking", "free", "cost"},
    "returns": {"return", "refund", "damaged", "warranty"},
    "products": {"product", "price", "cost", "bottle", "pack", "tote"},
}


def tokenize(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.casefold())
    normalized = set()
    for word in words:
        if word in STOP_WORDS:
            continue
        word = CANONICAL.get(word, word)
        if word.endswith("ies") and len(word) > 4:
            word = word[:-3] + "y"
        elif word.endswith("ing") and len(word) > 5:
            word = word[:-3]
        elif word.endswith("ed") and len(word) > 4:
            word = word[:-2]
        elif word.endswith("s") and len(word) > 3:
            word = word[:-1]
        normalized.add(word)
    return normalized


def _intent(query: str) -> str | None:
    terms = tokenize(query)
    for intent, markers in INTENT_TERMS.items():
        if terms & markers:
            return intent
    return None


def _key(chunk: dict) -> tuple[str, str, str]:
    return (chunk.get("source", ""), chunk.get("section", ""), " ".join(sorted(tokenize(chunk["text"]))))


class KnowledgeBase:
    def __init__(self):
        from langchain_text_splitters import RecursiveCharacterTextSplitter

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=520, chunk_overlap=65,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        self.chunks: list[dict] = []
        self.index = None
        for path in sorted(KNOWLEDGE_DIR.glob("*.md")):
            # Explicit UTF-8 and replacement preserve startup if a customer-supplied
            # document contains one malformed byte while keeping ordinary text intact.
            content = path.read_text(encoding="utf-8", errors="replace")
            sections = re.split(r"(?=^#{1,3}\s+)", content, flags=re.MULTILINE)
            for raw_section in sections:
                section = raw_section.strip()
                if not section:
                    continue
                heading = re.match(r"^#{1,3}\s+(.+)", section)
                title = heading.group(1).strip() if heading else path.stem.replace("_", " ").title()
                for text in splitter.split_text(section):
                    if len(tokenize(text)) >= 2:
                        self.chunks.append({"text": text.strip(), "source": path.name, "section": title})

        log.info("Knowledge base loaded with %d chunks from %s", len(self.chunks), KNOWLEDGE_DIR)
        if GEMINI_API_KEY and self.chunks:
            try:
                from langchain_community.vectorstores import FAISS
                from langchain_core.documents import Document
                from langchain_google_genai import GoogleGenerativeAIEmbeddings

                embeddings = GoogleGenerativeAIEmbeddings(
                    model=GEMINI_EMBEDDING_MODEL, google_api_key=GEMINI_API_KEY
                )
                docs = [Document(page_content=c["text"], metadata={"source": c["source"], "section": c["section"]}) for c in self.chunks]
                self.index = FAISS.from_documents(docs, embeddings, normalize_L2=True)
                log.info("FAISS semantic index created for %d chunks", len(docs))
            except Exception:
                log.exception("FAISS unavailable; lexical retrieval remains enabled")

    @staticmethod
    def _lexical_score(query_terms: set[str], chunk: dict, intent: str | None) -> float:
        text_terms = tokenize(chunk["text"])
        section_terms = tokenize(chunk.get("section", ""))
        if not query_terms:
            return 0.0
        overlap = len(query_terms & (text_terms | section_terms)) / len(query_terms)
        # A small section prior breaks ties but cannot make an unrelated query relevant.
        if intent == "shipping" and "shipping" in section_terms:
            overlap = min(1.0, overlap + 0.12)
        return overlap

    @staticmethod
    def _semantic_score(distance: float) -> float:
        # FAISS uses normalized vectors and squared L2: cosine = 1 - distance/2.
        return max(0.0, min(1.0, 1.0 - float(distance) / 2.0))

    def search(self, query: str, k: int = 4):
        query_terms = tokenize(query)
        if not query_terms:
            return []
        intent = _intent(query)
        candidates: dict[tuple, dict] = {}

        # Lexical retrieval is independent of FAISS availability.
        lexical = []
        for chunk in self.chunks:
            score = self._lexical_score(query_terms, chunk, intent)
            if score >= 0.18:
                lexical.append((score, chunk))
        lexical.sort(key=lambda item: item[0], reverse=True)
        for rank, (score, chunk) in enumerate(lexical[:max(k * 3, 8)], 1):
            candidates[_key(chunk)] = {**chunk, "lexical_score": score, "semantic_score": None, "_lexical_rank": rank}

        # Semantic search must run even with zero lexical matches.
        if self.index is not None:
            try:
                for rank, (doc, distance) in enumerate(
                    self.index.similarity_search_with_score(query, k=min(max(k * 3, 8), len(self.chunks))), 1
                ):
                    score = self._semantic_score(distance)
                    if score < 0.55:
                        continue
                    chunk = {"text": doc.page_content.strip(), "source": doc.metadata.get("source", ""), "section": doc.metadata.get("section", "")}
                    key = _key(chunk)
                    if key not in candidates:
                        candidates[key] = {**chunk, "lexical_score": 0.0, "semantic_score": score}
                    else:
                        candidates[key]["semantic_score"] = score
                    candidates[key]["_semantic_rank"] = rank
            except Exception:
                log.exception("FAISS search failed; returning lexical candidates")

        ranked = []
        for chunk in candidates.values():
            lexical_score = chunk.get("lexical_score", 0.0)
            semantic_score = chunk.get("semantic_score")
            if semantic_score is None:
                confidence = lexical_score
            elif lexical_score:
                confidence = 0.65 * semantic_score + 0.35 * lexical_score
            else:
                confidence = semantic_score
            # The lexical path also rejects unrelated queries: no topical evidence,
            # no section prior, no accidental title-only hit.
            if confidence < 0.24:
                continue
            chunk["confidence"] = round(confidence, 3)
            chunk["retrieval"] = "hybrid" if semantic_score is not None and lexical_score else ("semantic" if semantic_score is not None else "lexical")
            chunk["_rank"] = confidence + 0.001 / (20 + chunk.get("_lexical_rank", 100)) + 0.001 / (20 + chunk.get("_semantic_rank", 100))
            ranked.append(chunk)
        ranked.sort(key=lambda c: c["_rank"], reverse=True)
        results = []
        seen = set()
        for item in ranked:
            key = _key(item)
            if key in seen:
                continue
            seen.add(key)
            results.append({key: value for key, value in item.items() if not key.startswith("_")})
            if len(results) >= max(1, k):
                break
        log.info("RAG query intent=%s lexical=%d semantic=%s returned=%d", intent, len(lexical), bool(self.index), len(results))
        return results
