"""
Semantic Equivalence Scorer Module
规则+RAG 双轨评分；核心非平凡模块；输出 0-1 语义等价分数
"""

from typing import List, Optional, Tuple

from pydantic import BaseModel, Field

from ..data.parser import FieldDefinition
from .rule_dsl import RuleDefinition, RuleDSLEngine, RuleMatchResult
from .rag_retriever import EquivalenceHint, RAGRetriever


class ConflictType(str):
    """冲突类型枚举（字符串方便 JSON 序列化）"""
    SEMANTIC_CONFLICT = "semantic_conflict"  # 语义冲突
    MISSING_MAPPING = "missing_mapping"      # 缺失映射
    AMBIGUOUS = "ambiguous"                   # 模糊不清
    NONE = "none"                             # 无冲突


class EquivalenceResult(BaseModel):
    """语义等价评分结果"""
    source_field: str = Field(..., description="源字段名")
    target_field: str = Field(..., description="目标字段名")
    score: float = Field(..., ge=0.0, le=1.0, description="语义等价分数 0-1")
    conflict_type: str = Field(default=ConflictType.NONE, description="冲突类型")
    advice: str = Field(default="", description="迁移建议")
    rule_confidence: float = Field(default=0.0, description="规则置信度")
    rag_score: float = Field(default=0.0, description="RAG 相似度分数")
    matched_rule_type: Optional[str] = Field(default=None, description="匹配的规则类型")
    explanation: str = Field(default="", description="评分解释")


class EquivalenceScorer:
    """
    语义等价评分器

    评分公式：score = w1 * rule_score + w2 * rag_score（w1=0.6, w2=0.4）
    冲突判定：若 score < 0.5，标记为 conflict
    """

    def __init__(self, w1: float = 0.6, w2: float = 0.4):
        """
        初始化评分器

        Args:
            w1: 规则权重（默认 0.6）
            w2: RAG 权重（默认 0.4）
        """
        self.w1 = w1
        self.w2 = w2
        self.rule_engine = RuleDSLEngine()
        self.rag_retriever: Optional[RAGRetriever] = None

    def set_rag_retriever(self, retriever: RAGRetriever):
        """设置 RAG 检索器"""
        self.rag_retriever = retriever

    def set_rules(self, rules: List[RuleDefinition]):
        """设置规则列表"""
        self.rule_engine.load_rules(rules)

    def score_equivalence(
        self,
        source_field: FieldDefinition,
        target_field: FieldDefinition,
        rules: Optional[List[RuleDefinition]] = None,
        rag_hints: Optional[List[EquivalenceHint]] = None
    ) -> EquivalenceResult:
        """
        计算两个字段的语义等价分数

        Args:
            source_field: 源字段定义
            target_field: 目标字段定义
            rules: 可选，规则列表（默认使用引擎中的规则）
            rag_hints: 可选，RAG 检索提示

        Returns:
            等价评分结果
        """
        # 1. 规则评分
        source_def = self._to_field_def(source_field)
        target_def = self._to_field_def(target_field)

        rule_result = self.rule_engine.evaluate_rule(source_def, target_def, rules)
        rule_score = rule_result.confidence if rule_result.matched else 0.0

        # 2. RAG 评分
        rag_score = 0.0
        if rag_hints:
            # 取最高相似度
            rag_score = max([h.similarity_score for h in rag_hints], default=0.0)
        elif self.rag_retriever:
            # 如果没有提供 hints，使用 retriever 检索
            hints = self.rag_retriever.retrieve_equivalence_hint(
                source_field.field_description or "",
                target_field.field_description or "",
                source_field.field_name,
                target_field.field_name
            )
            if hints:
                rag_score = max([h.similarity_score for h in hints])

        # 3. 加权融合
        final_score = self.w1 * rule_score + self.w2 * rag_score

        # 4. 冲突判定
        if final_score < 0.5:
            if rule_score < 0.3 and rag_score < 0.3:
                conflict_type = ConflictType.MISSING_MAPPING
            elif rule_score > 0.5 and rag_score < 0.3:
                conflict_type = ConflictType.SEMANTIC_CONFLICT
            else:
                conflict_type = ConflictType.AMBIGUOUS
        else:
            conflict_type = ConflictType.NONE

        # 5. 生成建议
        advice = self._generate_advice(final_score, conflict_type, source_field, target_field, rule_result)

        return EquivalenceResult(
            source_field=source_field.field_name,
            target_field=target_field.field_name,
            score=round(final_score, 3),
            conflict_type=str(conflict_type) if conflict_type else ConflictType.NONE,
            advice=advice,
            rule_confidence=round(rule_score, 3),
            rag_score=round(rag_score, 3),
            matched_rule_type=rule_result.match_type,
            explanation=rule_result.explanation
        )

    def _to_field_def(self, field: FieldDefinition):
        """将 FieldDefinition 转换为 rule_dsl.FieldDef"""
        from .rule_dsl import FieldDef
        return FieldDef(
            field_name=field.field_name,
            field_type=field.field_type,
            field_description=field.field_description,
            table_name=field.table_name,
            system_name=field.system_name
        )

    def _generate_advice(
        self,
        score: float,
        conflict_type: str,
        source_field: FieldDefinition,
        target_field: FieldDefinition,
        rule_result: RuleMatchResult
    ) -> str:
        """生成迁移建议"""
        if score >= 0.7:
            return f"字段 {source_field.field_name} → {target_field.field_name} 语义等价，建议直接迁移"
        elif score >= 0.5:
            return f"字段 {source_field.field_name} → {target_field.field_name} 部分语义等价，建议人工确认后迁移"
        elif conflict_type == ConflictType.MISSING_MAPPING:
            return f"字段 {source_field.field_name} 在目标系统无对应字段，建议：1) 创建新字段映射；2) 考虑字段拆分；3) 人工会签确认"
        elif conflict_type == ConflictType.SEMANTIC_CONFLICT:
            return f"字段 {source_field.field_name} 与 {target_field.field_name} 存在语义冲突，建议：1) 确认业务语义差异；2) 参考 {rule_result.explanation}；3) 咨询科室意见后迁移"
        else:
            return f"字段 {source_field.field_name} 与 {target_field.field_name} 语义模糊，建议人工会签确认迁移方案"

    def score_batch(
        self,
        source_fields: List[FieldDefinition],
        target_fields: List[FieldDefinition],
        rules: Optional[List[RuleDefinition]] = None
    ) -> List[EquivalenceResult]:
        """
        批量评分

        Args:
            source_fields: 源字段列表
            target_fields: 目标字段列表
            rules: 可选，规则列表

        Returns:
            等价评分结果列表
        """
        results = []

        # 获取 RAG hints（预加载以提高效率）
        rag_hints_map = {}
        if self.rag_retriever:
            for src in source_fields:
                for tgt in target_fields:
                    key = (src.field_name, tgt.field_name)
                    hints = self.rag_retriever.retrieve_equivalence_hint(
                        src.field_description or "",
                        tgt.field_description or "",
                        src.field_name,
                        tgt.field_name
                    )
                    rag_hints_map[key] = hints

        # 遍历所有字段对
        for src in source_fields:
            for tgt in target_fields:
                key = (src.field_name, tgt.field_name)
                hints = rag_hints_map.get(key, [])
                result = self.score_equivalence(src, tgt, rules, hints)
                results.append(result)

        return results


# CLI 入口
if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "test":
        print("测试语义等价评分器...")

        from .rule_dsl import RuleDefinition, RuleType, FieldDef
        from ..data.parser import FieldDefinition

        # 创建测试规则
        rules = [
            RuleDefinition(
                type=RuleType.EXACT_MATCH,
                confidence=1.0,
                patterns=["patient_id"],
                description="患者ID精确匹配"
            ),
            RuleDefinition(
                type=RuleType.SYNONYM,
                confidence=0.8,
                patterns=["allergy", "过敏"],
                description="过敏史同义词"
            ),
            RuleDefinition(
                type=RuleType.HIERARCHICAL,
                confidence=0.7,
                patterns=["patient"],
                description="患者层级"
            ),
        ]

        # 创建测试字段
        test_cases = [
            # 高等价分
            (
                FieldDefinition(field_name="patient_id", field_type="string",
                               field_description="患者唯一标识", system_name="source"),
                FieldDefinition(field_name="patient_id", field_type="string",
                               field_description="患者唯一标识", system_name="target"),
            ),
            # 低等价分 - 语义冲突
            (
                FieldDefinition(field_name="allergy_history", field_type="string",
                               field_description="过敏史记录", system_name="source"),
                FieldDefinition(field_name="adverse_reaction", field_type="string",
                               field_description="药物不良反应", system_name="target"),
            ),
            # 模糊
            (
                FieldDefinition(field_name="patient_name", field_type="string",
                               field_description="患者姓名", system_name="source"),
                FieldDefinition(field_name="patient_no", field_type="string",
                               field_description="患者编号", system_name="target"),
            ),
        ]

        scorer = EquivalenceScorer()
        scorer.set_rules(rules)

        # 测试 RAG（如果可用）
        try:
            from .rag_retriever import create_retriever_with_default_kb
            retriever = create_retriever_with_default_kb()
            scorer.set_rag_retriever(retriever)
            print("RAG 检索器已加载")
        except Exception as e:
            print(f"RAG 检索器不可用: {e}")

        print("\n测试结果:")
        for src, tgt in test_cases:
            result = scorer.score_equivalence(src, tgt)
            status = "✓" if result.conflict_type == "none" else "⚠"
            print(f"{status} {result.source_field} ↔ {result.target_field}: "
                  f"score={result.score:.3f}, conflict={result.conflict_type}")
            print(f"  advice: {result.advice}")
    else:
        print("用法: python -m src.engine.equivalence_scorer test")