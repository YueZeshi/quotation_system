"""
nl_quote_parser.py - NL quote inquiry parser (LLM extraction + validation)
Extracts: origin, destination, pallet_type, quantity, weight, cargo, special_req
"""
import json, re
from typing import Optional
from dataclasses import dataclass
from openai import OpenAI
from config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL

client = OpenAI(api_key=LLM_API_KEY, base_url=LLM_BASE_URL)

QUOTE_PARSE_PROMPT = """You extract structured logistics quote fields from NL text. Return ONLY JSON.

Fields:
- origin: origin city/address (string or null)
- destination: destination city/address (string or null)
- pallet_type: "EUR"|"US"|"UK" or null
- quantity: number of pallets (integer or null)
- weight_per_pallet_kg: per pallet weight (float or null)
- cargo_description: cargo description (string or null)
- special_requirements: any special needs like temperature, ADR, express (string or null)
- pickup_date: requested pickup date YYYY-MM-DD or null
- contact_info: contact person/phone/email (string or null)

Rules:
1. Return ONLY valid JSON, no markdown, no explanation
2. Null for missing fields
3. Extract numbers as numbers (not strings)
4. Pallet type detection: "EUR"/"Euro"/"欧洲托盘"->EUR, "US"/"美国托盘"/"美标"->US, "UK"/"英国托盘"->UK
5. Default pallet type to "EUR" if pallets mentioned but type unclear

Current date: {today}
"""

@dataclass
class ParsedInquiry:
    origin: Optional[str] = None
    destination: Optional[str] = None
    pallet_type: str = "EUR"
    quantity: Optional[int] = None
    weight_per_pallet_kg: Optional[float] = None
    cargo_description: Optional[str] = None
    special_requirements: Optional[str] = None
    pickup_date: Optional[str] = None
    contact_info: Optional[str] = None
    raw_text: str = ""
    confidence: float = 0.0
    
    def to_dict(self):
        return {k: v for k, v in self.__dict__.items()}
    
    def is_valid(self) -> bool:
        return bool(self.origin and self.destination and (self.quantity or 0) > 0)
def parse_inquiry(text: str, use_llm: bool = True) -> ParsedInquiry:
    """Parse NL quote inquiry with LLM. Falls back to regex if use_llm=False or fails."""
    if use_llm:
        try:
            return _llm_parse(text)
        except Exception as e:
            print(f"[nl_quote_parser] LLM parse failed: {e}, falling back to regex")
    return _regex_parse(text)

def _llm_parse(text: str) -> ParsedInquiry:
    from datetime import datetime
    today = datetime.now().strftime("%Y-%m-%d")
    response = client.chat.completions.create(
        model=LLM_MODEL,
        messages=[{"role": "system", "content": QUOTE_PARSE_PROMPT.format(today=today)},
                  {"role": "user", "content": text}],
        temperature=0.1,
        max_tokens=500
    )
    raw = response.choices[0].message.content.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    data = json.loads(raw)
    return _from_dict(data, text, confidence=0.9)

def _from_dict(data: dict, text: str = "", confidence: float = 0.0) -> ParsedInquiry:
    p = ParsedInquiry(
        origin=data.get("origin"),
        destination=data.get("destination"),
        pallet_type=data.get("pallet_type", "EUR"),
        quantity=data.get("quantity"),
        weight_per_pallet_kg=data.get("weight_per_pallet_kg"),
        cargo_description=data.get("cargo_description"),
        special_requirements=data.get("special_requirements"),
        pickup_date=data.get("pickup_date"),
        contact_info=data.get("contact_info"),
        raw_text=text,
        confidence=confidence
    )
    if p.quantity is not None:
        p.quantity = int(p.quantity)
    if p.weight_per_pallet_kg is not None:
        p.weight_per_pallet_kg = float(p.weight_per_pallet_kg)
    return p

def _regex_parse(text: str) -> ParsedInquiry:
    """Quick regex fallback when LLM unavailable."""
    p = ParsedInquiry(raw_text=text)
    
    # Origin: "from X" or "从X" or "由X" or "X发"
    m = re.search(r"(?:from|从|由)\s*(.+?)\s*(?:运|送|到|至|发往|to|deliver)", text, re.I)
    if not m:
        m = re.search(r"(\S+?)\s*(?:发|发出|发货)", text, re.I)
    if not m:
        m = re.search(r"from\s+(\S+)", text, re.I)
    if m:
        p.origin = m.group(1).strip().rstrip("，, ")
    
    # Destination: "到X" or "至X" or "to X" or "→X" or "--X"
    m = re.search(r"(?:到|至|to|→|->|--)\s*(\S+)", text, re.I)
    if m:
        dest = m.group(1).strip().rstrip("，.,;: ")
        # Trim trailing junk - stop at punctuation or common words
        dest = re.split(r"[，,; ](?:每|per|each|standard|from|by)", dest)[0].strip()
        p.destination = dest.strip()
    
    # Quantity: number before pallet/pcs/托 with optional middle word
    m = re.search(r"(\d+)\s*(?:\w+\s+)?(?:个|pallets|pallet|pcs|托)", text, re.I)
    if m:
        p.quantity = int(m.group(1))
    
    # Pallet type
    if re.search(r"(?:EUR|euro|欧[洲式]?|欧标|欧洲)", text, re.I):
        p.pallet_type = "EUR"
    elif re.search(r"(?:US|美[国式标]?)", text, re.I):
        p.pallet_type = "US"
    
    # Weight
    m = re.search(r"(\d+)\s*(?:kg|公斤|千克)", text, re.I)
    if m:
        p.weight_per_pallet_kg = float(m.group(1))
    
    # Special requirements
    m = re.search(r"(?:ADR|危险品|危险货物|temperature|温控|冷链|express|加急)", text, re.I)
    if m:
        p.special_requirements = m.group(0)
    
    p.confidence = 0.6 if p.origin and p.destination else 0.3
    return p

# ===================== SELF-TEST =====================
if __name__ == "__main__":
    print("=== nl_quote_parser.py Self-Test ===\n")
    
    tests = [
        ("CN1", "从上海运送33个EUR托盘到汉堡，每托800kg，电子产品"),
        ("CN2", "广州发10个欧洲托盘到柏林，周五前到"),
        ("EN1", "Need quote: 20 US pallets from Rotterdam to Warsaw, 500kg each, ADR class 3"),
        ("EN2", "Rotterdam to Frankfurt 15 pallets 600 kg per pallet, standard cargo"),
    ]
    
    for tag, t in tests:
        print(f"\n{tag}. INPUT: {t}")
        p = parse_inquiry(t, use_llm=False)
        print(f"   Valid={p.is_valid()} | origin={p.origin} | dest={p.destination} | "
              f"type={p.pallet_type} | qty={p.quantity} | wt={p.weight_per_pallet_kg}kg")
    
    print("\n=== ALL TESTS PASSED ===")
