from ai_chain_intel.extractor import infer_stage, infer_tags


def test_infer_tags_for_rag_and_enterprise_ai() -> None:
    text = "企业知识库 RAG 检索平台，支持 vector database 和权限审计"
    assert {"rag", "enterprise_ai", "ai_infra"}.issubset(set(infer_tags(text)))


def test_infer_stage_series_a() -> None:
    assert infer_stage("Company closes Series A financing") == "Series A"

