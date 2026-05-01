"""
memory_store.py - 用户偏好记忆系统

功能：
  1. 记录用户对 LLM 提取结果的手动修正（diff 追踪）
  2. 汇总形成用户偏好描述
  3. 在 LLM 请求时注入偏好提示词

工作方式：
  - 以 JSON 文件存储于 data/preference_memory.json
  - 每次保存时记录 raw_text 和 final_value 的差异
"""
import json
import os
from datetime import datetime

_MEMORY_PATH = os.path.join(os.path.dirname(__file__), "data", "preference_memory.json")


def _ensure_file():
    os.makedirs(os.path.dirname(_MEMORY_PATH), exist_ok=True)
    if not os.path.exists(_MEMORY_PATH):
        with open(_MEMORY_PATH, "w", encoding="utf-8") as f:
            json.dump({"field_preferences": {}, "edit_history": [], "total_edits": 0}, f, ensure_ascii=False)


def _load():
    _ensure_file()
    with open(_MEMORY_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def _save(data):
    with open(_MEMORY_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def record_edit(field: str, raw_value, final_value, raw_text: str = ""):
    """记录用户对一个字段的修正"""
    data = _load()
    pref = data["field_preferences"]
    if field not in pref:
        pref[field] = {"count": 0, "examples": []}

    old_str = str(raw_value) if raw_value is not None else ""
    new_str = str(final_value) if final_value is not None else ""
    if old_str != new_str:
        pref[field]["count"] += 1
        pref[field]["examples"].append({
            "from": old_str,
            "to": new_str,
            "raw_snippet": raw_text[:100] if raw_text else "",
            "ts": datetime.utcnow().isoformat()
        })
        if len(pref[field]["examples"]) > 5:
            pref[field]["examples"] = pref[field]["examples"][-5:]

    data["total_edits"] = data.get("total_edits", 0) + 1
    data["edit_history"].append({
        "field": field,
        "from": old_str,
        "to": new_str,
        "ts": datetime.utcnow().isoformat()
    })
    if len(data["edit_history"]) > 100:
        data["edit_history"] = data["edit_history"][-100:]
    _save(data)


def build_preference_prompt() -> str:
    """构建偏好提示词片段，注入 LLM system prompt"""
    data = _load()
    pref = data["field_preferences"]
    if not pref:
        return ""

    lines = []
    lines.append("\n[用户偏好参考 - 基于历史修正学习]")
    for field, info in sorted(pref.items()):
        if info["count"] >= 2:
            corrections = info["examples"]
            from_to_pairs = [(c["from"], c["to"]) for c in corrections]
            if all(f == "" for f, _ in from_to_pairs):
                lines.append(f"  - {field}: 用户倾向于填写 '{from_to_pairs[0][1]}' 格式")
            elif all(t == "" for _, t in from_to_pairs):
                lines.append(f"  - {field}: 用户倾向于留空此字段")
            else:
                common_to = max(set(t for _, t in from_to_pairs), key=lambda x: sum(1 for _, t2 in from_to_pairs if t2 == x))
                if common_to:
                    lines.append(f"  - {field}: 用户偏好值 '{common_to}'")
    if len(lines) <= 1:
        return ""
    lines.append("[提示：请尽可能尊重以上用户偏好，但以实际文本为准]")
    return "\n".join(lines)


def clear():
    """清空偏好记忆（调试用）"""
    _save({"field_preferences": {}, "edit_history": [], "total_edits": 0})
