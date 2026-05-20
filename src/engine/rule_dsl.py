"""
Rule DSL Engine Module
定义语义等价规则 DSL；支持精确匹配、同义词、层级、包含四种规则类型
"""

import json
import re
from typing import List, Optional, Tuple, Union
from enum import Enum

from pydantic import BaseModel, Field


class RuleType(str, Enum):
    """规则类型枚举"""
    EXACT_MATCH = "exact_match"      # 精确匹配
    SYNONYM = "synonym"             # 同义词
    HIERARCHICAL = "hierarchical"    # 层级
    CONTAINMENT = "containment"      # 包含


class RuleDefinition(BaseModel):
    """规则定义"""
    type: RuleType = Field(..., description="规则类型")
    confidence: float = Field(..., ge=0.0, le=1.0, description="置信度 0-1")
    patterns: List[str] = Field(default_factory=list, description="匹配模式")
    source_fields: Optional[List[str]] = Field(default_factory=list, description="源字段名列表")
    target_fields: Optional[List[str]] = Field(default_factory=list, description="目标字段名列表")
    description: Optional[str] = Field(default="", description="规则描述")
    metadata: Optional[dict] = Field(default_factory=dict, description="附加元数据")


class FieldDef(BaseModel):
    """字段定义（简化版，用于规则求值）"""
    field_name: str
    field_type: Optional[str] = None
    field_description: Optional[str] = None
    table_name: Optional[str] = None
    system_name: Optional[str] = None


class RuleMatchResult(BaseModel):
    """规则匹配结果"""
    matched_rule: Optional[RuleDefinition] = None
    confidence: float = Field(default=0.0, description="匹配置信度")
    explanation: str = Field(default="", description="匹配解释")
    matched: bool = Field(default=False, description="是否匹配")
    match_type: Optional[str] = Field(default=None, description="匹配类型")


class RuleDSLEngine:
    """规则 DSL 引擎"""

    def __init__(self):
        self.rules: List[RuleDefinition] = []

    def load_rules(self, rules: List[RuleDefinition]):
        """加载规则列表"""
        self.rules = rules

    def load_rules_from_dict(self, rules_data: List[dict]) -> bool:
        """
        从字典列表加载规则

        Args:
            rules_data: 规则字典列表

        Returns:
            是否成功
        """
        try:
            self.rules = [RuleDefinition(**r) for r in rules_data]
            return True
        except Exception as e:
            print(f"加载规则失败: {e}")
            return False

    def load_rules_from_json(self, json_path: str) -> bool:
        """
        从 JSON 文件加载规则

        Args:
            json_path: JSON 文件路径

        Returns:
            是否成功
        """
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                # 支持多种格式
                if isinstance(data, dict) and "rules" in data:
                    rules_data = data["rules"]
                elif isinstance(data, list):
                    rules_data = data
                else:
                    return False
            return self.load_rules_from_dict(rules_data)
        except Exception as e:
            print(f"加载规则文件失败: {e}")
            return False

    def _match_exact(self, source: FieldDef, target: FieldDef, rule: RuleDefinition) -> bool:
        """精确匹配"""
        # 检查字段名是否完全一致
        if source.field_name == target.field_name:
            return True
        # 检查模式匹配
        for pattern in rule.patterns:
            if source.field_name.lower() == pattern.lower():
                return True
            if target.field_name.lower() == pattern.lower():
                return True
        return False

    def _match_synonym(self, source: FieldDef, target: FieldDef, rule: RuleDefinition) -> bool:
        """同义词匹配"""
        # 同义词匹配：检查 equivalent_fields 或 patterns 中是否有交集
        source_name_lower = source.field_name.lower()
        target_name_lower = target.field_name.lower()

        # 检查 patterns 是否存在同义词关系
        for pattern in rule.patterns:
            pattern_lower = pattern.lower()
            # 检查 source.field_name 是否与 pattern 相关
            if pattern_lower in source_name_lower or source_name_lower in pattern_lower:
                if pattern_lower in target_name_lower or target_name_lower in pattern_lower:
                    return True

        # 检查 description 中的同义词
        if source.field_description and target.field_description:
            # 简单的词重叠检查
            src_words = set(source.field_description.lower().split())
            tgt_words = set(target.field_description.lower().split())
            overlap = src_words & tgt_words
            if len(overlap) >= 2:  # 至少2个相同词
                return True

        return False

    def _match_hierarchical(self, source: FieldDef, target: FieldDef, rule: RuleDefinition) -> bool:
        """层级匹配"""
        # 层级匹配：检查字段名是否有包含关系（如 patient.id ↔ patient_no）
        source_lower = source.field_name.lower().replace("_", "").replace("-", "")
        target_lower = target.field_name.lower().replace("_", "").replace("-", "")

        # 检查是否有共同的词根
        source_parts = re.split(r'[._\-]', source.field_name.lower())
        target_parts = re.split(r'[._\-]', target.field_name.lower())

        # 找到共同的前缀
        common = []
        for i, (sp, tp) in enumerate(zip(source_parts, target_parts)):
            if sp == tp:
                common.append(sp)
            else:
                break

        if len(common) >= 1:  # 至少有一个共同部分
            return True

        # 检查是否是包含关系
        if source_lower in target_lower or target_lower in source_lower:
            return True

        return False

    def _match_containment(self, source: FieldDef, target: FieldDef, rule: RuleDefinition) -> bool:
        """包含匹配"""
        # 包含匹配：一个字段名是否包含另一个字段名
        source_lower = source.field_name.lower()
        target_lower = target.field_name.lower()

        for pattern in rule.patterns:
            pattern_lower = pattern.lower()
            # source 包含 pattern 或 target 包含 pattern
            if pattern_lower in source_lower or pattern_lower in target_lower:
                return True

        # 描述包含
        if source.field_description and target.field_description:
            if source.field_description in target.field_description:
                return True
            if target.field_description in source.field_description:
                return True

        return False

    def evaluate_rule(
        self,
        source: FieldDef,
        target: FieldDef,
        rules: Optional[List[RuleDefinition]] = None
    ) -> RuleMatchResult:
        """
        对字段对求值规则

        Args:
            source: 源字段
            target: 目标字段
            rules: 可选，指定规则列表（默认使用引擎中的规则）

        Returns:
            规则匹配结果
        """
        target_rules = rules if rules is not None else self.rules

        # 遍历所有规则
        best_result = RuleMatchResult()

        for rule in target_rules:
            matched = False
            result = RuleMatchResult(matched_rule=rule, confidence=0.0, matched=False)

            if rule.type == RuleType.EXACT_MATCH:
                matched = self._match_exact(source, target, rule)
                if matched:
                    result.explanation = f"精确匹配: {source.field_name} == {target.field_name}"
            elif rule.type == RuleType.SYNONYM:
                matched = self._match_synonym(source, target, rule)
                if matched:
                    result.explanation = f"同义词匹配: {source.field_name} ≈ {target.field_name}"
            elif rule.type == RuleType.HIERARCHICAL:
                matched = self._match_hierarchical(source, target, rule)
                if matched:
                    result.explanation = f"层级匹配: {source.field_name} ↔ {target.field_name}"
            elif rule.type == RuleType.CONTAINMENT:
                matched = self._match_containment(source, target, rule)
                if matched:
                    result.explanation = f"包含匹配: {source.field_name} ⊆ {target.field_name} 或反向"

            if matched:
                result.matched = True
                result.confidence = rule.confidence
                result.match_type = rule.type.value

                # 如果找到更好的匹配（更高置信度），更新
                if result.confidence > best_result.confidence:
                    best_result = result

        if not best_result.matched:
            best_result.explanation = f"无匹配规则: {source.field_name} ↔ {target.field_name}"

        return best_result

    def evaluate_batch(
        self,
        field_pairs: List[Tuple[FieldDef, FieldDef]],
        rules: Optional[List[RuleDefinition]] = None
    ) -> List[RuleMatchResult]:
        """
        批量求值

        Args:
            field_pairs: 字段对列表
            rules: 可选，指定规则列表

        Returns:
            匹配结果列表
        """
        return [self.evaluate_rule(src, tgt, rules) for src, tgt in field_pairs]


def parse_rules(rule_json: Union[str, dict, List[dict]]) -> List[RuleDefinition]:
    """
    解析规则 JSON

    Args:
        rule_json: 规则 JSON（文件路径、JSON 字符串或字典列表）

    Returns:
        规则定义列表
    """
    if isinstance(rule_json, str):
        # 文件路径或 JSON 字符串
        if rule_json.endswith(".json") and os.path.exists(rule_json):
            engine = RuleDSLEngine()
            engine.load_rules_from_json(rule_json)
            return engine.rules
        else:
            # JSON 字符串
            data = json.loads(rule_json)
    elif isinstance(rule_json, dict):
        data = rule_json
    else:
        data = rule_json

    if isinstance(data, dict) and "rules" in data:
        data = data["rules"]

    rules = []
    for item in data:
        if "type" in item:
            item["type"] = RuleType(item["type"])
        rules.append(RuleDefinition(**item))

    return rules


import os  # for parse_rules file path check


# CLI 入口
if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "test":
        print("测试规则 DSL 引擎...")

        # 创建测试规则
        rules = [
            RuleDefinition(
                type=RuleType.EXACT_MATCH,
                confidence=1.0,
                patterns=["patient_id", "patientid"],
                description="患者ID精确匹配"
            ),
            RuleDefinition(
                type=RuleType.SYNONYM,
                confidence=0.8,
                patterns=["allergy", "过敏"],
                source_fields=["allergy_history"],
                target_fields=["adverse_reaction"],
                description="过敏史同义词"
            ),
            RuleDefinition(
                type=RuleType.HIERARCHICAL,
                confidence=0.7,
                patterns=["patient", "patient_no"],
                description="患者层级匹配"
            ),
            RuleDefinition(
                type=RuleType.CONTAINMENT,
                confidence=0.6,
                patterns=["diagnosis", "diagnose"],
                description="诊断包含匹配"
            ),
        ]

        engine = RuleDSLEngine()
        engine.load_rules(rules)

        # 测试用例
        test_pairs = [
            (FieldDef(field_name="patient_id"), FieldDef(field_name="patient_id")),
            (FieldDef(field_name="allergy_history", field_description="过敏史记录"), FieldDef(field_name="adverse_reaction", field_description="药物不良反应")),
            (FieldDef(field_name="patient_name"), FieldDef(field_name="patient_no")),
            (FieldDef(field_name="diagnose_code", field_description="诊断编码"), FieldDef(field_name="diagnosis_code", field_description="诊断代码")),
        ]

        for src, tgt in test_pairs:
            result = engine.evaluate_rule(src, tgt)
            status = "✓" if result.matched else "✗"
            print(f"{status} {src.field_name} ↔ {tgt.field_name}: {result.explanation} (conf={result.confidence:.2f})")

    elif len(sys.argv) > 2 and sys.argv[1] == "load":
        # 加载规则文件
        json_path = sys.argv[2]
        engine = RuleDSLEngine()
        if engine.load_rules_from_json(json_path):
            print(f"成功加载 {len(engine.rules)} 条规则")
            for r in engine.rules:
                print(f"  - {r.type.value}: conf={r.confidence}, patterns={r.patterns}")
        else:
            print("加载规则失败")
    else:
        print("用法:")
        print("  python -m src.engine.rule_dsl test    测试引擎")
        print("  python -m src.engine.rule_dsl load <file.json>  加载规则文件")