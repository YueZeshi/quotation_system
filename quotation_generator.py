"""
quotation_generator.py - HTML报价单生成器
Input: QuoteOption list from price_engine_v2.py -> Output: HTML报价单
"""
from pathlib import Path
from typing import List, Optional
from datetime import datetime
from price_engine_v2 import QuoteOption

CSS_STYLE = """body { font-family: 'Segoe UI', Tahoma, sans-serif; margin: 20px; color: #333; }
.header { border-bottom: 2px solid #003d7a; padding-bottom: 10px; margin-bottom: 20px; }
.header h1 { color: #003d7a; margin: 0; }
.header .subtitle { color: #666; font-size: 0.9em; }
.info-table { width: 100%; border-collapse: collapse; margin-bottom: 20px; }
.info-table td { padding: 6px 12px; border: 1px solid #ddd; }
.info-table .label { background: #f0f4f8; font-weight: bold; width: 140px; }
.quote-table { width: 100%; border-collapse: collapse; margin-bottom: 20px; }
.quote-table th { background: #003d7a; color: white; padding: 10px 8px; text-align: left; }
.quote-table td { padding: 8px; border: 1px solid #ddd; }
.quote-table tr:nth-child(even) { background: #f8f9fa; }
.quote-table tr.best { background: #e8f5e9; font-weight: bold; }
.price { text-align: right; }
.footer { border-top: 1px solid #ddd; padding-top: 10px; font-size: 0.85em; color: #888; }
.note { background: #fff3e0; border-left: 4px solid #ff9800; padding: 10px; margin: 15px 0; }
"""

def format_price(val):
    return "EUR {:,.0f}".format(val)

def generate_html(options, inquiry=None):
    if not options:
        return "<html><body><h2>No quotation options available</h2></body></html>"
    best = options[0]
    origin = inquiry.origin if inquiry else "Origin"
    dest = inquiry.destination if inquiry else "Destination"
    dist = best.distance_km
    qty = best.quantity
    ptype = best.pallet_type
    rows = ""
    for i, o in enumerate(options):
        is_best = (i == 0)
        row_class = 'best' if is_best else ''
        star = "★ " if is_best else ""
        rows += '<tr class="{}"><td>{}{}</td><td>{}</td><td class="price">{}</td><td class="price">{}</td><td class="price">{:.0f}%</td><td>{}</td><td>{:.2f}/km</td><td class="price">{}</td></tr>\n'.format(
            row_class, star, o.supplier_name, o.truck_name,
            format_price(o.price_eur), format_price(o.price_per_pallet),
            o.utilization_pct, o.num_trucks, o.price_per_km, format_price(o.base_price))
    now = datetime.now()
    html = '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="UTF-8">\n'
    html += '<title>Quotation: {} &rarr; {}</title>\n'.format(origin, dest)
    html += '<style>{}</style>\n</head>\n<body>\n'.format(CSS_STYLE)
    html += '<div class="header">\n  <h1>Freight Quotation</h1>\n'
    html += '  <div class="subtitle">Generated: {} | Quote Ref: QT-{}</div>\n</div>\n'.format(
        now.strftime("%Y-%m-%d %H:%M"), now.strftime("%y%m%d%H%M"))
    html += '<table class="info-table">\n'
    html += '  <tr><td class="label">Route</td><td>{} &rarr; {} ({:,.0f} km)</td></tr>\n'.format(origin, dest, dist)
    html += '  <tr><td class="label">Cargo</td><td>{} x {} pallets</td></tr>\n'.format(qty, ptype)
    html += '  <tr><td class="label">Best Price</td><td><strong>{}</strong> ({}/pallet)</td></tr>\n'.format(
        format_price(best.price_eur), format_price(best.price_per_pallet))
    html += '  <tr><td class="label">Best Supplier</td><td>{} - {}</td></tr>\n'.format(
        best.supplier_name, best.truck_name)
    html += '</table>\n'
    html += '<div class="note">\n  <strong>Note:</strong> Prices are estimates based on current supplier rates. '
    html += 'Add ~15% for fuel surcharge. Transit time estimated at {:.0f}-{:.0f} days.\n</div>\n'.format(
        dist/500, dist/400)
    html += '<h2>All Options (sorted by total price)</h2>\n'
    html += '<table class="quote-table">\n  <thead>\n    <tr>\n'
    html += '      <th>Supplier</th><th>Truck</th><th>Total Price</th><th>/Pallet</th>\n'
    html += '      <th>Util%</th><th>#Trucks</th><th>Price/km</th><th>Base</th>\n'
    html += '    </tr>\n  </thead>\n  <tbody>\n'
    html += rows
    html += '  </tbody>\n</table>\n'
    html += '<div class="footer">\n'
    html += '  <p>This quotation is valid for 30 days. Prices subject to fuel surcharge adjustment.</p>\n'
    html += '  <p>Quotation System v2.0 | Generated {}</p>\n</div>\n'.format(now.isoformat())
    html += '</body>\n</html>'
    return html

def save_html(options, output_path=None, inquiry=None):
    html = generate_html(options, inquiry)
    if output_path is None:
        origin = (inquiry.origin if inquiry else "Origin").replace(" ", "_")
        dest = (inquiry.destination if inquiry else "Destination").replace(" ", "_")
        output_path = "quote_{}_to_{}_{}.html".format(
            origin, dest, datetime.now().strftime('%Y%m%d_%H%M'))
    Path(output_path).write_text(html, encoding="utf-8")
    return output_path

if __name__ == "__main__":
    from price_engine_v2 import estimate_price
    from nl_quote_parser import ParsedInquiry
    print("=== quotation_generator.py Self-Test ===")
    pi = ParsedInquiry(
        origin="\u4e0a\u6d77", destination="Hamburg", pallet_type="EUR",
        quantity=33, weight_per_pallet_kg=800.0, confidence=0.95)
    options = estimate_price(pi)
    html = generate_html(options, inquiry=pi)
    print("Generated {} chars HTML".format(len(html)))
    path = save_html(options, inquiry=pi)
    print("Saved to:", path)
    print("File exists:", Path(path).exists())
    content = Path(path).read_text(encoding="utf-8")
    assert "Quotation" in content
    assert "PolskaLog" in content
    assert "Hamburg" in content
    print("=== ALL TESTS PASSED ===")
