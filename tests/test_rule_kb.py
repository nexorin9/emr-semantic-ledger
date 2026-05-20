"""
Tests for Rule Knowledge Base Module
"""

import sys
import os

# 添加项目根目录到 path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.engine.rule_kb import (
    RuleKnowledgeBase, get_preset_rules, create_rule_kb_with_preset
)
from src.engine.rule_dsl import RuleDefinition, RuleType


def test_kb_init():
    """测试知识库初始化"""
    kb = RuleKnowledgeBase()
    assert kb is not None
    assert len(kb.rules) == 0
    print("✓ 知识库初始化成功")


def test_preset_rules():
    """测试预置规则"""
    rules = get_preset_rules()
    assert len(rules) >= 10  # 至少10条
    print(f"✓ 预置规则共 {len(rules)} 条")


def test_create_rule_kb_with_preset():
    """测试创建带预置规则的知识库"""
    kb = create_rule_kb_with_preset()
    assert len(kb.rules) >= 10
    assert len(kb.builtin_rules) >= 10
    print(f"✓ 带预置规则的知识库创建成功 ({len(kb.rules)} 条)")


def test_add_rule():
    """测试添加规则"""
    kb = create_rule_kb_with_preset()
    initial_count = len(kb.rules)

    new_rule = RuleDefinition(
        type=RuleType.EXACT_MATCH,
        confidence=1.0,
        patterns=["test_field"]
    )
    kb.add_rule(new_rule)

    assert len(kb.rules) == initial_count + 1
    print("✓ 添加规则成功")


def test_remove_rule():
    """测试移除规则"""
    kb = create_rule_kb_with_preset()
    initial_count = len(kb.rules)

    rule = kb.rules[0]
    kb.remove_rule(rule)

    assert len(kb.rules) == initial_count - 1
    print("✓ 移除规则成功")


def test_query_rules():
    """测试规则查询"""
    kb = create_rule_kb_with_preset()

    # 查询过敏史相关规则
    matched = kb.query_rules("allergy_history", "adverse_reaction")
    assert isinstance(matched, list)
    print(f"✓ 规则查询成功 (找到 {len(matched)} 条匹配规则)")


def test_get_rules_by_type():
    """测试按类型获取规则"""
    kb = create_rule_kb_with_preset()

    exact_rules = kb.get_rules_by_type(RuleType.EXACT_MATCH)
    synonym_rules = kb.get_rules_by_type(RuleType.SYNONYM)
    hierarchical_rules = kb.get_rules_by_type(RuleType.HIERARCHICAL)
    containment_rules = kb.get_rules_by_type(RuleType.CONTAINMENT)

    assert len(exact_rules) > 0
    assert len(synonym_rules) > 0
    print(f"✓ 按类型获取规则: EXACT={len(exact_rules)}, SYNONYM={len(synonym_rules)}, "
          f"HIER={len(hierarchical_rules)}, CONT={len(containment_rules)}")


def test_load_rules_from_file():
    """测试从文件加载规则"""
    kb = RuleKnowledgeBase()

    # 测试不存在的文件
    success = kb.load_rules_from_file("data/nonexistent.json")
    assert success == False
    print("✓ 不存在的文件加载返回 False")


def test_get_all_rules():
    """测试获取所有规则"""
    kb = create_rule_kb_with_preset()
    all_rules = kb.get_all_rules()

    assert len(all_rules) == len(kb.rules)
    print(f"✓ 获取所有规则成功 ({len(all_rules)} 条)")


if __name__ == "__main__":
    print("=" * 50)
    print("Rule KB 测试")
    print("=" * 50)

    test_kb_init()
    test_preset_rules()
    test_create_rule_kb_with_preset()
    test_add_rule()
    test_remove_rule()
    test_query_rules()
    test_get_rules_by_type()
    test_load_rules_from_file()
    test_get_all_rules()

    print("\n所有测试通过！")