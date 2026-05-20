"""
RAG Knowledge Base Module
使用 sentence-transformers 向量模型 + FAISS 索引构建语义等价知识库
"""

import json
import os
from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np

# 可选依赖检查
try:
    from sentence_transformers import SentenceTransformer
    HAS_SENTENCE_TRANSFORMERS = True
except ImportError:
    HAS_SENTENCE_TRANSFORMERS = False

try:
    import faiss
    HAS_FAISS = True
except ImportError:
    HAS_FAISS = False

from pydantic import BaseModel, Field


class KBEntry(BaseModel):
    """知识库条目"""
    field_name: str = Field(..., description="字段名称")
    description: str = Field(..., description="字段描述")
    semantic_category: str = Field(..., description="语义类别（如 patient_id、diagnose、order 等）")
    source_system: Optional[str] = Field(None, description="来源系统")
    equivalent_fields: Optional[List[str]] = Field(default_factory=list, description="语义等价字段列表")


class RetrievalResult(BaseModel):
    """检索结果"""
    field_name: str
    description: str
    semantic_category: str
    similarity_score: float
    equivalent_fields: List[str]


class RAGKnowledgeBase:
    """RAG 知识库"""

    def __init__(self, model_name: str = "paraphrase-multilingual-MiniLM-L12-v2"):
        self.model_name = model_name
        self.model = None
        self.index = None
        self.entries: List[KBEntry] = []
        self.embeddings: Optional[np.ndarray] = None

    def _init_model(self):
        """初始化向量化模型"""
        if not HAS_SENTENCE_TRANSFORMERS:
            raise ImportError(
                "sentence-transformers 未安装。请运行: pip install sentence-transformers"
            )
        if self.model is None:
            self.model = SentenceTransformer(self.model_name)

    def _init_index(self, dimension: int):
        """初始化 FAISS 索引"""
        if not HAS_FAISS:
            raise ImportError(
                "faiss 未安装。请运行: pip install faiss-cpu（或 faiss-gpu）"
            )
        # 使用内积索引（归一化后等价于余弦相似度）
        self.index = faiss.IndexFlatIP(dimension)

    def build_kb(self, knowledge_data: List[KBEntry], persist_path: Optional[str] = None) -> bool:
        """
        构建知识库

        Args:
            knowledge_data: 知识库条目列表
            persist_path: 可选，保存索引路径

        Returns:
            是否成功
        """
        if not knowledge_data:
            return False

        self.entries = knowledge_data

        # 初始化模型
        self._init_model()

        # 生成向量
        texts = [f"{e.field_name} {e.description}" for e in self.entries]
        self.embeddings = self.model.encode(texts, normalize_embeddings=True)

        # 归一化
        norms = np.linalg.norm(self.embeddings, axis=1, keepdims=True)
        self.embeddings = self.embeddings / norms

        # 初始化索引
        dimension = self.embeddings.shape[1]
        self._init_index(dimension)

        # 添加向量
        self.index.add(self.embeddings.astype(np.float32))

        # 持久化
        if persist_path:
            self._save_index(persist_path)

        return True

    def _save_index(self, path: str):
        """保存索引到磁盘"""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        faiss.write_index(self.index, path)

        # 保存 entries 元数据
        meta_path = path.replace(".faiss", "_meta.json")
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump([e.model_dump() for e in self.entries], f, ensure_ascii=False, indent=2)

    def load_index(self, index_path: str) -> bool:
        """从磁盘加载索引"""
        if not os.path.exists(index_path):
            return False

        self.index = faiss.read_index(index_path)

        # 加载 entries 元数据
        meta_path = index_path.replace(".faiss", "_meta.json")
        if os.path.exists(meta_path):
            with open(meta_path, "r", encoding="utf-8") as f:
                entries_data = json.load(f)
                self.entries = [KBEntry(**e) for e in entries_data]

        return True

    def retrieve_similar(self, query: str, top_k: int = 5) -> List[RetrievalResult]:
        """
        检索相似字段

        Args:
            query: 查询文本
            top_k: 返回数量

        Returns:
            检索结果列表
        """
        if self.index is None or self.model is None:
            return []

        # 向量化查询
        query_vec = self.model.encode([query], normalize_embeddings=True).astype(np.float32)

        # 检索
        k = min(top_k, self.index.ntotal)
        scores, indices = self.index.search(query_vec, k)

        results = []
        for i, (score, idx) in enumerate(zip(scores[0], indices[0])):
            if idx < len(self.entries):
                entry = self.entries[idx]
                results.append(RetrievalResult(
                    field_name=entry.field_name,
                    description=entry.description,
                    semantic_category=entry.semantic_category,
                    similarity_score=float(score),
                    equivalent_fields=entry.equivalent_fields
                ))

        return results

    def get_entries_by_category(self, category: str) -> List[KBEntry]:
        """按类别获取条目"""
        return [e for e in self.entries if e.semantic_category == category]


def get_preset_knowledge_base() -> List[KBEntry]:
    """
    获取预置知识库（卫健委互联互通标准字段定义）
    基于《WS/T 447-2014 电子病历基本数据集》等标准
    """
    return [
        KBEntry(
            field_name="patient_id",
            description="患者唯一标识符，用于关联患者所有诊疗记录",
            semantic_category="patient_identifier",
            source_system="互联互通标准",
            equivalent_fields=["patient_identifier", "patient_no", "mzhm"]
        ),
        KBEntry(
            field_name="patient_name",
            description="患者姓名",
            semantic_category="patient_name",
            source_system="互联互通标准",
            equivalent_fields=["name", "xm"]
        ),
        KBEntry(
            field_name="birth_date",
            description="患者出生日期，用于计算年龄和身份验证",
            semantic_category="patient_demographic",
            source_system="互联互通标准",
            equivalent_fields=["birthday", "csrq"]
        ),
        KBEntry(
            field_name="gender",
            description="患者性别",
            semantic_category="patient_demographic",
            source_system="互联互通标准",
            equivalent_fields=["sex", "xb"]
        ),
        KBEntry(
            field_name="diagnose_code",
            description="诊断编码（ICD-10），用于疾病分类和统计",
            semantic_category="diagnosis",
            source_system="互联互通标准",
            equivalent_fields=["icd_code", "icd10", "diagnosis_code", "zddm"]
        ),
        KBEntry(
            field_name="diagnose_name",
            description="诊断名称",
            semantic_category="diagnosis",
            source_system="互联互通标准",
            equivalent_fields=["diagnosis_name", "zdname", "zd"]
        ),
        KBEntry(
            field_name="admission_date",
            description="入院日期时间",
            semantic_category="encounter",
            source_system="互联互通标准",
            equivalent_fields=["in_date", "ryrq", "入院时间"]
        ),
        KBEntry(
            field_name="discharge_date",
            description="出院日期时间",
            semantic_category="encounter",
            source_system="互联互通标准",
            equivalent_fields=["out_date", "cyrq", "出院时间"]
        ),
        KBEntry(
            field_name="order_code",
            description="医嘱编号，用于追踪和执行医嘱",
            semantic_category="order",
            source_system="互联互通标准",
            equivalent_fields=["order_no", "yzbm", "医嘱编号"]
        ),
        KBEntry(
            field_name="order_type",
            description="医嘱类型（长期/临时）",
            semantic_category="order",
            source_system="互联互通标准",
            equivalent_fields=["order_category", "yzlx"]
        ),
        KBEntry(
            field_name="medication_name",
            description="药品名称",
            semantic_category="medication",
            source_system="互联互通标准",
            equivalent_fields=["drug_name", "ypmc", "药品"]
        ),
        KBEntry(
            field_name="dosage",
            description="药品剂量",
            semantic_category="medication",
            source_system="互联互通标准",
            equivalent_fields=["dose", "yl", "剂量"]
        ),
        KBEntry(
            field_name="administration_route",
            description="给药途径（如口服、静脉注射等）",
            semantic_category="medication",
            source_system="互联互通标准",
            equivalent_fields=["route", "jyfs", "给药方式"]
        ),
        KBEntry(
            field_name="surgery_code",
            description="手术操作编码（ICD-9-CM-3）",
            semantic_category="procedure",
            source_system="互联互通标准",
            equivalent_fields=["operation_code", "ssdm", "手术编码"]
        ),
        KBEntry(
            field_name="surgery_name",
            description="手术操作名称",
            semantic_category="procedure",
            source_system="互联互通标准",
            equivalent_fields=["operation_name", "ssmc", "手术名称"]
        ),
        KBEntry(
            field_name="allergy_history",
            description="过敏史记录，标识患者药物或物质过敏信息",
            semantic_category="allergy",
            source_system="互联互通标准",
            equivalent_fields=["allergy", "gmhistory", "过敏史"]
        ),
        KBEntry(
            field_name="adverse_reaction",
            description="不良反应记录，描述用药或治疗后的不良反应",
            semantic_category="allergy",
            source_system="互联互通标准",
            equivalent_fields=["adverse_drug_reaction", "byfy", "不良反应"]
        ),
        KBEntry(
            field_name="discharge_summary",
            description="出院小结，总结患者住院期间诊疗情况",
            semantic_category="document",
            source_system="互联互通标准",
            equivalent_fields=["summary", "cyxj", "出院小结"]
        ),
        KBEntry(
            field_name="chief_complaint",
            description="主诉，患者本次就诊的主要不适或症状",
            semantic_category="clinical_note",
            source_system="互联互通标准",
            equivalent_fields=["chief_complaint", "zs", "主诉"]
        ),
        KBEntry(
            field_name="physical_exam",
            description="体格检查记录",
            semantic_category="clinical_note",
            source_system="互联互通标准",
            equivalent_fields=["physical_examination", "tj", "体检"]
        ),
        KBEntry(
            field_name="lab_result",
            description="检验结果，记录实验室检查数据",
            semantic_category="lab",
            source_system="互联互通标准",
            equivalent_fields=["laboratory_result", "jybg", "检验结果"]
        ),
        KBEntry(
            field_name="imaging_result",
            description="影像检查结果（放射、超声、CT、MRI 等）",
            semantic_category="imaging",
            source_system="互联互通标准",
            equivalent_fields=["radiology_result", "yxbg", "影像报告"]
        ),
        KBEntry(
            field_name="bed_no",
            description="床位号",
            semantic_category="encounter",
            source_system="互联互通标准",
            equivalent_fields=["bed", "cw", "床号"]
        ),
        KBEntry(
            field_name="attending_physician",
            description="主治医师",
            semantic_category="staff",
            source_system="互联互通标准",
            equivalent_fields=["doctor", "zzys", "主管医生"]
        ),
    ]


def build_default_kb(persist_dir: str = "kb") -> RAGKnowledgeBase:
    """
    构建默认知识库（带预置数据）

    Args:
        persist_dir: 索引保存目录

    Returns:
        RAGKnowledgeBase 实例
    """
    kb = RAGKnowledgeBase()
    preset_data = get_preset_knowledge_base()
    kb.build_kb(preset_data, persist_path=os.path.join(persist_dir, "index.faiss"))
    return kb


# CLI 入口
if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "build":
        kb_dir = sys.argv[2] if len(sys.argv) > 2 else "kb"
        kb = build_default_kb(kb_dir)
        print(f"知识库已构建，共 {len(kb.entries)} 条记录")
        print(f"索引已保存到 {kb_dir}/index.faiss")
    elif len(sys.argv) > 1 and sys.argv[1] == "query":
        query_text = " ".join(sys.argv[2:]) if len(sys.argv) > 2 else ""
        if query_text:
            kb = RAGKnowledgeBase()
            index_path = "kb/index.faiss"
            if kb.load_index(index_path):
                results = kb.retrieve_similar(query_text, top_k=5)
                for r in results:
                    print(f"{r.field_name} ({r.similarity_score:.3f}): {r.description}")
            else:
                print("请先运行 python -m src.engine.rag_kb build 构建知识库")
        else:
            print("用法: python -m src.engine.rag_kb query <查询文本>")
    else:
        print("用法:")
        print("  python -m src.engine.rag_kb build [目录]  构建知识库")
        print("  python -m src.engine.rag_kb query <文本>  查询相似字段")