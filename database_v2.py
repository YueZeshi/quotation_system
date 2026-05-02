"""
database_v2.py - Extended DB models for quotation system v2
Adds: QuoteInquiry, SupplierPrice, EmailTemplate
Integrates with existing database.py models
"""
from datetime import datetime, date
from sqlalchemy import (
    create_engine, Column, Integer, String, Float, Date, Text, 
    DateTime, JSON, ForeignKey, Boolean
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from database import engine, SessionLocal, Base, get_session

# ===================== NEW MODELS =====================

class QuoteInquiry(Base):
    """入站询价记录（自然语言解析前/后）"""
    __tablename__ = "quote_inquiries"
    id = Column(Integer, primary_key=True, autoincrement=True)
    raw_text = Column(Text, nullable=False)
    # NL解析结果
    origin = Column(String(200))
    destination = Column(String(200))
    stops_json = Column(Text)
    cargo_description = Column(String(500))
    quantity = Column(Integer)
    pallet_type = Column(String(50))
    weight_per_unit_kg = Column(Float)
    deadline = Column(DateTime)
    distance_km = Column(Float)
    travel_time_hours = Column(Float)
    extracted_json = Column(Text)
    status = Column(String(50), default="new")
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class SupplierPrice(Base):
    """供应商价格基准（按路线距离区间）"""
    __tablename__ = "supplier_prices"
    id = Column(Integer, primary_key=True, autoincrement=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=False)
    min_distance_km = Column(Float, default=0)
    max_distance_km = Column(Float, default=9999)
    price_per_km = Column(Float)
    base_price = Column(Float, default=0)
    pallet_type = Column(String(50), default="EUR")
    effective_date = Column(Date, default=date.today)
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    supplier = relationship("Supplier", backref="price_brackets")

class EmailTemplate(Base):
    """邮件模板"""
    __tablename__ = "email_templates"
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), unique=True, nullable=False)
    subject = Column(String(500))
    body = Column(Text, nullable=False)
    lang = Column(String(10), default="en")
    variables_json = Column(Text)
    category = Column(String(50), default="quotation")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
# ===================== MIGRATION =====================

def create_tables_v2():
    """Create new v2 tables (safe: won't affect existing tables)"""
    Base.metadata.create_all(engine)

# ===================== CRUD =====================

def save_inquiry(session, raw_text, **kwargs):
    """Save a new quote inquiry"""
    inquiry = QuoteInquiry(raw_text=raw_text, **kwargs)
    session.add(inquiry)
    session.commit()
    session.refresh(inquiry)
    return inquiry

def get_inquiry(session, inquiry_id):
    return session.query(QuoteInquiry).filter_by(id=inquiry_id).first()

def list_inquiries(session, status=None, limit=50):
    q = session.query(QuoteInquiry)
    if status:
        q = q.filter_by(status=status)
    return q.order_by(QuoteInquiry.created_at.desc()).limit(limit).all()

def update_inquiry_status(session, inquiry_id, status, **fields):
    inquiry = get_inquiry(session, inquiry_id)
    if inquiry:
        inquiry.status = status
        for k, v in fields.items():
            if hasattr(inquiry, k):
                setattr(inquiry, k, v)
        inquiry.updated_at = datetime.utcnow()
        session.commit()
    return inquiry

def add_supplier_price(session, supplier_id, price_per_km, **kwargs):
    sp = SupplierPrice(supplier_id=supplier_id, price_per_km=price_per_km, **kwargs)
    session.add(sp)
    session.commit()
    return sp

def get_supplier_prices(session, supplier_id=None):
    q = session.query(SupplierPrice)
    if supplier_id:
        q = q.filter_by(supplier_id=supplier_id)
    return q.all()

def get_email_templates(session, category=None):
    q = session.query(EmailTemplate).filter_by(is_active=True)
    if category:
        q = q.filter_by(category=category)
    return q.all()

def get_email_template(session, name):
    return session.query(EmailTemplate).filter_by(name=name).first()

def save_email_template(session, name, subject, body, **kwargs):
    tpl = session.query(EmailTemplate).filter_by(name=name).first()
    if tpl:
        tpl.subject = subject
        tpl.body = body
        for k, v in kwargs.items():
            if hasattr(tpl, k):
                setattr(tpl, k, v)
    else:
        tpl = EmailTemplate(name=name, subject=subject, body=body, **kwargs)
        session.add(tpl)
    session.commit()
    return tpl

# ===================== SEED DATA =====================

DEFAULT_TEMPLATES = [
    ("quote_enquiry_en", "Quotation Request: {route_code}",
     "Dear {supplier_name},\n\n"
     "We would like to request a quotation for the following transport:\n\n"
     "Route: {origin} -> {destination} ({distance_km} km)\n"
     "Cargo: {cargo_description}\n"
     "Quantity: {quantity} {pallet_type} pallets, {total_weight} kg\n"
     "Required by: {deadline}\n\n"
     "Please provide your best price and availability.\n\n"
     "Best regards,\n{customer_name}", "en", "quotation"),
    ("quote_enquiry_de", "Preisanfrage: {route_code}",
     "Sehr geehrte Damen und Herren,\n\n"
     "hiermit bitten wir um ein Angebot f\u00fcr folgenden Transport:\n\n"
     "Strecke: {origin} -> {destination} ({distance_km} km)\n"
     "Ladung: {cargo_description}\n"
     "Menge: {quantity} {pallet_type} Paletten, {total_weight} kg\n"
     "Ben\u00f6tigt bis: {deadline}\n\n"
     "Bitte senden Sie uns Ihr bestes Angebot.\n\n"
     "Mit freundlichen Gr\u00fc\u00dfen,\n{customer_name}", "de", "quotation"),
    ("quote_offer_en", "Transport Quotation: {route_code}",
     "Dear {customer_name},\n\n"
     "Thank you for your inquiry. Please find our quotation below:\n\n"
     "Route: {origin} -> {destination}\n"
     "Price: {price} {currency} ({price_unit})\n"
     "Valid until: {valid_date}\n\n"
     "{notes}\n\n"
     "Best regards,\n{supplier_name}", "en", "offer"),
]

def seed_email_templates(session):
    for name, subject, body, lang, cat in DEFAULT_TEMPLATES:
        existing = session.query(EmailTemplate).filter_by(name=name).first()
        if not existing:
            tpl = EmailTemplate(name=name, subject=subject, body=body, lang=lang, category=cat)
            session.add(tpl)
    session.commit()
    print("Email templates seeded.")
# ===================== SELF-TEST =====================
if __name__ == "__main__":
    print("=== database_v2.py Self-Test ===\n")
    create_tables_v2()
    
    session = get_session()
    
    print("1. Seed email templates...")
    seed_email_templates(session)
    templates = get_email_templates(session)
    for t in templates:
        print(f"   [{t.lang}] {t.name} - {t.subject}")
    
    print("\n2. Create test inquiry...")
    from database import get_or_create_customer, get_or_create_supplier
    cust = get_or_create_customer(session, "Test Customer V2")
    supp = get_or_create_supplier(session, "Test Supplier V2")
    print(f"   Customer: {cust.name} (id={cust.id})")
    print(f"   Supplier: {supp.name} (id={supp.id})")
    
    inquiry = save_inquiry(session,
        raw_text="Need 33 EUR pallets from Rotterdam to Paris (500km), 800kg each, deliver by 2026-05-10",
        origin="ROT", destination="PAR", quantity=33,
        pallet_type="EUR", weight_per_unit_kg=800,
        distance_km=500.0, status="new"
    )
    print(f"   Inquiry saved: id={inquiry.id} status={inquiry.status}")
    
    print("\n3. Add supplier price bracket...")
    sp = add_supplier_price(session, supp.id, 
        price_per_km=1.25, min_distance_km=300, max_distance_km=800,
        base_price=100.0, pallet_type="EUR")
    print(f"   Price bracket: {sp.price_per_km} EUR/km [{sp.min_distance_km}-{sp.max_distance_km}km]")
    
    prices = get_supplier_prices(session)
    print(f"   Total price brackets: {len(prices)}")
    
    print("\n4. Update inquiry status...")
    updated = update_inquiry_status(session, inquiry.id, "processed", 
        travel_time_hours=6.5)
    print(f"   Status: {updated.status}, travel_time: {updated.travel_time_hours}h")
    
    print("\n5. List inquiries...")
    inquiries = list_inquiries(session)
    for iq in inquiries:
        print(f"   #{iq.id}: {iq.origin}->{iq.destination} | {iq.quantity} {iq.pallet_type} | {iq.status}")
    
    print("\n=== ALL TESTS PASSED ===")
    session.close()
