from ai_chain_intel.scoring import score_company


def test_score_company_prefers_clear_product_and_customer_evidence() -> None:
    company = {
        "name": "VectorLake",
        "description": "企业 RAG 知识库平台，支持向量数据库和权限审计",
        "stage": "Series A",
        "founders": "搜索基础设施工程师、前数据平台产品负责人",
        "business_model": "SaaS 订阅和私有化部署",
        "tags": ["rag", "ai_infra", "enterprise_ai"],
        "source_url": "https://real.example.com",
    }
    events = [
        {
            "event_type": "product",
            "title": "上线 RAG 评测模块",
            "summary": "已有企业客户部署",
            "raw_text": "product customer deployment",
            "tags": ["rag", "enterprise_ai"],
        }
    ]

    score = score_company(company, events)

    assert score.total_score >= 70
    assert score.track_heat >= 80
    assert score.product_maturity >= 70

