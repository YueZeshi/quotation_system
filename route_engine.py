"""
route_engine.py - 基于图数据库的路线距离引擎（新版）

架构：
  route_nodes (节点表) ← route_edges (边表) → NetworkX 内存图
  首次遇新路段 → OSRM 算实际行车距离 → 缓存到 route_edges
  后续同路段 → O(1) DB查询

支持的路线格式：
    ROT--BE2030--FR95500--ROT         标准格式
    ROT -> BE2030 -> FR95500 -> ROT  箭头分隔
    ROT - BE2030 - FR95500 - ROT     短横分隔
    ROT > BE2030 > FR95500 > ROT     箭头分隔

输出：标准化 route_code + 各点地名 + OSRM实际行车距离(km)
"""
import json
import re
import logging
import requests
import time
from functools import lru_cache
from datetime import datetime

logger = logging.getLogger(__name__)

# ========== 欧洲交通枢纽种子数据 ==========
# 覆盖主要海港、空港、内陆物流枢纽
EUROPEAN_HUBS = {
    # === 主要海港 (保留) ===
    "ROT":    {"lat": 51.9244, "lon": 4.4777,  "name": "Rotterdam",           "country": "Netherlands",     "type": "port"},
    "ANR":    {"lat": 51.2194, "lon": 4.4025,  "name": "Antwerp",             "country": "Belgium",         "type": "port"},
    "HAM":    {"lat": 53.5511, "lon": 9.9937,  "name": "Hamburg",             "country": "Germany",         "type": "port"},
    "BRE":    {"lat": 53.5410, "lon": 8.5780,  "name": "Bremerhaven",         "country": "Germany",         "type": "port"},
    "LEH":    {"lat": 49.4957, "lon": 0.1073,  "name": "Le Havre",            "country": "France",          "type": "port"},
    "MRS":    {"lat": 43.2965, "lon": 5.3698,  "name": "Marseille",           "country": "France",          "type": "port"},
    "VLC":    {"lat": 39.4595, "lon": -0.3123, "name": "Valencia",            "country": "Spain",           "type": "port"},
    "BCN":    {"lat": 41.3455, "lon": 2.1684,  "name": "Barcelona",           "country": "Spain",           "type": "port"},
    "GOA":    {"lat": 44.4056, "lon": 8.9463,  "name": "Genoa",               "country": "Italy",           "type": "port"},
    "TRS":    {"lat": 45.6495, "lon": 13.7768, "name": "Trieste",             "country": "Italy",           "type": "port"},
    "ALG":    {"lat": 36.1260, "lon": -5.4470, "name": "Algeciras",           "country": "Spain",           "type": "port"},
    "FEL":    {"lat": 51.9580, "lon": 1.3570,  "name": "Felixstowe",          "country": "United Kingdom",  "type": "port"},
    "SOU":    {"lat": 50.9097, "lon": -1.4044, "name": "Southampton",         "country": "United Kingdom",  "type": "port"},
    "PIR":    {"lat": 37.9420, "lon": 23.6469, "name": "Piraeus",             "country": "Greece",          "type": "port"},
    "GDN":    {"lat": 54.3520, "lon": 18.6466, "name": "Gdansk",              "country": "Poland",          "type": "port"},
    "KOP":    {"lat": 45.5400, "lon": 13.7300, "name": "Koper",               "country": "Slovenia",        "type": "port"},
    "CND":    {"lat": 44.1765, "lon": 28.6550, "name": "Constanta",           "country": "Romania",         "type": "port"},
    # === 内陆物流枢纽 / 空港 (保留) ===
    "FRA":    {"lat": 50.0379, "lon": 8.5622,  "name": "Frankfurt",           "country": "Germany",         "type": "airport"},
    "CDG":    {"lat": 49.0097, "lon": 2.5479,  "name": "Paris CDG",           "country": "France",          "type": "airport"},
    "AMS":    {"lat": 52.3086, "lon": 4.7639,  "name": "Amsterdam Schiphol",  "country": "Netherlands",     "type": "airport"},
    "LHR":    {"lat": 51.4700, "lon": -0.4543, "name": "London Heathrow",     "country": "United Kingdom",  "type": "airport"},
    "MUC":    {"lat": 48.3538, "lon": 11.7861, "name": "Munich",              "country": "Germany",         "type": "airport"},
    "DUI":    {"lat": 51.4344, "lon": 6.7624,  "name": "Duisburg",            "country": "Germany",         "type": "inland_port"},
    "BAS":    {"lat": 47.5596, "lon": 7.5886,  "name": "Basel",               "country": "Switzerland",     "type": "inland_port"},
    "VIE":    {"lat": 48.2082, "lon": 16.3738, "name": "Vienna",              "country": "Austria",         "type": "city"},
    "MIL":    {"lat": 45.4642, "lon": 9.1900,  "name": "Milan",               "country": "Italy",           "type": "city"},
    "LYS":    {"lat": 45.7640, "lon": 4.8357,  "name": "Lyon",                "country": "France",          "type": "city"},
    "STR":    {"lat": 48.7758, "lon": 9.1829,  "name": "Stuttgart",           "country": "Germany",         "type": "city"},
    "PRG":    {"lat": 50.0755, "lon": 14.4378, "name": "Prague",              "country": "Czech Republic",  "type": "city"},
    "BUD":    {"lat": 47.4979, "lon": 19.0402, "name": "Budapest",            "country": "Hungary",         "type": "city"},
    "WAR":    {"lat": 52.2297, "lon": 21.0122, "name": "Warsaw",              "country": "Poland",          "type": "city"},
    "ZAG":    {"lat": 45.8150, "lon": 15.9819, "name": "Zagreb",              "country": "Croatia",         "type": "city"},
    # === 终端/经停 (保留) ===
    "BE2030": {"lat": 51.2194, "lon": 4.4025, "name": "Antwerp (BE2030)",     "country": "Belgium",         "type": "terminal"},
    "FR95500":{"lat": 49.0000, "lon": 2.3000, "name": "Paris Area (FR95500)", "country": "France",           "type": "terminal"},

    # ========== 新增：欧洲各国首都 ==========
    "LIS":    {"lat": 38.7223, "lon": -9.1393, "name": "Lisbon",              "country": "Portugal",        "type": "city"},
    "MAD":    {"lat": 40.4168, "lon": -3.7038, "name": "Madrid",              "country": "Spain",           "type": "city"},
    "BER":    {"lat": 52.5200, "lon": 13.4050, "name": "Berlin",              "country": "Germany",         "type": "city"},
    "ROM":    {"lat": 41.9028, "lon": 12.4964, "name": "Rome",                "country": "Italy",           "type": "city"},
    "BRU":    {"lat": 50.8503, "lon": 4.3517,  "name": "Brussels",            "country": "Belgium",         "type": "city"},
    "CPH":    {"lat": 55.6761, "lon": 12.5683, "name": "Copenhagen",          "country": "Denmark",         "type": "city"},
    "STO":    {"lat": 59.3293, "lon": 18.0686, "name": "Stockholm",           "country": "Sweden",          "type": "city"},
    "OSL":    {"lat": 59.9139, "lon": 10.7522, "name": "Oslo",                "country": "Norway",          "type": "city"},
    "HEL":    {"lat": 60.1699, "lon": 24.9384, "name": "Helsinki",            "country": "Finland",         "type": "city"},
    "DUB":    {"lat": 53.3498, "lon": -6.2603, "name": "Dublin",              "country": "Ireland",         "type": "city"},
    "LJU":    {"lat": 46.0569, "lon": 14.5058, "name": "Ljubljana",           "country": "Slovenia",        "type": "city"},
    "BTS":    {"lat": 48.1486, "lon": 17.1077, "name": "Bratislava",          "country": "Slovakia",        "type": "city"},
    "TLL":    {"lat": 59.4370, "lon": 24.7536, "name": "Tallinn",             "country": "Estonia",         "type": "city"},
    "RIX":    {"lat": 56.9496, "lon": 24.1052, "name": "Riga",                "country": "Latvia",          "type": "city"},
    "VNO":    {"lat": 54.6872, "lon": 25.2797, "name": "Vilnius",             "country": "Lithuania",       "type": "city"},
    "LUX":    {"lat": 49.6117, "lon": 6.1300,  "name": "Luxembourg",          "country": "Luxembourg",      "type": "city"},
    "SOF":    {"lat": 42.6977, "lon": 23.3219, "name": "Sofia",               "country": "Bulgaria",        "type": "city"},
    "BUC":    {"lat": 44.4268, "lon": 26.1025, "name": "Bucharest",           "country": "Romania",         "type": "city"},
    "BEG":    {"lat": 44.7866, "lon": 20.4489, "name": "Belgrade",            "country": "Serbia",          "type": "city"},
    "TIR":    {"lat": 41.3275, "lon": 19.8187, "name": "Tirana",              "country": "Albania",         "type": "city"},
    "SKP":    {"lat": 41.9973, "lon": 21.4280, "name": "Skopje",              "country": "North Macedonia", "type": "city"},
    "POD":    {"lat": 42.4304, "lon": 19.2594, "name": "Podgorica",           "country": "Montenegro",      "type": "city"},
    "KIV":    {"lat": 46.9750, "lon": 28.8550, "name": "Chisinau",            "country": "Moldova",         "type": "city"},
    "KBP":    {"lat": 50.4501, "lon": 30.5234, "name": "Kyiv",                "country": "Ukraine",         "type": "city"},
    "BRN":    {"lat": 46.9480, "lon": 7.4474,  "name": "Bern",                "country": "Switzerland",     "type": "city"},
    "ATH":    {"lat": 37.9838, "lon": 23.7275, "name": "Athens",              "country": "Greece",          "type": "city"},

    # ========== 新增：重要海港 ==========
    "GOT":    {"lat": 57.7089, "lon": 11.9746, "name": "Gothenburg",          "country": "Sweden",          "type": "port"},
    "BIO":    {"lat": 43.2630, "lon": -2.9350, "name": "Bilbao",              "country": "Spain",           "type": "port"},
    "VCE":    {"lat": 45.4408, "lon": 12.3155, "name": "Venice",              "country": "Italy",           "type": "port"},
    "NAP":    {"lat": 40.8518, "lon": 14.2681, "name": "Naples",              "country": "Italy",           "type": "port"},
    "ODS":    {"lat": 46.4871, "lon": 30.7380, "name": "Odessa",              "country": "Ukraine",         "type": "port"},
    "KLJ":    {"lat": 55.7033, "lon": 21.1443, "name": "Klaipeda",            "country": "Lithuania",       "type": "port"},
    "DKK":    {"lat": 51.0500, "lon": 2.3667,  "name": "Dunkirk",             "country": "France",          "type": "port"},
    "ZEE":    {"lat": 51.3310, "lon": 3.2000,  "name": "Zeebrugge",           "country": "Belgium",         "type": "port"},
    "BRI":    {"lat": 41.1259, "lon": 16.8667, "name": "Bari",                "country": "Italy",           "type": "port"},
    "DRS":    {"lat": 41.3246, "lon": 19.4565, "name": "Durres",              "country": "Albania",         "type": "port"},
    "VAR":    {"lat": 43.2141, "lon": 27.9147, "name": "Varna",               "country": "Bulgaria",        "type": "port"},
    "LED":    {"lat": 59.9311, "lon": 30.3609, "name": "St Petersburg",       "country": "Russia",          "type": "port"},
    "LIV":    {"lat": 53.4084, "lon": -2.9916, "name": "Liverpool",           "country": "United Kingdom",  "type": "port"},

    # ========== 新增：内陆经济枢纽 ==========
    "CGN":    {"lat": 50.9375, "lon": 6.9603,  "name": "Cologne",             "country": "Germany",         "type": "city"},
    "DUS":    {"lat": 51.2277, "lon": 6.7735,  "name": "Dusseldorf",          "country": "Germany",         "type": "city"},
    "HAJ":    {"lat": 52.3759, "lon": 9.7320,  "name": "Hannover",            "country": "Germany",         "type": "city"},
    "LEJ":    {"lat": 51.3397, "lon": 12.3731, "name": "Leipzig",             "country": "Germany",         "type": "city"},
    "NUE":    {"lat": 49.4521, "lon": 11.0767, "name": "Nuremberg",           "country": "Germany",         "type": "city"},
    "TRN":    {"lat": 45.0703, "lon": 7.6869,  "name": "Turin",               "country": "Italy",           "type": "city"},
    "BLQ":    {"lat": 44.4949, "lon": 11.3426, "name": "Bologna",             "country": "Italy",           "type": "city"},
    "FLR":    {"lat": 43.7696, "lon": 11.2558, "name": "Florence",            "country": "Italy",           "type": "city"},
    "LIL":    {"lat": 50.6292, "lon": 3.0573,  "name": "Lille",               "country": "France",          "type": "city"},
    "BOD":    {"lat": 44.8378, "lon": -0.5792, "name": "Bordeaux",            "country": "France",          "type": "city"},
    "TLS":    {"lat": 43.6047, "lon": 1.4442,  "name": "Toulouse",            "country": "France",          "type": "city"},
    "NTE":    {"lat": 47.2184, "lon": -1.5536, "name": "Nantes",              "country": "France",          "type": "city"},
    "SXB":    {"lat": 48.5734, "lon": 7.7521,  "name": "Strasbourg",          "country": "France",          "type": "city"},
    "KRK":    {"lat": 50.0647, "lon": 19.9450, "name": "Krakow",              "country": "Poland",          "type": "city"},
    "WRO":    {"lat": 51.1079, "lon": 17.0385, "name": "Wroclaw",             "country": "Poland",          "type": "city"},
    "OPO":    {"lat": 41.1579, "lon": -8.6291, "name": "Porto",               "country": "Portugal",        "type": "city"},
    "BRQ":    {"lat": 49.1951, "lon": 16.6068, "name": "Brno",                "country": "Czech Republic",  "type": "city"},
    "GRZ":    {"lat": 47.0707, "lon": 15.4395, "name": "Graz",                "country": "Austria",         "type": "city"},
    "LNZ":    {"lat": 48.3069, "lon": 14.2858, "name": "Linz",                "country": "Austria",         "type": "city"},
    "SZG":    {"lat": 47.8095, "lon": 13.0550, "name": "Salzburg",            "country": "Austria",         "type": "city"},
    "CLJ":    {"lat": 46.7712, "lon": 23.6236, "name": "Cluj-Napoca",         "country": "Romania",         "type": "city"},
    "TMS":    {"lat": 45.7489, "lon": 21.2087, "name": "Timisoara",           "country": "Romania",         "type": "city"},
    "PDV":    {"lat": 42.1354, "lon": 24.7453, "name": "Plovdiv",             "country": "Bulgaria",        "type": "city"},
    "BOJ":    {"lat": 42.5048, "lon": 27.4626, "name": "Burgas",              "country": "Bulgaria",        "type": "port"},
    "KSC":    {"lat": 49.009, "lon": 8.404, "name": "Karlsruhe", "country": "Germany", "type": "inland_port"},
    "MHG":    {"lat": 49.487, "lon": 8.466, "name": "Mannheim", "country": "Germany", "type": "inland_port"},
    "DRE":    {"lat": 51.0504, "lon": 13.7373, "name": "Dresden", "country": "Germany", "type": "city"},
    "FMO":    {"lat": 51.9607, "lon": 7.6261, "name": "Münster", "country": "Germany", "type": "city"},
    "DIJ":    {"lat": 47.322, "lon": 5.0415, "name": "Dijon", "country": "France", "type": "city"},
    "RHE":    {"lat": 49.2583, "lon": 4.0317, "name": "Reims", "country": "France", "type": "city"},
    "MPL":    {"lat": 43.611, "lon": 3.8772, "name": "Montpellier", "country": "France", "type": "city"},
    "URO":    {"lat": 49.4432, "lon": 1.0993, "name": "Rouen", "country": "France", "type": "city"},
    "VRN":    {"lat": 45.4384, "lon": 10.9933, "name": "Verona", "country": "Italy", "type": "city"},
    "PAD":    {"lat": 45.4064, "lon": 11.8768, "name": "Padova", "country": "Italy", "type": "city"},
    "PMO":    {"lat": 38.1157, "lon": 13.3615, "name": "Palermo", "country": "Italy", "type": "city"},
    "CTA":    {"lat": 37.5022, "lon": 15.0888, "name": "Catania", "country": "Italy", "type": "city"},
    "ZAZ":    {"lat": 41.6488, "lon": -0.8891, "name": "Zaragoza", "country": "Spain", "type": "city"},
    "SVQ":    {"lat": 37.3891, "lon": -5.9845, "name": "Seville", "country": "Spain", "type": "city"},
    "POZ":    {"lat": 52.4064, "lon": 16.9252, "name": "Poznan", "country": "Poland", "type": "city"},
    "LCJ":    {"lat": 51.7592, "lon": 19.456, "name": "Lodz", "country": "Poland", "type": "city"},
    "KTW":    {"lat": 50.2649, "lon": 19.0238, "name": "Katowice", "country": "Poland", "type": "city"},
    "BHX":    {"lat": 52.4862, "lon": -1.8904, "name": "Birmingham", "country": "United Kingdom", "type": "city"},
    "MAN":    {"lat": 53.4808, "lon": -2.2426, "name": "Manchester", "country": "United Kingdom", "type": "city"},
    "ZRH":    {"lat": 47.3769, "lon": 8.5417, "name": "Zurich", "country": "Switzerland", "type": "city"},
    "GVA":    {"lat": 46.2044, "lon": 6.1432, "name": "Geneva", "country": "Switzerland", "type": "city"},
    "INN":    {"lat": 47.2692, "lon": 11.4041, "name": "Innsbruck", "country": "Austria", "type": "city"},
    "OSR":    {"lat": 49.8209, "lon": 18.2625, "name": "Ostrava", "country": "Czech Republic", "type": "city"},
    "NVS":    {"lat": 45.2671, "lon": 19.8335, "name": "Novi Sad", "country": "Serbia", "type": "city"},
    "SKG":    {"lat": 40.6401, "lon": 22.9444, "name": "Thessaloniki", "country": "Greece", "type": "city"},
    "LGG":    {"lat": 50.6333, "lon": 5.5667, "name": "Liege", "country": "Belgium", "type": "city"},
}

OSRM_BASE = "https://router.project-osrm.org/route/v1/driving"
OSRM_TIMEOUT = 15


def _get_db_session():
    from database import get_session
    return get_session()


def _ensure_node_in_db(code):
    """确保节点在 route_nodes 表中存在，若不存在则用种子/地理编码创建"""
    from database import RouteNode
    code = code.strip().upper()
    session = _get_db_session()
    try:
        node = session.query(RouteNode).filter_by(code=code).first()
        if node:
            return node.lat, node.lon, node.display_name
        if code in EUROPEAN_HUBS:
            h = EUROPEAN_HUBS[code]
            node = RouteNode(
                code=code, lat=h["lat"], lon=h["lon"],
                display_name=h["name"], country=h.get("country", ""),
                node_type=h.get("type", "city"),
                created_at=datetime.utcnow(), updated_at=datetime.utcnow()
            )
            session.add(node)
            session.commit()
            return h["lat"], h["lon"], h["name"]
        lat, lon, name = _geocode_code(code)
        if lat is not None:
            node = RouteNode(
                code=code, lat=lat, lon=lon,
                display_name=name, country="",
                node_type="terminal",
                created_at=datetime.utcnow(), updated_at=datetime.utcnow()
            )
            session.add(node)
            session.commit()
            return lat, lon, name
        return None, None, None
    finally:
        session.close()


def _geocode_code(code):
    """通过 Nominatim 地理编码查询地点坐标"""
    try:
        from geopy.geocoders import Nominatim
        geolocator = Nominatim(user_agent="QuotationSystem/1.0")
        time.sleep(1.1)
        location = geolocator.geocode(code)
        if location:
            return location.latitude, location.longitude, location.address
        location = geolocator.geocode(f"{code}, Europe")
        if location:
            return location.latitude, location.longitude, location.address
    except Exception as e:
        logger.warning(f"Geocode failed for {code}: {e}")
    return None, None, None


def _query_edge(from_code, to_code):
    """查询 route_edges 表，查找缓存的路段距离"""
    from database import RouteEdge
    session = _get_db_session()
    try:
        edge = (
            session.query(RouteEdge)
            .filter(
                ((RouteEdge.from_code == from_code) & (RouteEdge.to_code == to_code)) |
                ((RouteEdge.from_code == to_code) & (RouteEdge.to_code == from_code))
            )
            .order_by(RouteEdge.hit_count.desc())
            .first()
        )
        if edge:
            edge.hit_count = (edge.hit_count or 0) + 1
            session.commit()
            return edge.distance_km, edge.duration_min, edge.method
        return None, None, None
    finally:
        session.close()


def _store_edge(from_code, to_code, distance_km, duration_min=None, method="osrm", source="OSRM public API"):
    """存入路段距离到 route_edges 表"""
    from database import RouteEdge
    session = _get_db_session()
    try:
        existing = (
            session.query(RouteEdge)
            .filter(
                ((RouteEdge.from_code == from_code) & (RouteEdge.to_code == to_code)) |
                ((RouteEdge.from_code == to_code) & (RouteEdge.to_code == from_code))
            )
            .first()
        )
        if existing:
            existing.distance_km = distance_km
            existing.duration_min = duration_min
            existing.hit_count = (existing.hit_count or 0) + 1
            existing.updated_at = datetime.utcnow()
        else:
            edge = RouteEdge(
                from_code=from_code, to_code=to_code,
                distance_km=distance_km, duration_min=duration_min,
                method=method, source=source,
                hit_count=1,
                created_at=datetime.utcnow(), updated_at=datetime.utcnow()
            )
            session.add(edge)
        session.commit()
    except Exception as e:
        session.rollback()
        logger.warning(f"Store edge failed {from_code}->{to_code}: {e}")
    finally:
        session.close()


def _osrm_distance(lat1, lon1, lat2, lon2):
    """调用 OSRM public API 获取两点间实际行车距离"""
    try:
        url = f"{OSRM_BASE}/{lon1},{lat1};{lon2},{lat2}"
        resp = requests.get(url, params={"overview": "false"}, timeout=OSRM_TIMEOUT)
        if resp.status_code != 200:
            logger.warning(f"OSRM returned {resp.status_code}")
            return None, None
        data = resp.json()
        if "routes" not in data or not data["routes"]:
            return None, None
        route = data["routes"][0]
        distance_km = route["distance"] / 1000.0
        duration_min = route["duration"] / 60.0
        return round(distance_km, 1), round(duration_min, 1)
    except requests.exceptions.Timeout:
        logger.warning("OSRM request timed out")
        return None, None
    except Exception as e:
        logger.warning(f"OSRM error: {e}")
        return None, None


def _get_segment_distance(from_code, to_code):
    """
    获取两点间行车距离
    优先 DB 缓存 -> OSRM 实算 -> geodesic 回退
    """
    if from_code == to_code:
        return 0.0, 0.0, "zero"
    from_code = from_code.upper()
    to_code = to_code.upper()

    # 1) 查 DB 缓存
    dist, dur, method = _query_edge(from_code, to_code)
    if dist is not None:
        return dist, dur, method

    # 2) 确保节点坐标
    lat1, lon1, name1 = _ensure_node_in_db(from_code)
    lat2, lon2, name2 = _ensure_node_in_db(to_code)
    if lat1 is None or lat2 is None:
        logger.warning(f"Cannot get coords for {from_code}/{to_code}, fallback geodesic")
        return _geodesic_fallback(from_code, to_code, lat1, lat2, lon1, lon2)

    # 3) OSRM 实算
    dist_km, dur_min = _osrm_distance(lat1, lon1, lat2, lon2)
    if dist_km is not None and dist_km > 0:
        _store_edge(from_code, to_code, dist_km, dur_min, method="osrm", source="OSRM public API")
        return dist_km, dur_min, "osrm"

    # 4) 回退
    logger.warning(f"OSRM failed for {from_code}->{to_code}, using geodesic fallback")
    dist_fb = _geodesic_fallback(from_code, to_code, lat1, lat2, lon1, lon2)
    _store_edge(from_code, to_code, dist_fb[0], method="geodesic_fallback")
    return dist_fb


def _geodesic_fallback(from_code, to_code, lat1, lat2, lon1, lon2):
    """回退：geodesic 直线距离 * 1.35 系数"""
    try:
        from geopy.distance import geodesic
        if lat1 is not None and lat2 is not None:
            d = geodesic((lat1, lon1), (lat2, lon2)).kilometers * 1.35
            return round(d, 1), None, "geodesic*1.35"
    except Exception:
        pass
    return 200.0, None, "estimated"


def parse_route(route_str):
    """解析路线字符串，返回标准化结果字典"""
    if not route_str or not route_str.strip():
        return {"error": "路线代码为空"}
    route_str = route_str.strip()
    normalized = re.sub(r'\s*->\s*', '--', route_str)
    normalized = re.sub(r'\s*>\s*', '--', normalized)
    normalized = re.sub(r'\s*-\s*', '--', normalized)
    normalized = re.sub(r'--+', '--', normalized)
    parts = [p.strip() for p in normalized.split('--') if p.strip()]
    if len(parts) < 2:
        return {"error": f"路线格式无效: {route_str}"}
    route_code = '--'.join(parts)
    codes_upper = [p.upper() for p in parts]

    from database import RouteNode
    place_names = []
    for code in codes_upper:
        session = _get_db_session()
        try:
            node = session.query(RouteNode).filter_by(code=code).first()
            if node:
                place_names.append(node.display_name)
            elif code in EUROPEAN_HUBS:
                place_names.append(EUROPEAN_HUBS[code]["name"])
            else:
                place_names.append(code)
        except Exception:
            place_names.append(code)
        finally:
            session.close()

    segments = []
    total_distance = 0.0
    total_duration = 0.0
    methods_used = set()
    has_error = False
    for i in range(len(codes_upper) - 1):
        a, b = codes_upper[i], codes_upper[i + 1]
        dist, dur, method = _get_segment_distance(a, b)
        if dist is None:
            segments.append({"from": a, "to": b, "error": f"无法计算 {a}->{b}"})
            has_error = True
            continue
        segments.append({"from": a, "to": b, "distance_km": dist, "duration_min": dur, "method": method})
        total_distance += dist
        if dur:
            total_duration += dur
        methods_used.add(method)

    total_method = "osrm" if "osrm" in methods_used else ("estimated" if "geodesic" in (methods_used | {"x"}) else ", ".join(methods_used) if methods_used else "unknown")
    result = {
        "route_code": route_code,
        "total_distance_km": round(total_distance, 1),
        "distance_method": total_method,
        "duration_min": round(total_duration, 1) if total_duration > 0 else None,
        "points": codes_upper,
        "place_names": place_names,
        "segments": segments,
    }
    if has_error:
        result["warning"] = "部分路段计算失败"
    return result


def estimate_distance_only(route_str):
    """仅计算距离"""
    result = parse_route(route_str)
    if "error" in result:
        return None, result["error"]
    return result.get("total_distance_km"), result.get("distance_method", "")


def build_route_graph():
    """从 DB 中所有 route_edges 构建 NetworkX 图"""
    try:
        import networkx as nx
    except ImportError:
        logger.warning("networkx not installed")
        return None
    from database import RouteEdge, RouteNode
    G = nx.Graph()
    session = _get_db_session()
    try:
        nodes = session.query(RouteNode).all()
        for n in nodes:
            G.add_node(n.code, lat=n.lat, lon=n.lon, name=n.display_name, type=n.node_type)
        edges = session.query(RouteEdge).all()
        for e in edges:
            G.add_edge(e.from_code, e.to_code, distance=e.distance_km, duration=e.duration_min, method=e.method)
        return G
    finally:
        session.close()


def shortest_path_distance(from_code, to_code):
    """使用 NetworkX 查找图中最短路径"""
    import networkx as nx
    G = build_route_graph()
    if G is None:
        return None, None, "networkx not available"
    try:
        path = nx.shortest_path(G, source=from_code.upper(), target=to_code.upper(), weight="distance")
        total_dist = sum(G[path[i]][path[i+1]]["distance"] for i in range(len(path)-1))
        return round(total_dist, 1), path, "graph_shortest_path"
    except (nx.NetworkXNoPath, nx.NodeNotFound) as e:
        return None, None, str(e)


def seed_european_hubs():
    """将欧洲枢纽种子数据写入 route_nodes 表"""
    from database import RouteNode
    session = _get_db_session()
    try:
        count = 0
        for code, info in EUROPEAN_HUBS.items():
            existing = session.query(RouteNode).filter_by(code=code).first()
            if not existing:
                node = RouteNode(
                    code=code, lat=info["lat"], lon=info["lon"],
                    display_name=info["name"], country=info.get("country", ""),
                    node_type=info.get("type", "city"),
                    created_at=datetime.utcnow(), updated_at=datetime.utcnow()
                )
                session.add(node)
                count += 1
        if count:
            session.commit()
            logger.info(f"Seeded {count} European hubs into route_nodes")
        return count
    except Exception as e:
        session.rollback()
        logger.error(f"Seeding failed: {e}")
        return 0
    finally:
        session.close()


try:
    seed_european_hubs()
except Exception:
    pass
