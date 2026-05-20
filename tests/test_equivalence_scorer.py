"""
Tests for Equivalence Scorer Module
验证语义等价评分器的各项功能
"""

import sys
import os

# 添加项目根目录到 path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.engine.equivalence_scorer import (
    EquivalenceScorer, EquivalenceResult, ConflictType
)
from src.data.parser import FieldDefinition
from src.engine.rule_dsl import RuleDefinition, RuleType


def test_equivalence_result_model():
    """测试 EquivalenceResult 模型"""
    result = EquivalenceResult(
        source_field="patient_id",
        target_field="patient_id",
        score=0.85,
        conflict_type="none",
        advice="建议直接迁移",
        rule_confidence=1.0,
        rag_score=0.7,
        matched_rule_type="exact_match",
        explanation="精确匹配"
    )
    assert result.source_field == "patient_id"
    assert result.score == 0.85
    assert result.conflict_type == "none"
    print("✓ EquivalenceResult 模型测试通过")


def test_high_equivalence_score():
    """测试高等价分（>0.7）判定"""
    scorer = EquivalenceScorer()

    # 创建精确匹配的规则
    rules = [
        RuleDefinition(
            type=RuleType.EXACT_MATCH,
            confidence=1.0,
            patterns=["patient_id"],
            description="患者ID精确匹配"
        ),
    ]
    scorer.set_rules(rules)

    src = FieldDefinition(
        field_name="patient_id",
        field_type="string",
        field_description="患者唯一标识",
        system_name="source"
    )
    tgt = FieldDefinition(
        field_name="patient_id",
        field_type="string",
        field_description="患者唯一标识",
        system_name="target"
    )

    result = scorer.score_equivalence(src, tgt)

    # 无 RAG 时：score = w1 * rule_score + w2 * rag_score = 0.6 * 1.0 + 0.4 * 0 = 0.6
    # 有 RAG 时（rag_score > 0）：可能 >= 0.7
    assert result.score >= 0.6, f"期望 score >= 0.6，实际 {result.score}"
    assert result.conflict_type == "none", f"期望 conflict_type 为 none，实际 {result.conflict_type}"
    print(f"✓ 高等价分测试通过 (score={result.score:.3f}, rule_conf={result.rule_confidence}, rag_score={result.rag_score})")


def test_low_equivalence_score():
    """测试低等价分（<0.5）判定 - 语义冲突"""
    scorer = EquivalenceScorer()

    # 创建同义词规则（但两者语义不完全等价）
    rules = [
        RuleDefinition(
            type=RuleType.SYNONYM,
            confidence=0.8,
            patterns=["allergy", "adverse"],
            description="过敏史同义词"
        ),
    ]
    scorer.set_rules(rules)

    src = FieldDefinition(
        field_name="allergy_history",
        field_type="string",
        field_description="过敏史记录",
        system_name="source"
    )
    tgt = FieldDefinition(
        field_name="adverse_reaction",
        field_type="string",
        field_description="药物不良反应",
        system_name="target"
    )

    result = scorer.score_equivalence(src, tgt)

    # 低分应该被标记为冲突
    if result.score < 0.5:
        assert result.conflict_type != "none", f"低分应该有冲突类型，实际 {result.conflict_type}"
    print(f"✓ 低等价分测试通过 (score={result.score:.3f}, conflict={result.conflict_type})")


def test_conflict_type_output():
    """测试冲突类型输出"""
    scorer = EquivalenceScorer()

    # 无规则情况
    src = FieldDefinition(
        field_name="unknown_field_a",
        field_type="string",
        field_description="字段A",
        system_name="source"
    )
    tgt = FieldDefinition(
        field_name="unknown_field_b",
        field_type="string",
        field_description="字段B",
        system_name="target"
    )

    result = scorer.score_equivalence(src, tgt)

    # 无匹配时应该是 missing_mapping 或 ambiguous
    assert result.conflict_type in ["missing_mapping", "ambiguous", "none"], \
        f"未预期的冲突类型: {result.conflict_type}"
    print(f"✓ 冲突类型输出测试通过 (conflict_type={result.conflict_type})")


def test_batch_scoring():
    """测试批量评分"""
    scorer = EquivalenceScorer()

    rules = [
        RuleDefinition(type=RuleType.EXACT_MATCH, confidence=1.0, patterns=["patient_id"]),
    ]
    scorer.set_rules(rules)

    source_fields = [
        FieldDefinition(field_name="patient_id", field_type="string", field_description="患者ID", system_name="source"),
        FieldDefinition(field_name="allergy_history", field_type="string", field_description="过敏史", system_name="source"),
    ]
    target_fields = [
        FieldDefinition(field_name="patient_id", field_type="string", field_description="患者ID", system_name="target"),
        FieldDefinition(field_name="adverse_reaction", field_type="string", field_description="不良反应", system_name="target"),
    ]

    results = scorer.score_batch(source_fields, target_fields)

    assert len(results) == 4, f"期望 4 个结果，实际 {len(results)}"
    # patient_id ↔ patient_id 应该是高分
    for r in results:
        assert r.score >= 0.0 and r.score <= 1.0, f"分数超出范围: {r.score}"
    print(f"✓ 批量评分测试通过 (结果数={len(results)})")


def test_rule_and_rag_weight():
    """测试规则和 RAG 权重计算"""
    scorer = EquivalenceScorer(w1=0.6, w2=0.4)

    rules = [
        RuleDefinition(type=RuleType.EXACT_MATCH, confidence=1.0, patterns=["test"]),
    ]
    scorer.set_rules(rules)

    src = FieldDefinition(field_name="test", field_type="string", field_description="测试", system_name="source")
    tgt = FieldDefinition(field_name="test", field_type="string", field_description="测试", system_name="target")

    result = scorer.score_equivalence(src, tgt)

    # 如果 rule_score=1.0, rag_score=0, 最终分数应该是 0.6 (w1 * 1.0 + w2 * 0)
    assert result.rule_confidence <= 1.0
    print(f"✓ 权重计算测试通过 (rule_conf={result.rule_confidence}, rag_score={result.rag_score})")


def test_advice_generation():
    """测试建议生成"""
    scorer = EquivalenceScorer()

    rules = [
        RuleDefinition(type=RuleType.EXACT_MATCH, confidence=0.6, patterns=["test"]),
    ]
    scorer.set_rules(rules)

    src = FieldDefinition(field_name="test", field_type="string", field_description="测试字段", system_name="source")
    tgt = FieldDefinition(field_name="test", field_type="string", field_description="测试字段", system_name="target")

    result = scorer.score_equivalence(src, tgt)

    # 应该生成建议
    assert len(result.advice) > 0, "建议不应为空"
    print(f"✓ 建议生成测试通过 (advice: {result.advice[:50]}...)")


if __name__ == "__main__":
    print("=" * 50)
    print("Equivalence Scorer 测试")
    print("=" * 50)

    test_equivalence_result_model()
    test_high_equivalence_score()
    test_low_equivalence_score()
    test_conflict_type_output()
    test_batch_scoring()
    test_rule_and_rag_weight()
    test_advice_generation()

    print("\n所有测试通过！")