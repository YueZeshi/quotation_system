"""
master.py - 报价系统主控流程
Orchestrates: nl_quote_parser -> price_engine_v2 -> quotation_generator
"""
import sys, logging
from pathlib import Path
from nl_quote_parser import parse_inquiry
from price_engine_v2 import estimate_price, format_quote_table
from quotation_generator import generate_html, save_html

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("master")

def run_quotation(raw_text, output_dir=None):
    """
    Full pipeline: raw text -> ParsedInquiry -> QuoteOptions -> HTML
    Returns: (html_content, output_path, options)
    """
    log.info("=== Starting Quotation Pipeline ===")
    
    # Step 1: Parse natural language
    log.info("Step 1: Parsing inquiry...")
    inquiry = parse_inquiry(raw_text)
    log.info("  Origin: %s, Destination: %s, Qty: %d, Pallet: %s, Confidence: %.2f",
             inquiry.origin, inquiry.destination, inquiry.quantity,
             inquiry.pallet_type, inquiry.confidence)
    
    # Step 2: Estimate prices
    log.info("Step 2: Estimating prices...")
    options = estimate_price(inquiry)
    log.info("  Generated %d options", len(options))
    
    # Step 3: Generate HTML
    log.info("Step 3: Generating HTML quotation...")
    html = generate_html(options, inquiry=inquiry)
    
    # Step 4: Save
    if output_dir:
        output_path = str(Path(output_dir) / "quotation.html")
    else:
        output_path = None
    path = save_html(options, inquiry=inquiry, output_path=output_path)
    log.info("  Saved to: %s", path)
    
    # Print summary
    print(format_quote_table(options))
    print("\nSaved: " + path)
    
    return html, path, options

def interactive_mode():
    """Interactive CLI mode for manual quotation entry."""
    print("=" * 60)
    print("  FREIGHT QUOTATION SYSTEM v2.0")
    print("=" * 60)
    print("Enter shipment details (e.g. '33 EUR pallets Shanghai to Hamburg')")
    print("Type 'quit' to exit, 'demo' for demo\n")
    
    while True:
        try:
            raw = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break
        
        if not raw:
            continue
        if raw.lower() in ('quit', 'exit', 'q'):
            print("Goodbye!")
            break
        if raw.lower() == 'demo':
            raw = "33 EUR pallets from Shanghai to Hamburg, 800kg each"
            print("Demo: " + raw)
        
        try:
            html, path, options = run_quotation(raw)
            print()
        except Exception as e:
            log.error("Pipeline failed: %s", e, exc_info=True)
            print("Error: " + str(e))

if __name__ == "__main__":
    if len(sys.argv) > 1:
        # Command-line mode: pass raw text directly
        raw = " ".join(sys.argv[1:])
        run_quotation(raw)
    else:
        interactive_mode()
