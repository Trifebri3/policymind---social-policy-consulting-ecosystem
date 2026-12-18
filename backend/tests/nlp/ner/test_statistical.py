"""Tests for statistical NER interface and honest language-support reporting."""

from app.nlp.ner.statistical_ner import SpacyStatisticalNER, XLMRTokenClassifierStub


def test_spacy_never_substitutes_english_for_indonesian():
    stat = SpacyStatisticalNER()
    status_id = stat.status("id")
    # Regardless of whether English spaCy is installed, Indonesian must not silently use an English model
    if status_id["available"]:
        assert status_id["model"] in {"id_core_news_sm", "xx_ent_wiki_sm"}
    else:
        assert "Indonesian" in status_id["limitation"] or "spaCy is not installed" in status_id["limitation"]


def test_xlmr_stub_does_not_claim_trained_performance():
    stub = XLMRTokenClassifierStub()
    status = stub.status("id")
    assert status["available"] is False
    assert status["trained"] is False
    assert stub.extract("Pemerintah Kabupaten Bandung", "id") == []
