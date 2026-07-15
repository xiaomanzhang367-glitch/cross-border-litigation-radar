from app.enrich.uscc_lookup import batch_lookup, lookup_china_entity


def test_seed_dict_hit_huawei():
    r = lookup_china_entity("Huawei Technologies Co., Ltd.")
    assert r.matched is True
    assert r.provider == "seed"
    assert r.uscc == "91440300279729471B"
    assert "华为" in (r.name_cn or "")
    assert r.province == "广东"
    assert r.confidence >= 0.7
    assert r.evidence


def test_seed_dict_hit_case_insensitive():
    r1 = lookup_china_entity("ByteDance Ltd.")
    r2 = lookup_china_entity("BYTEDANCE LTD.")
    assert r1.uscc == r2.uscc


def test_seed_miss_returns_manual_url():
    r = lookup_china_entity("Some Random Ltd 12345")
    assert r.matched is False
    assert r.provider == "none"
    assert r.manual_verify_url and "gsxt.gov.cn" in r.manual_verify_url
    assert "TIANYANCHA_TOKEN" in " ".join(r.evidence)


def test_batch_lookup():
    results = batch_lookup(["Huawei Technologies Co., Ltd.", "Wuxi BioTech USA Inc.", "Unknown Foo"])
    assert len(results) == 3
    assert results[0].matched and results[1].matched
    assert not results[2].matched


def test_to_dict_shape():
    r = lookup_china_entity("Tencent Holdings Limited")
    d = r.to_dict()
    for key in ["query_name", "matched", "provider", "uscc", "name_cn", "confidence", "evidence"]:
        assert key in d


def test_enrich_pipeline_populates_uscc(db_session):
    """从 ingest → enrich(带 uscc) → 验证 UsccRecord 表被写入"""
    from app.enrich.run_enrich import enrich_all
    from app.ingest.courtlistener import ingest_samples
    from app.models import UsccRecord

    ingest_samples(session=db_session)
    counts = enrich_all(session=db_session, do_uscc=True)
    assert counts["china_hits"] >= 3

    # sample data 里的被告名与 seed 字典不完全重合，
    # 所以 uscc_hits 可能为 0 也可能有几条；关键是有 record 落库
    records = db_session.query(UsccRecord).all()
    assert len(records) >= 3  # 每个被识别为 CN 的 defendant 都会有一条 (matched 或 unmatched)
    # 至少有一条带 manual_verify_url
    assert any(r.manual_verify_url for r in records)
