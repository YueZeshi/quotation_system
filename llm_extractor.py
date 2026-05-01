"""
llm_extractor.py - 调用 LLM API 从自由文本中提取结构化询价信息

输入：
    "客户ABC问ROT--BE2030--FR95500--ROT的运费，
    物流商DHL报了2100欧元含油，有效期到6月底"

输出：
    {
        "customer": "客户ABC",
        "route_code": "ROT--BE2030--FR95500--ROT",
        "supplier": "DHL",
        "price": 2100.0,
        "currency": "EUR",
        "price_unit": "per shipment",
        "valid_date": "2026-06-30",
        "expiry_date": null,
        "raw_text": "...",
        "confidence": 0.92
    }
"""
import json
import re
from datetime import datetime, timedelta
from openai import OpenAI
from config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL


client = OpenAI(api_key=LLM_API_KEY, base_url=LLM_BASE_URL)


EXTRACTION_SYSTEM_PROMPT = """你是一个物流询价信息提取助手。
从用户提供的自由文本中提取询价关键信息，返回严格的 JSON 格式。

字段说明:
- customer: 发起询价的客户名称。如果文本中没有明确客户名，使用 "未知客户"
- route_code: 路线，保持原始格式（如 "ROT--BE2030--FR95500--ROT"）。如果文本描述为非标准格式，转换为标准点对点格式
- supplier: 报价供应商名称。如果没有提到，使用 "未知供应商"
- price: 价格数值（纯数字，不含货币符号）
- currency: 货币代码，如 EUR, USD, CNY。默认为 EUR
- price_unit: 价格单位，如 "per shipment", "per km", "per kg", "per container"。默认为 "per shipment"
- valid_date: 报价有效期截止日期，格式 YYYY-MM-DD。如果提到"到月底""下个月15号"等，基于当前日期 {today} 推算
- expiry_date: 报价过期日期，格式同 valid_date（通常与 valid_date 相同）
- route_origin: 路线起点城市/代码
- route_destination: 路线终点城市/代码
- notes: 文本中其他值得记录的备注信息

规则:
1. 只返回 JSON，不要任何解释
2. 缺失字段用 null
3. 价格只提取数字部分
4. 路线保持客户原始描述格式，不要翻译或转换地名
5. 确保 JSON 合法可解析

当前日期: {today}
"""


def extract_quotation(text: str,
                      fewshot_examples: list[dict] | None = None,
                      preference_prompt: str = "") -> dict:
    """
    从自由文本提取询价信息

    Args:
        text: 自由文本内容
        fewshot_examples: 可选的 few-shot 示例列表，每个元素为 {"raw_text": ..., "parsed": {...}}
        preference_prompt: 可选的用户偏好提示词

    Returns:
        dict 包含提取的结构化数据 + confidence 评分
    """
    today = datetime.now().strftime("%Y-%m-%d")
    system_prompt = EXTRACTION_SYSTEM_PROMPT.format(today=today)

    messages = [
        {"role": "system", "content": system_prompt},
    ]

    # 注入用户偏好提示
    if preference_prompt:
        messages[0]["content"] += "\n" + preference_prompt

    # 注入 few-shot 示例
    if fewshot_examples:
        for i, ex in enumerate(fewshot_examples):
            raw = ex.get("raw_text", "")
            parsed = ex.get("parsed", {})
            messages.append({
                "role": "user",
                "content": f"[示例 {i+1}]\n{raw}"
            })
            messages.append({
                "role": "assistant",
                "content": json.dumps(parsed, ensure_ascii=False)
            })

    # 当前要提取的文本
    messages.append({"role": "user", "content": text})

    try:
        response = client.chat.completions.create(
            model=LLM_MODEL,
            messages=messages,
            temperature=0.1,   # 低温度提高一致性
            max_tokens=800,
        )

        content = response.choices[0].message.content.strip()

        # 尝试清理 Markdown 代码块
        if content.startswith("```"):
            content = re.sub(r'^```(?:json)?\s*', '', content)
            content = re.sub(r'\s*```$', '', content)

        result = json.loads(content)

        # 补充元信息
        result["raw_text"] = text
        result["confidence"] = _estimate_confidence(result)

        return result

    except json.JSONDecodeError as e:
        return {
            "error": f"LLM 返回了无效的 JSON: {str(e)}",
            "raw_response": content if 'content' in dir() else "",
            "raw_text": text,
        }
    except Exception as e:
        return {
            "error": f"LLM 调用失败: {str(e)}",
            "raw_text": text,
        }


def _estimate_confidence(result: dict) -> float:
    """简单估算提取结果的完整度"""
    score = 1.0
    if result.get("customer") in (None, "未知客户", ""):
        score -= 0.2
    if result.get("route_code") in (None, ""):
        score -= 0.3
    if result.get("supplier") in (None, "未知供应商", ""):
        score -= 0.1
    if result.get("price") is None:
        score -= 0.3
    if result.get("valid_date") is None:
        score -= 0.1
    return max(0.0, round(score, 2))


def batch_extract(texts: list[str]) -> list[dict]:
    """批量提取"""
    return [extract_quotation(t) for t in texts]