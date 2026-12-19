from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

from app.services import assistant, knowledge
from app.core import config


@pytest.fixture
def kb(monkeypatch):
    monkeypatch.setattr(knowledge, "KNOWLEDGE_DIR", Path(__file__).resolve().parents[2] / "knowledge")
    monkeypatch.setattr(knowledge, "GEMINI_API_KEY", "")
    monkeypatch.setattr(assistant, "GEMINI_API_KEY", "")
    return knowledge.KnowledgeBase()


@pytest.mark.parametrize("question", [
    "How much time to receive order?",
    "My order is getting delayed",
    "When will my package arrive?",
    "How long does shipping take?",
])
def test_shipping_questions_retrieve_grounded_answer_without_ticket(kb, question):
    passages = kb.search(question)
    assert passages
    assert any(p["section"].casefold() == "shipping" for p in passages)
    answer, confidence, sources, escalated = assistant.respond(question, [], passages)
    assert "1–2 business days" in answer
    assert "3–5 business days after dispatch" in answer
    assert "tracking link is emailed after dispatch" in answer
    assert not escalated
    assert confidence > 0
    assert "company_faq.md" in sources
    if "my order" in question.casefold():
        assert "can’t see live tracking" in answer
        assert "order number and checkout email" in answer


def test_irrelevant_query_does_not_match_or_invent(kb):
    assert kb.search("What is the capital of France?") == []
    answer, confidence, sources, escalated = assistant.respond("What is the capital of France?", [], [])
    assert "couldn’t find" in answer
    assert confidence == 0
    assert sources == []
    assert escalated


def test_missing_gemini_key_uses_grounded_local_answer(kb, monkeypatch):
    monkeypatch.setattr(assistant, "GEMINI_API_KEY", "")
    passages = kb.search("How long does shipping take?")
    answer, _, _, escalated = assistant.respond("How long does shipping take?", [], passages)
    assert "3–5 business days after dispatch" in answer
    assert not escalated


def test_faiss_unavailable_keeps_lexical_retrieval(kb):
    assert kb.index is None
    assert any(p["section"].casefold() == "shipping" for p in kb.search("How long does shipping take?"))


def test_faiss_initialization_failure_falls_back_to_lexical(monkeypatch):
    monkeypatch.setattr(knowledge, "KNOWLEDGE_DIR", Path(__file__).resolve().parents[2] / "knowledge")
    monkeypatch.setattr(knowledge, "GEMINI_API_KEY", "test-only-key")

    class BrokenEmbeddings:
        def __init__(self, **kwargs):
            raise RuntimeError("simulated embedding service unavailable")

    monkeypatch.setitem(sys.modules, "langchain_google_genai", SimpleNamespace(GoogleGenerativeAIEmbeddings=BrokenEmbeddings))
    instance = knowledge.KnowledgeBase()
    assert instance.index is None
    assert any(p["section"].casefold() == "shipping" for p in instance.search("How long does shipping take?"))


def test_semantic_search_runs_without_lexical_candidates(kb):
    class SemanticIndex:
        def similarity_search_with_score(self, query, k):
            from langchain_core.documents import Document
            shipping = next(c for c in kb.chunks if c["section"].casefold() == "shipping")
            return [(Document(page_content=shipping["text"], metadata={"source": shipping["source"], "section": shipping["section"]}), 0.3)]

    kb.index = SemanticIndex()
    results = kb.search("fulfillment duration")
    assert results
    assert results[0]["section"] == "Shipping"
    assert results[0]["retrieval"] == "semantic"

    class WeakSemanticIndex:
        def similarity_search_with_score(self, query, k):
            from langchain_core.documents import Document
            return [(Document(page_content="Unrelated passage", metadata={"source": "other.md", "section": "Other"}), 1.0)]

    kb.index = WeakSemanticIndex()
    assert kb.search("fulfillment duration") == []


def test_source_filename_and_section_are_preserved(kb):
    result = kb.search("When will my package arrive?")[0]
    assert result["source"] == "company_faq.md"
    assert result["section"] == "Shipping"


def test_relative_knowledge_dir_is_resolved_from_project_root(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    assert config._project_path("./knowledge") == (config.ROOT / "knowledge").resolve()


@pytest.mark.parametrize("question", ["i didn't get my parcel", "when will i receive order>"])
def test_reported_customer_wording_gets_shipping_help(kb, question):
    passages = kb.search(question)
    assert any(p["section"] == "Shipping" for p in passages)
    answer, _, _, escalated = assistant.respond(question, [], passages)
    assert "3–5 business days after dispatch" in answer
    assert not escalated
    if "parcel" in question:
        assert "can’t see live tracking" in answer


def test_invalid_utf8_in_knowledge_does_not_crash(monkeypatch, tmp_path):
    (tmp_path / "faq.md").write_bytes(b"## Shipping\nOrders ship in 3-5 days.\xff")
    monkeypatch.setattr(knowledge, "KNOWLEDGE_DIR", tmp_path)
    monkeypatch.setattr(knowledge, "GEMINI_API_KEY", "")
    instance = knowledge.KnowledgeBase()
    assert instance.chunks
    assert instance.chunks[0]["source"] == "faq.md"
