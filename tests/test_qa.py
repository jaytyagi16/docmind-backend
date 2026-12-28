"""These tests use a fake Claude, so they are free and work offline."""
import pytest
from langchain_core.documents import Document
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from app.qa import AnswerError, NoDocumentsError, answer, answer_from_chunks, to_search_result

CHUNKS = [
    Document(
        id=f"chunk-{page}",
        page_content=f"Text of page {page}",
        metadata={"document_id": "doc", "source": "a.pdf", "page": page, "type": "text"},
    )
    for page in (2, 5)
]


def fake_claude(content, stop_reason="end_turn"):
    message = AIMessage(content=content, response_metadata={"stop_reason": stop_reason})
    return GenericFakeChatModel(messages=iter([message]))


def piece(text, *sources):
    return {"type": "text", "text": text, "citations": [{"source": s} for s in sources]}


def test_citations_get_their_page_from_our_chunks():
    claude = fake_claude([piece("You get 24 days", "chunk-5"), {"type": "text", "text": "."}])
    result = answer_from_chunks("question", CHUNKS, claude)
    assert result.text == "You get 24 days."
    assert [(c.filename, c.page, c.excerpt) for c in result.citations] == [
        ("a.pdf", 5, "Text of page 5")
    ]


def test_a_chunk_cited_twice_is_listed_once():
    claude = fake_claude([piece("One. ", "chunk-5"), piece("Two.", "chunk-2", "chunk-5")])
    result = answer_from_chunks("question", CHUNKS, claude)
    assert [c.page for c in result.citations] == [5, 2]


def test_answer_without_a_source_has_no_citations():
    result = answer_from_chunks("question", CHUNKS, fake_claude("The documents do not say."))
    assert result.citations == []


@pytest.mark.parametrize("stop_reason", ["max_tokens", "refusal"])
def test_unfinished_answers_are_errors(stop_reason):
    with pytest.raises(AnswerError, match=stop_reason):
        answer_from_chunks("question", CHUNKS, fake_claude("Half an ans", stop_reason))


def test_chunks_are_sent_with_citations_turned_on():
    block = to_search_result(CHUNKS[0])
    assert block["source"] == "chunk-2"
    assert block["title"] == "a.pdf, page 2"
    assert block["citations"] == {"enabled": True}


def test_no_documents_is_an_error_and_claude_is_not_called(database, fake_embeddings):
    claude = GenericFakeChatModel(messages=iter([]))
    with pytest.raises(NoDocumentsError):
        answer("question", fake_embeddings, claude)
