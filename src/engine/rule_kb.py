"""
Rule Knowledge Base Module
管理规则知识库（预置规则 + 自定义规则）；支持规则热更新
"""

import json
import os
from typing import List, Optional, Tuple

from pydantic import BaseModel, Field

from .rule_dsl import RuleDefinition, RuleType


class RuleKnowledgeBase:
    """规则知识库管理器"""

    def __init__(self):
        self.rules: List[RuleDefinition] = []
        self.builtin_rules: List[RuleDefinition] = []

    def load_rules_from_file(self, path: str) -> bool:
        """
        从 JSON 文件加载规则

        Args:
            path: JSON 文件路径

        Returns:
            是否成功
        """
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)

            # 支持多种格式
            rules_data = []
            if isinstance(data, dict):
                if "rules" in data:
                    rules_data = data["rules"]
                elif "data" in data:
                    rules_data = data["data"]
            elif isinstance(data, list):
                rules_data = data

            # 解析规则
            self.rules = []
            for item in rules_data:
                if isinstance(item, dict):
                    if "type" in item and isinstance(item["type"], str):
                        item["type"] = RuleType(item["type"])
                    self.rules.append(RuleDefinition(**item))

            return True
        except Exception as e:
            print(f"加载规则文件失败: {e}")
            return False

    def save_rules_to_file(self, path: str) -> bool:
        """
        保存规则到 JSON 文件

        Args:
            path: JSON 文件路径

        Returns:
            是否成功
        """
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            data = {
                "rules": [r.model_dump() for r in self.rules]
            }
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"保存规则文件失败: {e}")
            return False

    def query_rules(self, field_name1: str, field_name2: str) -> List[RuleDefinition]:
        """
        查询字段对的匹配规则

        Args:
            field_name1: 字段1名
            field_name2: 字段2名

        Returns:
            匹配的规则列表
        """
        matched = []

        for rule in self.rules:
            # 检查字段名是否在规则的 source_fields 或 target_fields 中
            if rule.source_fields and field_name1 not in rule.source_fields:
                continue
            if rule.target_fields and field_name2 not in rule.target_fields:
                continue

            # 检查 patterns
            for pattern in rule.patterns:
                pattern_lower = pattern.lower()
                if pattern_lower in field_name1.lower() or pattern_lower in field_name2.lower():
                    matched.append(rule)
                    break

        return matched

    def add_rule(self, rule: RuleDefinition):
        """添加规则"""
        self.rules.append(rule)

    def remove_rule(self, rule: RuleDefinition):
        """移除规则"""
        if rule in self.rules:
            self.rules.remove(rule)

    def get_all_rules(self) -> List[RuleDefinition]:
        """获取所有规则"""
        return self.rules.copy()

    def get_rules_by_type(self, rule_type: RuleType) -> List[RuleDefinition]:
        """按类型获取规则"""
        return [r for r in self.rules if r.type == rule_type]

    def reload(self, path: Optional[str] = None):
        """热更新：重新加载规则"""
        if path:
            self.load_rules_from_file(path)
        # 重新应用内置规则
        self.rules = self.builtin_rules.copy() + self.rules[len(self.builtin_rules):]


def get_preset_rules() -> List[RuleDefinition]:
    """
    获取预置规则库（卫健委互联互通标准中的字段语义等价规则）

    Returns:
        预置规则列表
    """
    return [
        # 精确匹配规则
        RuleDefinition(
            type=RuleType.EXACT_MATCH,
            confidence=1.0,
            patterns=["patient_id"],
            source_fields=["patient_id"],
            target_fields=["patient_id"],
            description="患者ID精确匹配"
        ),
        RuleDefinition(
            type=RuleType.EXACT_MATCH,
            confidence=1.0,
            patterns=["patient_name", "name"],
            source_fields=["patient_name"],
            target_fields=["patient_name"],
            description="患者姓名精确匹配"
        ),
        RuleDefinition(
            type=RuleType.EXACT_MATCH,
            confidence=1.0,
            patterns=["birth_date", "birthday"],
            source_fields=["birth_date"],
            target_fields=["birth_date"],
            description="出生日期精确匹配"
        ),
        RuleDefinition(
            type=RuleType.EXACT_MATCH,
            confidence=1.0,
            patterns=["gender", "sex"],
            source_fields=["gender"],
            target_fields=["gender"],
            description="性别精确匹配"
        ),

        # 同义词规则
        RuleDefinition(
            type=RuleType.SYNONYM,
            confidence=0.85,
            patterns=["allergy_history", "allergy", "gmhistory"],
            source_fields=["allergy_history"],
            target_fields=["adverse_reaction"],
            description="过敏史↔不良反应（语义相近但不完全相同）"
        ),
        RuleDefinition(
            type=RuleType.SYNONYM,
            confidence=0.85,
            patterns=["diagnose_code", "diagnosis_code", "icd_code", "icd10"],
            source_fields=["diagnose_code"],
            target_fields=["diagnose_code"],
            description="诊断编码同义词"
        ),
        RuleDefinition(
            type=RuleType.SYNONYM,
            confidence=0.8,
            patterns=["admission_date", "in_date", "ryrq"],
            source_fields=["admission_date"],
            target_fields=["admission_date"],
            description="入院日期同义词"
        ),
        RuleDefinition(
            type=RuleType.SYNONYM,
            confidence=0.8,
            patterns=["discharge_date", "out_date", "cyrq"],
            source_fields=["discharge_date"],
            target_fields=["discharge_date"],
            description="出院日期同义词"
        ),
        RuleDefinition(
            type=RuleType.SYNONYM,
            confidence=0.75,
            patterns=["order_code", "order_no", "yzbm"],
            source_fields=["order_code"],
            target_fields=["order_code"],
            description="医嘱编号同义词"
        ),

        # 层级规则
        RuleDefinition(
            type=RuleType.HIERARCHICAL,
            confidence=0.7,
            patterns=["patient", "patient_id"],
            source_fields=["patient_name"],
            target_fields=["patient_no"],
            description="患者相关字段层级关系"
        ),
        RuleDefinition(
            type=RuleType.HIERARCHICAL,
            confidence=0.7,
            patterns=["diagnose", "diagnosis"],
            source_fields=["diagnose_code"],
            target_fields=["diagnose_name"],
            description="诊断编码与诊断名称层级关系"
        ),

        # 包含规则
        RuleDefinition(
            type=RuleType.CONTAINMENT,
            confidence=0.65,
            patterns=["code", "dm"],
            source_fields=["diagnose_code"],
            target_fields=["icd_code"],
            description="编码字段包含关系"
        ),
        RuleDefinition(
            type=RuleType.CONTAINMENT,
            confidence=0.6,
            patterns=["date", "rq", "sj"],
            source_fields=["admission_date"],
            target_fields=["discharge_date"],
            description="日期字段包含关系"
        ),

        # 更多同义词规则
        RuleDefinition(
            type=RuleType.SYNONYM,
            confidence=0.8,
            patterns=["surgery_code", "operation_code", "ssdm"],
            source_fields=["surgery_code"],
            target_fields=["surgery_code"],
            description="手术编码同义词"
        ),
        RuleDefinition(
            type=RuleType.SYNONYM,
            confidence=0.8,
            patterns=["medication_name", "drug_name", "ypmc"],
            source_fields=["medication_name"],
            target_fields=["medication_name"],
            description="药品名称同义词"
        ),
        RuleDefinition(
            type=RuleType.SYNONYM,
            confidence=0.75,
            patterns=["dosage", "yl", "dose"],
            source_fields=["dosage"],
            target_fields=["dosage"],
            description="剂量同义词"
        ),
    ]


def create_rule_kb_with_preset() -> RuleKnowledgeBase:
    """
    创建带预置规则的知识库

    Returns:
        RuleKnowledgeBase 实例
    """
    kb = RuleKnowledgeBase()
    kb.builtin_rules = get_preset_rules()
    kb.rules = kb.builtin_rules.copy()
    return kb


# CLI 入口
if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "test":
        print("测试规则知识库...")

        # 创建知识库
        kb = create_rule_kb_with_preset()
        print(f"预置规则共 {len(kb.rules)} 条")

        # 测试查询
        matched = kb.query_rules("allergy_history", "adverse_reaction")
        print(f"查询 allergy_history ↔ adverse_reaction: 找到 {len(matched)} 条规则")

        # 测试加载
        kb2 = RuleKnowledgeBase()
        success = kb2.load_rules_from_file("data/rules.json")
        if success:
            print(f"从文件加载了 {len(kb2.rules)} 条规则")
        else:
            print("规则文件不存在，使用预置规则")
            kb2 = create_rule_kb_with_preset()

        print(f"当前知识库共 {len(kb2.rules)} 条规则")

        # 打印规则类型统计
        for rule_type in RuleType:
            count = len(kb2.get_rules_by_type(rule_type))
            print(f"  {rule_type.value}: {count} 条")

    elif len(sys.argv) > 2 and sys.argv[1] == "load":
        json_path = sys.argv[2]
        kb = RuleKnowledgeBase()
        if kb.load_rules_from_file(json_path):
            print(f"成功加载 {len(kb.rules)} 条规则")
        else:
            print("加载失败")
    else:
        print("用法:")
        print("  python -m src.engine.rule_kb test  测试")
        print("  python -m src.engine.rule_kb load <file.json>  加载规则文件")