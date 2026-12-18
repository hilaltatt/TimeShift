from core.retriever import Retriever, load_chunks


def test_unique_source_ids_and_all_events_covered():
    r = Retriever()
    assert len(r.by_id) == len(r.chunks)
    for e in r.events:
        assert r.event_chunks(e["id"]), e["id"]


def test_turkish_query_finds_english_source():
    r = Retriever()
    res = r.search("İstanbul'un fethi ve surlar", k=3)
    assert res and res[0].event_id == "fall_of_constantinople"
    assert all(0 <= x.score <= 1 for x in res)


def test_event_detection_short_keyword_not_substring():
    r = Retriever()
    # "ay" (Apollo) kısa kelime: "sanayi" içinde geçmesi Apollo'yu tetiklememeli
    assert r.detect_events("sanayi devrimi buhar")[0] == "industrial_revolution"


def test_metadata_filters():
    r = Retriever()
    res = r.search("rocket satellite", k=10, event_id="sputnik_launch", year_range=(1958, 1958))
    assert res and all(c.event_id == "sputnik_launch" and c.start_year <= 1958 <= c.end_year for c in res)


def test_empty_rag_result_no_fake_sources():
    r = Retriever()
    assert r.search("qwzx plmk vvv", k=5) == []
    assert r.search("telephone", event_id="no_such_event") == []
    assert not r.is_valid_source("kb:fake:99")


def test_seed_chunks_are_curated_not_synthetic():
    assert all(c.source_type == "curated_summary" and c.url.startswith("https://") for c in load_chunks())
