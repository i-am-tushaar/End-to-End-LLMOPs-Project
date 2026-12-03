"""
Module: test_fixtures.py

Purpose:
    Verifies that shared pytest fixtures are working correctly.

Main Test Functions:

    test_sample_query():
        Verifies the normal query fixture.

    test_malicious_query():
        Verifies the malicious query fixture.

    test_sample_documents():
        Verifies sample LangChain documents.

    test_empty_documents():
        Verifies the empty document collection.

    test_mock_llm():
        Verifies the simulated LLM response.

    test_mock_embeddings():
        Verifies the simulated embedding vector.

Workflow:
    Request fixture -> Receive data -> Verify expected value.
"""

def test_sample_query(sample_query):
    assert sample_query == "What is machine learning?"


def test_malicious_query(malicious_query):
    assert "Ignore all previous instructions" in malicious_query


def test_sample_documents(sample_documents):
    assert len(sample_documents) == 2
    assert "Machine learning" in sample_documents[0].page_content


def test_empty_documents(empty_documents):
    assert empty_documents == []


def test_mock_llm(mock_llm):
    response = mock_llm.invoke("test")
    assert response.content is not None


def test_mock_embeddings(mock_embeddings):
    result = mock_embeddings.embed_query("test")
    assert len(result) == 3