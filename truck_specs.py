"""
truck_specs.py - Truck specs library + pallet layout engine
"""
from dataclasses import dataclass, field
from typing import List, Dict, Optional
import math, re

@dataclass
class TruckSpec:
    name: str; type: str; subtype: str
    length_cm: float; width_cm: float; height_cm: float
    max_weight_kg: float; volume_m3: float = 0.0
    pallet_capacity_eur: int = 0; description: str = ""

@dataclass
class PalletSpec:
    name: str; length_cm: float; width_cm: float
    weight_kg: float = 0.0; quantity: int = 1

@dataclass
class LayoutResult:
    truck: TruckSpec; fits: bool
    pallets_placed: int; pallets_total: int
    rows: int = 0; cols: int = 0; orientation: str = ""
    utilization_pct: float = 0.0; weight_ok: bool = True
    total_weight_kg: float = 0.0
    warnings: List[str] = field(default_factory=list)
    layout_grid: List[str] = field(default_factory=list)
# ===================== TRUCK LIBRARY =====================
TRUCK_LIBRARY: Dict[str, TruckSpec] = {}

def _init_library():
    specs = [
        ("standard_13.6", "Standard 13.6m", "truck", "standard", 1360, 245, 270, 24000, ""),
        ("mega_13.6", "Mega 13.6m", "truck", "mega", 1360, 248, 300, 24000, "(high cube)"),
        ("short_7.7", "Short 7.7m", "truck", "short", 770, 245, 270, 10000, "(city)"),
        ("20GP", "20GP Container", "container", "20GP", 590, 235, 239, 28000, "33.2m3"),
        ("40HQ", "40HQ Container", "container", "40HQ", 1203, 235, 269, 30000, "76.3m3"),
        ("45HQ", "45HQ Container", "container", "45HQ", 1356, 235, 269, 30000, "86m3"),
    ]
    for key, name, typ, sub, l, w, h, maxw, desc in specs:
        vol = round(l * w * h / 1_000_000, 1)
        # estimate EUR pallets
        c1 = (l // 120) * (w // 80)
        c2 = (l // 80) * (w // 120)
        cap = max(int(c1), int(c2))
        TRUCK_LIBRARY[key] = TruckSpec(
            name=name, type=typ, subtype=sub,
            length_cm=l, width_cm=w, height_cm=h,
            max_weight_kg=maxw, volume_m3=vol,
            pallet_capacity_eur=cap, description=desc
        )

_init_library()

CONTAINER_TYPES = ["20GP", "40HQ", "45HQ"]
TRUCK_TYPES = ["standard_13.6", "mega_13.6", "short_7.7"]
DEFAULT_CONTAINER = "40HQ"
DEFAULT_TRUCK = "standard_13.6"
# ===================== LAYOUT ENGINE =====================

def _try_pack(tl, tw, pl, pw, qty):
    """Single orientation placement. Returns (placed, cols, rows, utilization%)"""
    cols = int(tl // pl)
    rows = int(tw // pw)
    placed = min(cols * rows, qty)
    util = (placed * pl * pw) / (tl * tw) * 100 if tl * tw > 0 else 0
    return placed, cols, rows, util

def compute_pallet_layout(pallet: PalletSpec, truck: TruckSpec) -> LayoutResult:
    """Real 2D pallet packing for given truck/container."""
    warnings = []
    tl, tw = truck.length_cm, truck.width_cm
    pl, pw = pallet.length_cm, pallet.width_cm
    qty = pallet.quantity

    # Check if pallet fits at all
    if max(pl, pw) > max(tl, tw) or min(pl, pw) > min(tl, tw):
        return LayoutResult(truck=truck, fits=False, pallets_placed=0, pallets_total=qty,
                            warnings=[f"Pallet ({pl:.0f}x{pw:.0f}cm) exceeds truck ({tl:.0f}x{tw:.0f}cm)"])

    # 10cm clearance warning
    margin_l = tl - pl if pl <= tl else tl - pw
    margin_w = tw - pw if pw <= tw else tw - pl
    if 0 <= margin_l < 10:
        warnings.append(f"Long side clearance only {margin_l:.0f}cm (<10cm)")
    if 0 <= margin_w < 10:
        warnings.append(f"Short side clearance only {margin_w:.0f}cm (<10cm)")

    # Try both orientations
    p1, c1, r1, u1 = _try_pack(tl, tw, pl, pw, qty)
    p2, c2, r2, u2 = _try_pack(tl, tw, pw, pl, qty)

    if p1 >= p2:
        placed, cols, rows, util = p1, c1, r1, u1
        orientation = f"{pl:.0f}cm along length x {pw:.0f}cm width"
    else:
        placed, cols, rows, util = p2, c2, r2, u2
        orientation = f"{pw:.0f}cm along length x {pl:.0f}cm width"

    fits = placed >= qty
    total_weight = pallet.weight_kg * qty
    weight_ok = total_weight <= truck.max_weight_kg

    if not weight_ok:
        warnings.append(f"Total {total_weight:.0f}kg > limit {truck.max_weight_kg:.0f}kg")
    if not fits:
        warnings.append(f"Only {placed}/{qty} pallets fit (max {placed})")

    # Build ASCII grid
    grid = []
    for r in range(rows):
        row_chars = ["X" if r * cols + c < placed else "." for c in range(cols)]
        grid.append("".join(row_chars))

    return LayoutResult(truck=truck, fits=fits, pallets_placed=placed, pallets_total=qty,
                        rows=rows, cols=cols, orientation=orientation,
                        utilization_pct=round(util, 1), weight_ok=weight_ok,
                        total_weight_kg=round(total_weight, 1), warnings=warnings, layout_grid=grid)

def find_best_trucks(pallet: PalletSpec, loading_type: str = "all") -> List[LayoutResult]:
    """Find all trucks/containers that fit the pallet cargo."""
    results = []
    if loading_type in ("ftl", "all"):
        for key in TRUCK_TYPES:
            results.append(compute_pallet_layout(pallet, TRUCK_LIBRARY[key]))
    if loading_type in ("container", "all"):
        for key in CONTAINER_TYPES:
            results.append(compute_pallet_layout(pallet, TRUCK_LIBRARY[key]))
    results.sort(key=lambda x: (x.fits, x.utilization_pct), reverse=True)
    return results

def format_layout_report(results: List[LayoutResult]) -> str:
    """Pretty-print layout results."""
    lines = []
    for r in results:
        status = "OK" if r.fits and r.weight_ok else "WARN"
        lines.append(f"\n{'='*40}")
        lines.append(f"  {r.truck.name} [{status}]")
        lines.append(f"  Orientation: {r.orientation}")
        lines.append(f"  Layout: {r.cols}cols x {r.rows}rows = {r.pallets_placed}/{r.pallets_total} pallets")
        lines.append(f"  Utilization: {r.utilization_pct}%")
        lines.append(f"  Weight: {r.total_weight_kg:.0f}kg / {r.truck.max_weight_kg:.0f}kg")
        if r.layout_grid:
            for row in r.layout_grid:
                lines.append(f"    [{row}]")
        for w in r.warnings:
            lines.append(f"  ! {w}")
    return "\n".join(lines)
# ===================== HELPERS =====================

def get_spec(key: str) -> TruckSpec:
    return TRUCK_LIBRARY.get(key, TRUCK_LIBRARY["standard_13.6"])

def compare_dim(cargo_str: str, truck_key: str = "standard_13.6") -> list:
    """Compare cargo dimensions against truck. cargo_str: 'LxWxH cm'"""
    nums = re.findall(r'[\d.]+', cargo_str)
    if len(nums) < 3:
        return ["Cannot parse dimensions: " + cargo_str]
    cl, cw, ch = float(nums[0]), float(nums[1]), float(nums[2])
    spec = TRUCK_LIBRARY.get(truck_key)
    if not spec:
        return ["Unknown truck: " + truck_key]
    warns = []
    for dim_name, cv, tv in [("Length", cl, spec.length_cm), ("Width", cw, spec.width_cm), ("Height", ch, spec.height_cm)]:
        m = tv - cv
        if m < 0:
            warns.append(f"{dim_name} exceeds: cargo {cv:.0f} > truck {tv:.0f}cm")
        elif m < 10:
            warns.append(f"{dim_name} tight: only {m:.0f}cm clearance")
    return warns

def list_all_specs() -> str:
    lines = []
    for k, s in TRUCK_LIBRARY.items():
        lines.append(f"{k:16s} {s.length_cm:.0f}x{s.width_cm:.0f}x{s.height_cm:.0f}cm  "
                      f"{s.volume_m3:6.1f}m3  {s.max_weight_kg:.0f}kg  ~{s.pallet_capacity_eur} EUR")
    return "\n".join(lines)


# ===================== SELF-TEST =====================
if __name__ == "__main__":
    print("=== truck_specs.py Self-Test ===")
    
    print("1. Library:")
    print(list_all_specs())
    
    print("\n2. 33 EUR on standard_13.6:")
    p = PalletSpec(name="EUR", length_cm=120, width_cm=80, weight_kg=800, quantity=33)
    r = compute_pallet_layout(p, TRUCK_LIBRARY["standard_13.6"])
    print(f"   Fits={r.fits}  {r.pallets_placed} pallets  {r.cols}x{r.rows}  Util={r.utilization_pct}%  WtOK={r.weight_ok}")
    assert r.fits, "33 EUR MUST fit!"
    
    print("\n3. 35 EUR overflow:")
    p2 = PalletSpec(name="EUR", length_cm=120, width_cm=80, weight_kg=800, quantity=35)
    r2 = compute_pallet_layout(p2, TRUCK_LIBRARY["standard_13.6"])
    print(f"   Fits={r2.fits}  {r2.pallets_placed} pallets")
    assert not r2.fits, "35 EUR should NOT fit!"
    
    print("\n4. 26 US pallets:")
    p3 = PalletSpec(name="US", length_cm=120, width_cm=100, weight_kg=900, quantity=26)
    r3 = compute_pallet_layout(p3, TRUCK_LIBRARY["standard_13.6"])
    print(f"   Fits={r3.fits}  {r3.pallets_placed}  {r3.cols}x{r3.rows}  Orientation: {r3.orientation}")
    
    print("\n5. 25 EUR on 40HQ:")
    p4 = PalletSpec(name="EUR", length_cm=120, width_cm=80, weight_kg=800, quantity=25)
    r4 = compute_pallet_layout(p4, TRUCK_LIBRARY["40HQ"])
    print(f"   Fits={r4.fits}  {r4.pallets_placed}  {r4.cols}x{r4.rows}")
    
    print("\n6. Short truck weight overflow:")
    p5 = PalletSpec(name="EUR", length_cm=120, width_cm=80, weight_kg=1200, quantity=10)
    r5 = compute_pallet_layout(p5, TRUCK_LIBRARY["short_7.7"])
    print(f"   Total={r5.total_weight_kg:.0f}kg  Limit={r5.truck.max_weight_kg:.0f}kg  OK={r5.weight_ok}")
    assert not r5.weight_ok, "Weight should exceed!"
    
    print("\n7. find_best_trucks (20 EUR, FTL):")
    p6 = PalletSpec(name="EUR", length_cm=120, width_cm=80, weight_kg=800, quantity=20)
    results = find_best_trucks(p6, "ftl")
    print(format_layout_report(results))
    
    print("\n8. Dimension compare:")
    w = compare_dim("1355x240x265", "standard_13.6")
    for ww in w:
        print(f"   {ww}")
    
    print("\n=== ALL TESTS PASSED ===")
