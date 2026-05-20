"""
RAG Retriever Module
基于知识库检索结果辅助语义等价判断；与 rag_kb 联动
"""

from typing import List, Optional, Tuple

from pydantic import BaseModel, Field

try:
    from .rag_kb import RAGKnowledgeBase, RetrievalResult, get_preset_knowledge_base
    HAS_RAG_KB = True
except ImportError:
    HAS_RAG_KB = False


class EquivalenceHint(BaseModel):
    """语义等价提示"""
    similar_fields: List[str] = Field(default_factory=list, description="相似字段列表")
    similarity_score: float = Field(..., description="相似度分数 (0-1)")
    source_field: str = Field(..., description="源字段名")
    target_field: str = Field(..., description="目标字段名")
    hint_type: str = Field(..., description="提示类型: kb_match | rule_match | combined")
    explanation: str = Field(default="", description="解释说明")


class RAGRetriever:
    """RAG 检索增强器"""

    def __init__(self, kb: Optional[RAGKnowledgeBase] = None):
        self.kb = kb

    def retrieve_equivalence_hint(
        self,
        source_desc: str,
        target_desc: str,
        source_field_name: Optional[str] = None,
        target_field_name: Optional[str] = None,
        top_k: int = 5
    ) -> List[EquivalenceHint]:
        """
        基于知识库检索结果辅助语义等价判断

        Args:
            source_desc: 源字段描述
            target_desc: 目标字段描述
            source_field_name: 源字段名（可选，用于更精确匹配）
            target_field_name: 目标字段名（可选，用于更精确匹配）
            top_k: 检索返回数量

        Returns:
            等价提示列表
        """
        hints = []

        if self.kb is None:
            return hints

        # 组合查询文本
        source_query = f"{source_field_name or ''} {source_desc}".strip()
        target_query = f"{target_field_name or ''} {target_desc}".strip()

        # 双向检索：源字段描述 → KB 检索目标字段
        source_results = self.kb.retrieve_similar(source_query, top_k=top_k)
        target_results = self.kb.retrieve_similar(target_query, top_k=top_k)

        # 交叉匹配：找 source KB 结果中与 target 描述相近的
        for src_res in source_results:
            for tgt_res in target_results:
                # 检查是否在 equivalent_fields 中匹配
                if src_res.field_name in tgt_res.equivalent_fields or \
                   tgt_res.field_name in src_res.equivalent_fields:
                    hints.append(EquivalenceHint(
                        similar_fields=[src_res.field_name, tgt_res.field_name],
                        similarity_score=(src_res.similarity_score + tgt_res.similarity_score) / 2,
                        source_field=source_field_name or src_res.field_name,
                        target_field=target_field_name or tgt_res.field_name,
                        hint_type="kb_match",
                        explanation=f"知识库匹配: {src_res.field_name} ↔ {tgt_res.field_name}, "
                                   f"相似度 {min(src_res.similarity_score, tgt_res.similarity_score):.3f}"
                    ))

        # 直接匹配：source 和 target 查询都命中同一 KB 条目
        for src_res in source_results:
            for tgt_res in target_results:
                if src_res.field_name == tgt_res.field_name and src_res.similarity_score > 0.7:
                    hints.append(EquivalenceHint(
                        similar_fields=[src_res.field_name],
                        similarity_score=min(src_res.similarity_score, tgt_res.similarity_score),
                        source_field=source_field_name or src_res.field_name,
                        target_field=target_field_name or src_res.field_name,
                        hint_type="kb_match",
                        explanation=f"高置信度直接匹配: {src_res.field_name} (score={src_res.similarity_score:.3f})"
                    ))

        # 如果没有找到提示，尝试语义相似度匹配
        if not hints:
            # 对两个查询的结果取最高相似度的交集
            best_src = max(source_results, key=lambda x: x.similarity_score) if source_results else None
            best_tgt = max(target_results, key=lambda x: x.similarity_score) if target_results else None

            if best_src and best_tgt:
                combined_score = (best_src.similarity_score + best_tgt.similarity_score) / 2
                if combined_score > 0.5:
                    hints.append(EquivalenceHint(
                        similar_fields=[best_src.field_name],
                        similarity_score=combined_score,
                        source_field=source_field_name or "unknown",
                        target_field=target_field_name or "unknown",
                        hint_type="kb_match",
                        explanation=f"语义相似: 源匹配 {best_src.field_name}({best_src.similarity_score:.3f}), "
                                    f"目标匹配 {best_tgt.field_name}({best_tgt.similarity_score:.3f})"
                    ))

        return hints

    def retrieve_by_field_pair(
        self,
        field_name1: str,
        field_name2: str,
        desc1: str,
        desc2: str
    ) -> List[EquivalenceHint]:
        """便捷方法：直接用字段名对检索等价提示"""
        return self.retrieve_equivalence_hint(desc1, desc2, field_name1, field_name2)


def create_retriever_with_default_kb() -> RAGRetriever:
    """
    创建带默认知识库的检索器

    Returns:
        RAGRetriever 实例（已加载预置知识库）
    """
    if not HAS_RAG_KB:
        raise ImportError("rag_kb 模块不可用")

    kb = RAGKnowledgeBase()
    preset_data = get_preset_knowledge_base()
    kb.build_kb(preset_data)
    return RAGRetriever(kb=kb)


# CLI 测试入口
if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "test":
        print("测试 RAG Retriever...")
        retriever = create_retriever_with_default_kb()

        # 测试用例
        test_cases = [
            ("过敏史记录", "药物过敏信息", "allergy_history", "adverse_reaction"),
            ("患者唯一标识", "患者编号", "patient_id", "patient_no"),
            ("诊断编码", "ICD编码", "diagnose_code", "icd_code"),
        ]

        for src_desc, tgt_desc, src_name, tgt_name in test_cases:
            hints = retriever.retrieve_equivalence_hint(
                src_desc, tgt_desc, src_name, tgt_name
            )
            print(f"\n{src_name} ↔ {tgt_name}:")
            if hints:
                for h in hints:
                    print(f"  - score={h.similarity_score:.3f}, type={h.hint_type}: {h.explanation}")
            else:
                print("  - 无匹配提示")
    else:
        print("用法: python -m src.engine.rag_retriever test")