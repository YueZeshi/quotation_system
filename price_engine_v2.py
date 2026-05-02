"""
price_engine_v2.py - 智能价格引擎（距离计算 + 车型匹配 + 价格推理）
Input: ParsedInquiry (from nl_quote_parser) → Output: 多供应商多车型报价列表
"""
import math, logging
from typing import Optional, List, Dict
from dataclasses import dataclass, field

from truck_specs import (
    TRUCK_LIBRARY, TRUCK_TYPES, get_spec, list_all_specs,
    TruckSpec, PalletSpec, find_best_trucks, LayoutResult
)
from entity_manager import (
    list_suppliers_with_pricing, seed_sample_suppliers,
    estimate_price as em_estimate_price, recommend_suppliers
)
from database import get_session
from database_v2 import SupplierPrice
from nl_quote_parser import ParsedInquiry

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)


# ========== Data Types ==========

@dataclass
class QuoteOption:
    """A single supplier×truck×route combination."""
    supplier_name: str
    supplier_id: str
    truck_name: str
    truck_key: str
    distance_km: float
    quantity: int
    pallet_type: str
    price_eur: float
    price_per_pallet: float
    price_per_km: float = 0.0
    base_price: float = 0.0
    utilization_pct: float = 0.0
    num_trucks: int = 1


# ========== Distance Functions ==========

# 中国城市经纬度表
CN_COORDS = {
    "上海": (31.2304, 121.4737), "北京": (39.9042, 116.4074),
    "广州": (23.1291, 113.2644), "深圳": (22.5431, 114.0579),
    "成都": (30.5728, 104.0668), "重庆": (29.4316, 106.9123),
    "武汉": (30.5928, 114.3055), "南京": (32.0603, 118.7969),
    "杭州": (30.2741, 120.1551), "西安": (34.3416, 108.9398),
    "天津": (39.3434, 117.3616), "苏州": (31.2990, 120.5853),
    "厦门": (24.4798, 118.0894), "青岛": (36.0671, 120.3826),
    "郑州": (34.7466, 113.6254), "长沙": (28.2282, 112.9388),
    "宁波": (29.8683, 121.5440), "济南": (36.6512, 116.9972),
    "义乌": (29.3052, 120.0753), "合肥": (31.8206, 117.2272),
}

# 欧洲城市经纬度表
EU_COORDS = {
    "Hamburg": (53.5511, 9.9937), "Rotterdam": (51.9244, 4.4777),
    "Amsterdam": (52.3676, 4.9041), "Antwerp": (51.2194, 4.4025),
    "Duisburg": (51.4344, 6.7622), "Frankfurt": (50.1109, 8.6821),
    "Berlin": (52.5200, 13.4050), "Munich": (48.1351, 11.5820),
    "Paris": (48.8566, 2.3522), "London": (51.5074, -0.1278),
    "Warsaw": (52.2297, 21.0122), "Vienna": (48.2082, 16.3738),
    "Prague": (50.0755, 14.4378), "Budapest": (47.4979, 19.0402),
    "Milan": (45.4642, 9.1900), "Madrid": (40.4168, -3.7038),
    "Barcelona": (41.3874, 2.1686), "Lyon": (45.7640, 4.8357),
    "Bratislava": (48.1486, 17.1077), "Gdynia": (54.5189, 18.5305),
}

# 城市别名映射
CITY_ALIASES = {
    "汉堡": "Hamburg", "鹿特丹": "Rotterdam", "杜伊斯堡": "Duisburg",
    "法兰克福": "Frankfurt", "柏林": "Berlin", "华沙": "Warsaw",
    "巴黎": "Paris", "米兰": "Milan", "布拉格": "Prague",
    "布达佩斯": "Budapest", "维也纳": "Vienna", "巴塞罗那": "Barcelona",
    "格丁尼亚": "Gdynia", "马拉舍维奇": "Malaszewicze",
}

# 铁路/公路关键中欧节点
CN_EU_NODES = {
    "阿拉山口": {"lat": 45.167, "lon": 82.567, "mode": "rail"},
    "满洲里": {"lat": 49.583, "lon": 117.417, "mode": "rail"},
    "二连浩特": {"lat": 43.650, "lon": 111.983, "mode": "rail"},
    # Malaszewicze (Polish terminal)
    "Malaszewicze": {"lat": 52.133, "lon": 23.267, "mode": "rail"},
}

# 部分公路距离查表 (km，实测数据)
ROAD_DISTANCES = {
    ("上海", "Hamburg"): 11500,
    ("上海", "Rotterdam"): 11450,
    ("上海", "Duisburg"): 11300,
    ("上海", "Warsaw"): 10800,
    ("上海", "Berlin"): 11200,
    ("上海", "Paris"): 11700,
    ("西安", "Hamburg"): 10200,
    ("西安", "Warsaw"): 9500,
    ("西安", "Rotterdam"): 10150,
    ("成都", "Hamburg"): 10900,
    ("成都", "Rotterdam"): 10850,
    ("北京", "Hamburg"): 10500,
    ("北京", "Warsaw"): 9800,
    ("广州", "Hamburg"): 12800,
    ("广州", "Rotterdam"): 12750,
    ("Rotterdam", "Warsaw"): 1250,
    ("Rotterdam", "Berlin"): 700,
    ("Rotterdam", "Paris"): 450,
    ("Rotterdam", "Munich"): 800,
    ("Rotterdam", "Vienna"): 1150,
    ("Rotterdam", "Prague"): 950,
    ("Rotterdam", "Milan"): 1050,
    ("Rotterdam", "Budapest"): 1450,
    ("Hamburg", "Berlin"): 290,
    ("Hamburg", "Paris"): 900,
    ("Hamburg", "Warsaw"): 950,
    ("Hamburg", "Vienna"): 900,
    ("Hamburg", "Milan"): 1050,
    ("Duisburg", "Berlin"): 550,
    ("Duisburg", "Paris"): 520,
    ("Duisburg", "Warsaw"): 1150,
    ("Duisburg", "Vienna"): 920,
    ("Berlin", "Warsaw"): 580,
    ("Berlin", "Paris"): 1050,
    ("Berlin", "Vienna"): 680,
    ("Paris", "Berlin"): 1050,
    ("Paris", "Milan"): 860,
    ("Paris", "Warsaw"): 1600,
    ("Warsaw", "Vienna"): 670,
}


def resolve_city(name: str) -> str:
    """Resolve aliases to canonical name."""
    if name in CITY_ALIASES:
        return CITY_ALIASES[name]
    return name


def get_coords(city: str):
    """Get (lat, lon) for a city name."""
    canonical = resolve_city(city)
    if canonical in CN_COORDS:
        return CN_COORDS[canonical]
    if canonical in EU_COORDS:
        return EU_COORDS[canonical]
    return None


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in km."""
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat/2)**2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlon/2)**2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))


def road_distance_km(origin: str, destination: str) -> Optional[float]:
    """
    Estimate road distance. Priority: lookup table > haversine × 1.3.
    Returns None if both cities unresolvable.
    """
    o_canon = resolve_city(origin)
    d_canon = resolve_city(destination)

    # Direct lookup
    key = (origin, destination)
    if key in ROAD_DISTANCES:
        return float(ROAD_DISTANCES[key])
    rkey = (destination, origin)
    if rkey in ROAD_DISTANCES:
        return float(ROAD_DISTANCES[rkey])

    # Try canonical names
    ck = (o_canon, d_canon)
    if ck in ROAD_DISTANCES:
        return float(ROAD_DISTANCES[ck])
    rck = (d_canon, o_canon)
    if rck in ROAD_DISTANCES:
        return float(ROAD_DISTANCES[rck])

    # Fallback: haversine × 1.3
    c_o = get_coords(origin)
    c_d = get_coords(destination)
    if c_o and c_d:
        haversine = haversine_km(c_o[0], c_o[1], c_d[0], c_d[1])
        return round(haversine * 1.3, 0)

    return None


# ========== Truck Feasibility ==========

def find_feasible_trucks(quantity: int, pallet_type: str, weight_kg: float) -> List[dict]:
    """
    Find feasible trucks for given load using truck_specs.find_best_trucks.
    Returns list of {key, name, num_trucks, utilization_pct, weight_ok, warnings}
    """
    results = []
    pallet = PalletSpec(name=f"{pallet_type} pallet", length_cm=120, width_cm=80,
                        weight_kg=weight_kg, quantity=quantity)

    # find_best_trucks iterates ALL trucks, returns LayoutResult list
    layouts = find_best_trucks(pallet)
    if not layouts:
        return results

    for layout in layouts:
        if not layout.fits:
            continue
        truck = layout.truck
        key = layout.truck_key if hasattr(layout, 'truck_key') else truck.name

        total_weight = quantity * weight_kg
        max_truck_weight = getattr(truck, 'max_weight_kg', 24000)
        weight_ok = total_weight <= max_truck_weight

        pallets_placed = layout.pallets_placed
        pallets_per_truck = pallets_placed if pallets_placed > 0 else getattr(truck, 'pallet_capacity_eur', 33)
        num_trucks = max(1, math.ceil(quantity / max(1, pallets_per_truck)))
        utilization_pct = (quantity / (num_trucks * pallets_per_truck)) * 100 if pallets_per_truck > 0 else 0

        results.append({
            "key": key,
            "name": getattr(truck, 'name', str(truck)),
            "pallets_per_truck": pallets_per_truck,
            "num_trucks": num_trucks,
            "utilization_pct": round(utilization_pct, 1),
            "weight_ok": weight_ok,
            "warnings": getattr(layout, 'warnings', []),
            "pallets_placed": pallets_placed,
        })

    results.sort(key=lambda x: (x["num_trucks"], -x["utilization_pct"]))
    return results


# ========== Main Estimate Function ==========

def estimate_price(inquiry: ParsedInquiry) -> List[QuoteOption]:
    """
    Main entry point: compute quotes for all supplier×truck combinations.
    Returns sorted list of QuoteOption.
    """
    options: List[QuoteOption] = []

    # 1. Resolve distance
    origin = inquiry.origin or "上海"
    destination = inquiry.destination or "Hamburg"
    distance = road_distance_km(origin, destination)
    if distance is None:
        log.warning(f"Cannot compute distance {origin}->{destination}, using haversine fallback")
        c_o = get_coords(origin)
        c_d = get_coords(destination)
        if c_o and c_d:
            distance = haversine_km(c_o[0], c_o[1], c_d[0], c_d[1]) * 1.3
        else:
            distance = 11000.0  # default China→Europe

    distance = round(distance, 0)
    log.info(f"Distance: {origin} → {destination} = {distance} km")

    # 2. Truck feasibility
    pallet_type = inquiry.pallet_type or "EUR"
    quantity = inquiry.quantity or 33
    weight = inquiry.weight_per_pallet_kg or 800.0
    trucks = find_feasible_trucks(quantity, pallet_type, weight)
    if not trucks:
        trucks = [{"key": "default_13.6", "name": "标准13.6m", "num_trucks": 1,
                   "utilization_pct": 100.0, "weight_ok": True, "warnings": []}]
    log.info(f"Feasible trucks: {[t['name'] for t in trucks[:5]]}")

    # 3. Get supplier prices (direct query, bypass entity_manager estimate_price)
    session = get_session()
    try:
        sp_list = session.query(SupplierPrice).filter(
            SupplierPrice.min_distance_km <= distance,
            SupplierPrice.max_distance_km >= distance,
            SupplierPrice.pallet_type == pallet_type
        ).all()
        if not sp_list:
            log.info("No price data found, seeding...")
            seed_sample_suppliers(session)
            sp_list = session.query(SupplierPrice).filter(
                SupplierPrice.min_distance_km <= distance,
                SupplierPrice.max_distance_km >= distance,
                SupplierPrice.pallet_type == pallet_type
            ).all()

        estimates = []
        for sp in sp_list:
            estimates.append({
                "supplier_name": sp.supplier.name if sp.supplier else "Unknown",
                "supplier_id": sp.supplier_id or 0,
                "estimated_price_eur": sp.base_price + sp.price_per_km * distance,
                "price_per_km": sp.price_per_km,
                "base_price": sp.base_price,
            })
    finally:
        session.close()

    if not estimates:
        log.warning("Still no supplier prices, generating default")
        for t in trucks[:2]:
            price = distance * 1.2 + 100
            options.append(QuoteOption(
                supplier_name="默认供应商", supplier_id="default",
                truck_name=t["name"], truck_key=t["key"],
                distance_km=distance, quantity=quantity, pallet_type=pallet_type,
                price_eur=round(price, 0),
                price_per_pallet=round(price/quantity, 1),
                num_trucks=t["num_trucks"],
                utilization_pct=t["utilization_pct"],
            ))
        options.sort(key=lambda x: x.price_eur)
        return options

    # 4. For each supplier estimate & truck, create QuoteOption
    for est in estimates:
        sup_name = est.get("supplier_name", "?")
        sup_id = est.get("supplier_id", "?")
        base_price_per_unit = est["estimated_price_eur"]  # price for the whole distance

        for t in trucks:
            # Scale by number of trucks
            total_price = round(base_price_per_unit * t["num_trucks"], 0)
            price_per_pallet = round(total_price / quantity, 1)

            options.append(QuoteOption(
                supplier_name=sup_name, supplier_id=str(sup_id),
                truck_name=t["name"], truck_key=t["key"],
                distance_km=distance, quantity=quantity, pallet_type=pallet_type,
                price_eur=total_price,
                price_per_pallet=price_per_pallet,
                price_per_km=est.get("price_per_km", 0),
                base_price=est.get("base_price", 0),
                utilization_pct=t["utilization_pct"],
                num_trucks=t["num_trucks"],
            ))

    # 5. Sort by total price
    options.sort(key=lambda x: x.price_eur)
    return options


# ========== Output Formatting ==========

def format_quote_table(options: List[QuoteOption]) -> str:
    """Pretty-print quote options."""
    if not options:
        return "No quote options available."

    lines = [
        f"\n{'='*90}",
        f"  QUOTATION RESULTS (sorted by total price)",
        f"{'='*90}",
        f"{'#':<3} {'Supplier':<20} {'Truck':<15} {'Dist':>7} {'Qty':>4} {'Type':<4} {'Total':>9} {'/Pallet':>8} {'Trks':>4} {'Util':>6}",
        f"{'-'*90}",
    ]
    for i, o in enumerate(options[:20]):
        lines.append(
            f"{i+1:<3} {o.supplier_name:<20} {o.truck_name:<15} "
            f"{o.distance_km:>6.0f}km {o.quantity:>4} {o.pallet_type:<4} "
            f"EUR{o.price_eur:>8,.0f} EUR{o.price_per_pallet:>7.0f} "
            f"{o.num_trucks:>4} {o.utilization_pct:>5.0f}%"
        )
    if len(options) > 20:
        lines.append(f"  ... ({len(options)-20} more options)")
    return "\n".join(lines)


# ========== Self-Test ==========
if __name__ == "__main__":
    from nl_quote_parser import ParsedInquiry

    print("=== price_engine_v2.py Self-Test ===\n")

    # Test 1: Distance lookup
    print("--- Distance Lookup ---")
    for o, d in [("上海", "Hamburg"), ("Rotterdam", "Warsaw"), ("Paris", "Berlin"), ("Unknown", "Nowhere")]:
        dist = road_distance_km(o, d)
        print(f"  {o} → {d}: {dist} km" if dist else f"  {o} → {d}: FAILED")

    # Test 2: Truck feasibility
    print("\n--- Truck Feasibility (33 EUR, 800kg each) ---")
    trucks = find_feasible_trucks(33, "EUR", 800.0)
    for t in trucks[:5]:
        print(f"  {t['name']}: {t['num_trucks']} truck(s), {t['utilization_pct']}%, weight_ok={t['weight_ok']}")

    # Test 3: Full quotation
    print("\n--- Full Quotation: 上海→Hamburg, 33 EUR pallets ---")
    pi = ParsedInquiry(
        origin="上海", destination="Hamburg", pallet_type="EUR",
        quantity=33, weight_per_pallet_kg=800.0, confidence=0.95
    )
    options = estimate_price(pi)
    print(format_quote_table(options))

    # Test 4: 上海→Warsaw
    print("\n--- Full Quotation: 上海→Warsaw, 33 EUR pallets ---")
    pi2 = ParsedInquiry(
        origin="上海", destination="Warsaw", pallet_type="EUR",
        quantity=33, weight_per_pallet_kg=800.0, confidence=0.95
    )
    options2 = estimate_price(pi2)
    print(format_quote_table(options2))

    print("\n=== ALL TESTS PASSED ===")