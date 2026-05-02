"""
image_route_parser.py - 图片路线解析模块
OCR 识别图片中的路线文本，提取路线代码并调用 parse_route 解析

用法:
    from image_route_parser import parse_route_from_image
    result = parse_route_from_image("path/to/image.png")
    # 或
    result = parse_route_from_image(PIL_Image.open("path/to/image.png"))
"""
import re
from typing import Optional, Dict, Any, Union
from PIL import Image as PIL_Image
from ocr_utils import ocr_image
from route_engine import parse_route


# ---- 内部工具 ----

def _sort_texts_by_position(details: list) -> str:
    """
    根据 bbox 坐标排序 OCR 文本，智能合并同行的文字块。
    解决 "BER->MUC->F" + "RA" 这种 OCR 切分问题。
    """
    if not details:
        return ""
    items = []
    for d in details:
        bbox = d['bbox']  # [[x1,y1],[x2,y1],[x2,y2],[x1,y2]]
        x1, y1 = bbox[0]
        x2, y2 = bbox[2]
        cx = (x1 + x2) / 2
        cy = (y1 + y2) / 2
        items.append({'text': d['text'], 'x1': x1, 'x2': x2, 'cx': cx, 'cy': cy})
    # 先按Y排序(从上到下)，再按X排序(从左到右)
    items.sort(key=lambda it: (it['cy'], it['x1']))
    # 合并同行 (Y中轴差距<25px视为同一行)
    Y_THRESHOLD = 25
    rows = []
    cur = [items[0]]
    for it in items[1:]:
        if abs(it['cy'] - cur[-1]['cy']) < Y_THRESHOLD:
            cur.append(it)
        else:
            rows.append(cur)
            cur = [it]
    rows.append(cur)
    # 行内按X排序后合并
    out_parts = []
    for row in rows:
        row.sort(key=lambda it: it['x1'])
        out_parts.append(''.join(it['text'] for it in row))
    return ' '.join(out_parts)


def _clean_route_text(text: str) -> str:
    """从 OCR 文本中提取路线代码字符串（如 'FRA->CDG->WAW'）。"""
    if not text:
        return ""
    text_upper = text.upper()
    # 先统一箭头格式 → 为 --
    text_upper = text_upper.replace('\u2192', '--')  # →
    text_upper = text_upper.replace('\u2014', '-')   # —
    text_upper = text_upper.replace('\u2013', '-')   # –

    # 1) 优先匹配完整路线模式: CODE--CODE--CODE... (含空格分隔)
    route_pattern = re.findall(
        r'(?:[A-Z0-9]{3,8}\s*(?:->|--)\s*)+[A-Z0-9]{3,8}',
        text_upper
    )
    if not route_pattern:
        # 尝试空格分隔模式: FRA CDG WAW → 也视为路线
        route_pattern = re.findall(
            r'(?:[A-Z0-9]{3,8}\s+)+[A-Z0-9]{3,8}',
            text_upper
        )
    if not route_pattern:
        # 混合模式: FRA->CDG WAW
        # 先把 -- 转 --，再统一处理
        temp = re.sub(r'\s*->\s*', '--', text_upper)
        route_pattern = re.findall(
            r'(?:[A-Z0-9]{3,8}(?:\s+|\s*--\s*))+[A-Z0-9]{3,8}',
            temp
        )
    if route_pattern:
        longest = max(route_pattern, key=len)
        longest = re.sub(r'\s*(->|--)\s*', '--', longest)
        # 空格分隔也转 --
        longest = re.sub(r'\s+', '--', longest)
        return longest

    # 2) 按token提取代码
    tokens = re.split(r'[\s,;|/\\():]+', text_upper)
    codes = []
    for t in tokens:
        t = t.strip().rstrip(',.;:!?)(')
        if re.match(r'^[A-Z]{2}\d{4,5}$', t):      # 邮编格式 DE10115
            codes.append(t)
        elif re.match(r'^[A-Z]{3}$', t):             # 3字母空港代码
            codes.append(t)
        elif re.match(r'^\d{5}$', t):                # 数字邮编
            codes.append(t)
        elif re.match(r'^[A-Z]\d{4,5}$', t):         # 字母+数字 (B1234)
            codes.append(t)
    # 去重保持顺序
    seen = set()
    unique = []
    for c in codes:
        if c not in seen:
            seen.add(c)
            unique.append(c)
    if len(unique) >= 2:
        return '->'.join(unique)
    # 少于2个代码时，返回原始text（保留原有->符号）
    return ''


# ---- 公开 API ----

def ocr_extract_route_text(image_input: Union[str, PIL_Image.Image, bytes, object]) -> Dict[str, Any]:
    """
    OCR 识别图片中的文字，提取路线代码字符串。
    :param image_input: PIL Image 对象、文件路径、BytesIO/binary (如 Streamlit UploadedFile)
    :return: dict { raw_text, sorted_text, route_text, details }
    """
    # 转换 file-like / BytesIO 为 PIL Image
    if not isinstance(image_input, (str, PIL_Image.Image)):
        try:
            image_input = PIL_Image.open(image_input)
        except Exception:
            pass  # 交给 ocr_image 处理错误
    ocr_result = ocr_image(image_input)
    raw_text = ocr_result['text']
    details = ocr_result.get('details', [])
    sorted_text = _sort_texts_by_position(details)
    route_text = _clean_route_text(sorted_text or raw_text)
    return {
        'raw_text': raw_text,
        'sorted_text': sorted_text,
        'route_text': route_text,
        'details': details,
    }


def parse_route_from_image(image_input: Union[str, PIL_Image.Image]) -> Dict[str, Any]:
    """
    OCR 识别图片中的路线文字并解析。
    :param image_input: PIL Image 或文件路径
    :return: parse_route() 结果 + OCR 原始信息
    """
    ocr_info = ocr_extract_route_text(image_input)
    if not ocr_info['route_text']:
        return {
            'error': '\u672a\u80fd\u4ece\u56fe\u7247\u4e2d\u8bc6\u522b\u51fa\u8def\u7ebf\u4ee3\u7801',
            'ocr_raw_text': ocr_info['raw_text'],
            'ocr_sorted_text': ocr_info['sorted_text'],
        }
    r = parse_route(ocr_info['route_text'])
    r['ocr_raw_text'] = ocr_info['raw_text']
    r['ocr_sorted_text'] = ocr_info['sorted_text']
    r['ocr_route_text'] = ocr_info['route_text']
    return r


# ---- 测试 ----
if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        r = parse_route_from_image(sys.argv[1])
        from pprint import pprint
        pprint(r)
    else:
        print("\u7528\u6cd5: python image_route_parser.py <\u56fe\u7247\u8def\u5f84>")