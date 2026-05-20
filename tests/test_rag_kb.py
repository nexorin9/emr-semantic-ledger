"""
RAG Knowledge Base Tests
"""

import os
import sys

# 添加项目根目录到 path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.engine.rag_kb import (
    KBEntry,
    RAGKnowledgeBase,
    get_preset_knowledge_base,
)


class TestKBEntry:
    """测试 KBEntry 模型"""

    def test_kb_entry_creation(self):
        entry = KBEntry(
            field_name="patient_id",
            description="患者唯一标识符",
            semantic_category="patient_identifier"
        )
        assert entry.field_name == "patient_id"
        assert entry.description == "患者唯一标识符"
        assert entry.semantic_category == "patient_identifier"

    def test_kb_entry_with_equivalents(self):
        entry = KBEntry(
            field_name="allergy_history",
            description="过敏史记录",
            semantic_category="allergy",
            equivalent_fields=["allergy", "gmhistory"]
        )
        assert len(entry.equivalent_fields) == 2
        assert "gmhistory" in entry.equivalent_fields


class TestPresetKB:
    """测试预置知识库"""

    def test_preset_kb_has_entries(self):
        entries = get_preset_knowledge_base()
        assert len(entries) >= 20  # 至少 20 条预置数据

    def test_preset_kb_has_allergy_category(self):
        entries = get_preset_knowledge_base()
        allergy_entries = [e for e in entries if e.semantic_category == "allergy"]
        assert len(allergy_entries) >= 2  # 至少包含 allergy_history 和 adverse_reaction

    def test_preset_kb_has_patient_categories(self):
        entries = get_preset_knowledge_base()
        categories = set(e.semantic_category for e in entries)
        assert "patient_identifier" in categories
        assert "diagnosis" in categories
        assert "encounter" in categories


class TestRAGKnowledgeBase:
    """测试 RAG 知识库"""

    def test_kb_init(self):
        kb = RAGKnowledgeBase()
        assert kb.model is None
        assert kb.index is None
        assert len(kb.entries) == 0

    def test_preset_data_structure(self):
        """测试预置数据可正常构建"""
        entries = get_preset_knowledge_base()
        # 验证每条数据都有必要字段
        for entry in entries:
            assert entry.field_name
            assert entry.description
            assert entry.semantic_category

    def test_kb_build_requires_data(self):
        """测试空数据不能构建知识库"""
        kb = RAGKnowledgeBase()
        result = kb.build_kb([])
        assert result is False

    def test_kb_build_with_valid_data(self):
        """测试有效数据可构建知识库（mock 测试，不依赖真实模型）"""
        entries = [
            KBEntry(
                field_name="test_field",
                description="测试字段描述",
                semantic_category="test"
            )
        ]

        kb = RAGKnowledgeBase()

        # 检查依赖是否可用
        try:
            from sentence_transformers import SentenceTransformer
            import faiss
            has_deps = True
        except ImportError:
            has_deps = False

        if has_deps:
            # 真实构建（需要下载模型）
            result = kb.build_kb(entries)
            assert result is True
            assert len(kb.entries) == 1
            assert kb.index is not None
        else:
            # 无依赖时跳过实际构建测试
            print("跳过实际构建测试（缺少 sentence-transformers 或 faiss）")


class TestRAGKBIntegration:
    """集成测试（需要真实依赖）"""

    def test_kb_build_and_retrieve(self):
        """测试知识库构建与检索"""
        try:
            from sentence_transformers import SentenceTransformer
            import faiss
        except ImportError:
            # 跳过集成测试
            return

        entries = get_preset_knowledge_base()
        kb = RAGKnowledgeBase()
        kb.build_kb(entries[:5])  # 只用前 5 条测试

        results = kb.retrieve_similar("患者标识", top_k=3)
        assert len(results) <= 3
        # 验证返回格式
        for r in results:
            assert hasattr(r, "field_name")
            assert hasattr(r, "similarity_score")
            assert 0 <= r.similarity_score <= 1


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])