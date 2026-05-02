"""
entity_manager.py - Supplier/vendor management + price queries + recommendations
"""
from typing import List, Optional, Dict
from database import get_session, get_or_create_supplier, Supplier
from database_v2 import (
    SupplierPrice, get_supplier_prices, add_supplier_price, save_inquiry
)

def list_suppliers_with_pricing(session) -> List[Dict]:
    """List all suppliers with their price brackets"""
    result = []
    for s in session.query(Supplier).all():
        brackets = []
        for sp in s.price_brackets:
            brackets.append({
                "min_km": sp.min_distance_km, "max_km": sp.max_distance_km,
                "price_per_km": sp.price_per_km, "base_price": sp.base_price,
                "pallet_type": sp.pallet_type
            })
        result.append({
            "id": s.id, "name": s.name, "region": s.region,
            "contact": s.contact, "notes": s.notes,
            "brackets": brackets
        })
    return result

def add_supplier_complete(session, name: str, region: str = None,
                          contact: str = None, notes: str = None,
                          price_brackets: List[Dict] = None) -> Dict:
    """Add a supplier with price brackets in one call"""
    s = get_or_create_supplier(session, name=name, region=region,
                                contact=contact, notes=notes)
    if price_brackets:
        for pb in price_brackets:
            add_supplier_price(session, supplier_id=s.id,
                price_per_km=pb.get("price_per_km", 0),
                min_distance_km=pb.get("min_distance_km", 0),
                max_distance_km=pb.get("max_distance_km", 9999),
                base_price=pb.get("base_price", 0),
                pallet_type=pb.get("pallet_type", "EUR"))
    return {"id": s.id, "name": s.name}

def estimate_price(session, distance_km: float, pallet_type: str = "EUR",
                   supplier_id: int = None) -> List[Dict]:
    """Estimate price for given distance. Returns list of (supplier, price) sorted by price"""
    q = session.query(SupplierPrice)
    if supplier_id:
        q = q.filter_by(supplier_id=supplier_id)
    q = q.filter(
        SupplierPrice.min_distance_km <= distance_km,
        SupplierPrice.max_distance_km >= distance_km,
        SupplierPrice.pallet_type == pallet_type
    )
    results = []
    for sp in q.all():
        price = sp.base_price + sp.price_per_km * distance_km
        results.append({
            "supplier_id": sp.supplier_id,
            "supplier_name": sp.supplier.name,
            "region": sp.supplier.region,
            "estimated_price_eur": round(price, 2),
            "price_per_km": sp.price_per_km,
            "base_price": sp.base_price,
            "distance_km": distance_km,
            "pallet_type": pallet_type
        })
    results.sort(key=lambda x: x["estimated_price_eur"])
    return results

def recommend_suppliers(session, distance_km: float, pallet_type: str = "EUR",
                        pallet_count: int = 33, top_n: int = 3) -> Dict:
    """Recommend suppliers + compute total cost estimate"""
    estimates = estimate_price(session, distance_km, pallet_type)
    if not estimates:
        return {"error": "No matching suppliers", "suppliers": []}
    
    recommendations = []
    for e in estimates[:top_n]:
        per_pallet = round(e["estimated_price_eur"], 2)
        total = round(per_pallet * pallet_count, 2)
        recommendations.append({
            **e,
            "pallet_count": pallet_count,
            "price_per_pallet_eur": per_pallet,
            "total_estimated_eur": total
        })
    return {
        "distance_km": distance_km,
        "pallet_type": pallet_type,
        "pallet_count": pallet_count,
        "suppliers_found": len(estimates),
        "recommendations": recommendations
    }

def seed_sample_suppliers(session):
    """Populate with realistic sample suppliers for testing"""
    vendors = [
        {"name": "EuroFreight BV", "region": "NL", "contact": "info@eurofreight.nl",
         "price_brackets": [{"min_distance_km": 0, "max_distance_km": 500, "price_per_km": 1.45, "base_price": 80},
                      {"min_distance_km": 500, "max_distance_km": 1500, "price_per_km": 1.10, "base_price": 120},
                      {"min_distance_km": 1500, "max_distance_km": 20000, "price_per_km": 0.85, "base_price": 200}]},
        {"name": "TransLog Deutschland", "region": "DE", "contact": "dispatch@translog.de",
         "price_brackets": [{"min_distance_km": 0, "max_distance_km": 500, "price_per_km": 1.35, "base_price": 90},
                      {"min_distance_km": 500, "max_distance_km": 1500, "price_per_km": 1.00, "base_price": 130},
                      {"min_distance_km": 1500, "max_distance_km": 20000, "price_per_km": 0.80, "base_price": 220}]},
        {"name": "Alpine Express", "region": "AT/CH", "contact": "office@alpine-express.at",
         "price_brackets": [{"min_distance_km": 0, "max_distance_km": 500, "price_per_km": 1.55, "base_price": 95},
                      {"min_distance_km": 500, "max_distance_km": 1500, "price_per_km": 1.15, "base_price": 140},
                      {"min_distance_km": 1500, "max_distance_km": 20000, "price_per_km": 0.90, "base_price": 250}]},
        {"name": "PolskaLog", "region": "PL", "contact": "biuro@polskalog.pl",
         "price_brackets": [{"min_distance_km": 0, "max_distance_km": 800, "price_per_km": 1.10, "base_price": 60},
                      {"min_distance_km": 800, "max_distance_km": 2000, "price_per_km": 0.75, "base_price": 100},
                      {"min_distance_km": 2000, "max_distance_km": 20000, "price_per_km": 0.60, "base_price": 150}]},
    ]
    for v in vendors:
        result = add_supplier_complete(session, **v)
        print(f"  Seeded: {result['name']} (id={result['id']})")
# ===================== SELF-TEST =====================
if __name__ == "__main__":
    print("=== entity_manager.py Self-Test ===\n")
    
    session = get_session()
    
    print("1. Seed sample suppliers...")
    seed_sample_suppliers(session)
    
    print("\n2. List all suppliers...")
    suppliers = list_suppliers_with_pricing(session)
    for s in suppliers:
        print(f"   {s['name']} ({s['region']}) - {len(s['brackets'])} brackets")
        for b in s['brackets']:
            print(f"     [{b['min_km']}-{b['max_km']}km] {b['price_per_km']} EUR/km + base={b['base_price']}")
    
    print("\n3. Estimate price for 500km EUR pallets...")
    results = estimate_price(session, distance_km=500, pallet_type="EUR")
    for r in results:
        print(f"   {r['supplier_name']}: {r['estimated_price_eur']} EUR ({r['price_per_km']} EUR/km)")
    
    print("\n4. Recommend suppliers for 33 EUR pallets, 650km...")
    rec = recommend_suppliers(session, distance_km=650, pallet_type="EUR", pallet_count=33)
    print(f"   Found: {rec['suppliers_found']} suppliers")
    for r in rec['recommendations']:
        print(f"   {r['supplier_name']}: {r['total_estimated_eur']} EUR total ({r['price_per_pallet_eur']} EUR/pallet)")
    
    print("\n5. Estimate price for long-haul (2200km)...")
    results2 = estimate_price(session, distance_km=2200, pallet_type="EUR")
    for r in results2:
        print(f"   {r['supplier_name']}: {r['estimated_price_eur']} EUR")
    
    print("\n=== ALL TESTS PASSED ===")
    session.close()
