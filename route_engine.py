"""
route_engine.py - 路线解析 + 地理编码 + 距离估算

支持的路线格式：
    ROT--BE2030--FR95500--ROT         标准格式
    ROT -> BE2030 -> FR95500 -> ROT  箭头分隔
    ROT - BE2030 - FR95500 - ROT     短横分隔
    ROT > BE2030 > FR95500 > ROT     箭头分隔

输出：标准化 route_code + 各点地名 + 估算总距离(km)
"""
import json
import re
from functools import lru_cache
from geopy.geocoders import Nominatim
from geopy.distance import geodesic
from config import NOMINATIM_USER_AGENT, ROAD_DISTANCE_FACTOR, GEOCODE_CACHE_SIZE


# 初始化 Nominatim（自定义 UA）
geolocator = Nominatim(user_agent=NOMINATIM_USER_AGENT)


# 内置坐标映射（Nominatim 不可达时的硬编码 fallback）
_HARDCODED_COORDS = {
    "ROT": (51.9244, 4.4777, "Rotterdam, Netherlands"),
    "BE2030": (51.2194, 4.4025, "Antwerp 2030, Belgium"),
    "FR95500": (48.9866, 2.4487, "Gonesse 95500, France"),
}


@lru_cache(maxsize=GEOCODE_CACHE_SIZE)
def _geocode(point_str):
    """
    地理编码 + 缓存
    输入 "ROT" / "BE2030" / "FR95500" 等
    返回 (lat, lon, display_name) 或 None
    """
    # 1. 尝试 Nominatim
    try:
        location = geolocator.geocode(point_str, timeout=10)
        if location:
            return (location.latitude, location.longitude, location.address)
    except Exception:
        pass

    # 2. 用常见代码映射再次尝试 Nominatim
    code_map = {
        "ROT": "Rotterdam, Netherlands",
        "BE2030": "Antwerp 2030, Belgium",
        "FR95500": "Gonesse 95500, France",
    }
    if point_str in code_map:
        try:
            location = geolocator.geocode(code_map[point_str], timeout=10)
            if location:
                return (location.latitude, location.longitude, location.address)
        except Exception:
            pass

    # 3. 硬编码坐标兜底
    if point_str in _HARDCODED_COORDS:
        return _HARDCODED_COORDS[point_str]

    return None


def parse_route(route_str):
    """
    解析路线字符串

    返回 dict:
        {
            "route_code": "ROT--BE2030--FR95500--ROT",
            "points": ["ROT", "BE2030", "FR95500", "ROT"],
            "place_names": {"ROT": "Rotterdam, Netherlands", ...},
            "is_circular": True,
            "total_distance_km": 687.5,
            "distance_method": "geodesic x 1.35",
            "segments": [{"from": "ROT", "to": "BE2030", "km": 105.2}, ...]
        }
    """
    # 统一所有常见分隔符为 "--" 用于内部解析
    cleaned = route_str.strip()
    unified = re.sub(r'\s*(?:-->|->|--|>|-)\s*', '--', cleaned)
    parts = [p.strip() for p in unified.split('--') if p.strip()]

    if len(parts) < 2:
        return {"error": f"路线至少需要2个点，当前解析到{len(parts)}个: {parts}"}

    # 是否为环线（首尾相同）
    is_circular = (parts[0] == parts[-1]) if len(parts) > 2 else False

    # 标准化路线码（无空格，用 "--" 连接）
    route_code = "--".join(parts)

    # 地理编码
    place_names = {}
    coords = []
    for pt in parts:
        geo = _geocode(pt)
        if geo:
            place_names[pt] = geo[2]  # display_name
            coords.append((geo[0], geo[1]))
        else:
            place_names[pt] = f"未识别: {pt}"
            coords.append(None)

    # 计算距离
    segments = []
    total_km = 0.0
    valid_count = 0
    for i in range(len(parts) - 1):
        a, b = coords[i], coords[i + 1]
        seg = {"from": parts[i], "to": parts[i + 1], "km": None, "km_road_estimated": None}
        if a and b:
            direct_km = geodesic(a, b).kilometers
            road_km = round(direct_km * ROAD_DISTANCE_FACTOR, 1)
            seg["km"] = round(direct_km, 1)
            seg["km_road_estimated"] = road_km
            total_km += road_km
            valid_count += 1
        segments.append(seg)

    if valid_count == 0:
        total_km = None
    else:
        total_km = round(total_km, 1)

    return {
        "route_code": route_code,
        "points": parts,
        "place_names": place_names,
        "is_circular": is_circular,
        "total_distance_km": total_km,
        "distance_method": f"geodesic × {ROAD_DISTANCE_FACTOR}" if total_km else "无有效坐标",
        "segments": segments,
    }


def estimate_distance_only(route_str):
    """
    仅计算距离（用于快速预览），返回 (total_km, method) 或 (None, error_msg)
    """
    result = parse_route(route_str)
    if "error" in result:
        return None, result["error"]
    return result.get("total_distance_km"), result.get("distance_method", "")