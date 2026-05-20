"""
Tests for RAG Retriever Module
"""

import sys
import os

# 添加项目根目录到 path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.engine.rag_retriever import RAGRetriever, EquivalenceHint


def test_retriever_init():
    """测试检索器初始化"""
    retriever = RAGRetriever()
    assert retriever is not None
    assert retriever.kb is None
    print("✓ retriever 初始化成功")


def test_retriever_with_kb():
    """测试带知识库的检索器"""
    try:
        from src.engine.rag_kb import RAGKnowledgeBase, get_preset_knowledge_base

        kb = RAGKnowledgeBase()
        preset_data = get_preset_knowledge_base()
        kb.build_kb(preset_data)

        retriever = RAGRetriever(kb=kb)
        assert retriever.kb is not None
        print("✓ 带 KB 的检索器初始化成功")
    except ImportError as e:
        print(f"⚠ 跳过 KB 测试（依赖未安装）: {e}")


def test_retrieve_equivalence_hint_no_kb():
    """测试无知识库时返回空"""
    retriever = RAGRetriever()
    hints = retriever.retrieve_equivalence_hint("过敏史", "不良反应")
    assert isinstance(hints, list)
    assert len(hints) == 0
    print("✓ 无 KB 时返回空列表")


def test_retrieve_equivalence_hint_with_kb():
    """测试有知识库时的检索"""
    try:
        from src.engine.rag_kb import RAGKnowledgeBase, get_preset_knowledge_base

        kb = RAGKnowledgeBase()
        preset_data = get_preset_knowledge_base()
        kb.build_kb(preset_data)

        retriever = RAGRetriever(kb=kb)

        # 测试用例
        hints = retriever.retrieve_equivalence_hint(
            source_desc="过敏史记录",
            target_desc="药物过敏信息",
            source_field_name="allergy_history",
            target_field_name="adverse_reaction"
        )

        assert isinstance(hints, list)
        # 可能找到提示，也可能没找到（取决于 KB 内容）
        print(f"✓ 检索返回 {len(hints)} 条提示")

        # 检查 EquivalenceHint 结构
        for h in hints:
            assert hasattr(h, "similarity_score")
            assert hasattr(h, "source_field")
            assert hasattr(h, "target_field")
            assert 0 <= h.similarity_score <= 1
        print("✓ EquivalenceHint 结构正确")

    except ImportError as e:
        print(f"⚠ 跳过 KB 测试（依赖未安装）: {e}")


def test_retrieve_by_field_pair():
    """测试便捷方法"""
    try:
        from src.engine.rag_kb import RAGKnowledgeBase, get_preset_knowledge_base

        kb = RAGKnowledgeBase()
        preset_data = get_preset_knowledge_base()
        kb.build_kb(preset_data)

        retriever = RAGRetriever(kb=kb)
        hints = retriever.retrieve_by_field_pair(
            "allergy_history",
            "adverse_reaction",
            "过敏史记录",
            "药物不良反应"
        )

        assert isinstance(hints, list)
        print(f"✓ retrieve_by_field_pair 返回 {len(hints)} 条提示")

    except ImportError as e:
        print(f"⚠ 跳过 KB 测试（依赖未安装）: {e}")


def test_hint_structure():
    """测试 EquivalenceHint 数据结构"""
    hint = EquivalenceHint(
        similar_fields=["field1", "field2"],
        similarity_score=0.85,
        source_field="src_field",
        target_field="tgt_field",
        hint_type="kb_match",
        explanation="测试解释"
    )

    assert len(hint.similar_fields) == 2
    assert hint.similarity_score == 0.85
    assert hint.hint_type == "kb_match"
    print("✓ EquivalenceHint 数据结构正确")


if __name__ == "__main__":
    print("=" * 50)
    print("RAG Retriever 测试")
    print("=" * 50)

    test_retriever_init()
    test_retriever_with_kb()
    test_retrieve_equivalence_hint_no_kb()
    test_retrieve_equivalence_hint_with_kb()
    test_retrieve_by_field_pair()
    test_hint_structure()

    print("\n所有测试通过！")