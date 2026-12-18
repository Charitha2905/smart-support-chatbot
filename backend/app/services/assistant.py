
"""Grounded AI response generation with relevance filtering."""

import logging

from app.core.config import GEMINI_API_KEY, GEMINI_MODEL

log = logging.getLogger(__name__)

# Minimum meaningful query coverage required.
MIN_CONFIDENCE = 0.25


def respond(question, history, passages):

    if not passages:
        return (
            "I couldn't find relevant information in Acme's support "
            "knowledge base for this question. I can connect you with "
            "our support team to help you further.",
            0.0,
            [],
            True
        )

    confidence = passages[0]["confidence"]

    if confidence < MIN_CONFIDENCE:
        return (
            "I couldn't find a reliable answer in Acme's support "
            "information. Would you like me to create a support ticket "
            "for our team?",
            confidence,
            [],
            True
        )

    sources = sorted({
        passage["source"] for passage in passages
    })

    # Use Gemini only when relevant reference passages exist.
    if GEMINI_API_KEY:

        context = "\n\n".join(
            f"Source: {p['source']}\n{p['text']}"
            for p in passages
        )

        previous = "\n".join(
            f"{m['role']}: {m['content']}"
            for m in history[-6:]
        )

        prompt = f"""
You are Acme's professional customer support assistant.

IMPORTANT RULES:
1. Answer only the latest customer question.
2. Use ONLY the reference passages provided.
3. Never invent policies, prices, dates or product information.
4. If the reference does not contain the requested information,
   clearly say that you cannot find it.
5. Do not answer unrelated general knowledge questions.
6. Do not repeat the entire reference document unnecessarily.
7. Give a concise, direct and helpful answer.
8. Include the relevant source filename in square brackets.
9. Never request passwords or complete payment card numbers.

Recent conversation:
{previous}

Relevant reference passages:
{context}

Latest customer question:
{question}

Write a concise answer:
"""

        try:
            from google import genai

            client = genai.Client(api_key=GEMINI_API_KEY)

            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt
            )

            answer = (response.text or "").strip()

            if answer:
                citation = "Sources: " + ", ".join(
                    f"[{source}]" for source in sources
                )

                if not all(
                    f"[{source}]" in answer
                    for source in sources
                ):
                    answer += "\n\n" + citation

                return answer, confidence, sources, False

        except Exception:
            log.exception("Gemini response generation failed")

    # Safe fallback: return only the most relevant retrieved chunk.
    best = passages[0]

    return (
        f"{best['text']}\n\nSource: [{best['source']}]",
        confidence,
        [best["source"]],
        False
    )
