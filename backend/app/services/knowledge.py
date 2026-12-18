
"""Knowledge retrieval using FAISS with a relevance-filtered lexical fallback."""

import logging
import re

from app.core.config import (
    GEMINI_API_KEY,
    GEMINI_EMBEDDING_MODEL,
    KNOWLEDGE_DIR,
)

log = logging.getLogger(__name__)

STOP_WORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been",
    "do", "does", "did", "i", "you", "we", "they", "he", "she",
    "it", "my", "your", "our", "their", "this", "that", "these",
    "those", "what", "which", "who", "when", "where", "why",
    "how", "can", "could", "would", "should", "will", "shall",
    "have", "has", "had", "if", "in", "on", "at", "to", "for",
    "of", "and", "or", "but", "with", "from", "by", "about",
    "me", "please", "tell", "give", "help"
}

SYNONYMS = {
    "product": "item",
    "products": "item",
    "arrives": "arrive",
    "arrived": "arrive",
    "damaged": "damage",
    "damaging": "damage",
    "returns": "return",
    "refunds": "refund",
    "refunded": "refund",
    "returning": "return",
}


def tokenize(text):
    words = re.findall(r"[a-z0-9]+", text.lower())
    result = []

    for word in words:
        if word in STOP_WORDS:
            continue

        word = SYNONYMS.get(word, word)

        if word.endswith("ies") and len(word) > 4:
            word = word[:-3] + "y"
        elif word.endswith("s") and len(word) > 3:
            word = word[:-1]

        result.append(word)

    return set(result)


class KnowledgeBase:

    def __init__(self):
        from langchain_text_splitters import RecursiveCharacterTextSplitter

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=420,
            chunk_overlap=50,
            separators=["\n\n", "\n", ". ", " ", ""]
        )

        self.chunks = []
        self.index = None

        for path in sorted(KNOWLEDGE_DIR.glob("*.md")):
            content = path.read_text(encoding="utf-8")

            # Split documents by Markdown headings first.
            sections = re.split(
                r"(?=^#{1,3}\s+)",
                content,
                flags=re.MULTILINE
            )

            for section in sections:
                section = section.strip()

                if not section:
                    continue

                heading_match = re.match(r"^#{1,3}\s+(.+)", section)
                heading = heading_match.group(1) if heading_match else ""

                parts = splitter.split_text(section)

                for part in parts:
                    if len(tokenize(part)) >= 3:
                        self.chunks.append({
                            "text": part,
                            "source": path.name,
                            "section": heading
                        })

        log.info("Knowledge base loaded with %s chunks", len(self.chunks))

        # Build FAISS index when Gemini embeddings are configured.
        if GEMINI_API_KEY and self.chunks:
            try:
                from langchain_google_genai import GoogleGenerativeAIEmbeddings
                from langchain_community.vectorstores import FAISS
                from langchain_core.documents import Document

                embeddings = GoogleGenerativeAIEmbeddings(
                    model=GEMINI_EMBEDDING_MODEL,
                    google_api_key=GEMINI_API_KEY
                )

                documents = [
                    Document(
                        page_content=chunk["text"],
                        metadata={
                            "source": chunk["source"],
                            "section": chunk["section"]
                        }
                    )
                    for chunk in self.chunks
                ]

                self.index = FAISS.from_documents(documents, embeddings)
                log.info("FAISS knowledge index created successfully")

            except Exception as exc:
                log.warning(
                    "FAISS unavailable; using lexical retrieval: %s", exc
                )

    def search(self, query: str, k: int = 4):
        query_words = tokenize(query)

        if not query_words:
            return []

        # Calculate meaningful keyword overlap.
        scored = []

        for chunk in self.chunks:
            chunk_words = tokenize(chunk["text"])

            if not chunk_words:
                continue

            overlap = query_words & chunk_words

            if not overlap:
                continue

            # Query coverage: proportion of meaningful query words found.
            coverage = len(overlap) / len(query_words)

            # Avoid accepting weak matches.
            confidence = coverage

            scored.append({
                **chunk,
                "confidence": round(confidence, 3)
            })

        # Optionally use FAISS to help rank relevant lexical candidates.
        if self.index and scored:
            try:
                vector_results = self.index.similarity_search(
                    query, k=min(k * 3, len(self.chunks))
                )

                vector_texts = {
                    doc.page_content for doc in vector_results
                }

                for item in scored:
                    item["_semantic_rank"] = (
                        1 if item["text"] in vector_texts else 0
                    )

            except Exception as exc:
                log.warning("FAISS retrieval failed: %s", exc)

        # Reject weak or unrelated matches.
        relevant = [
            item for item in scored
            if item["confidence"] >= 0.25
        ]

        relevant.sort(
            key=lambda item: (
                item.get("_semantic_rank", 0),
                item["confidence"]
            ),
            reverse=True
        )

        for item in relevant:
            item.pop("_semantic_rank", None)

        log.info(
            "Query '%s': %s relevant chunks found",
            query,
            len(relevant)
        )

        return relevant[:k]
