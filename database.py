"""
database.py - SQLAlchemy 数据模型 + CRUD 操作
"""
import os
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Float, Date, Text, ForeignKey, DateTime, JSON
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from config import DATABASE_URL

# 确保 data 目录存在
os.makedirs(os.path.dirname(DATABASE_URL.replace("sqlite:///", "")), exist_ok=True)

engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()


# ========== 数据模型 ==========

class Customer(Base):
    __tablename__ = "customers"
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False, unique=True)
    contact = Column(String(200))
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    quotations = relationship("Quotation", back_populates="customer", cascade="all, delete-orphan")


class Supplier(Base):
    __tablename__ = "suppliers"
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False, unique=True)
    region = Column(String(200))
    contact = Column(String(200))
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    quotations = relationship("Quotation", back_populates="supplier", cascade="all, delete-orphan")


class Route(Base):
    __tablename__ = "routes"
    id = Column(Integer, primary_key=True, autoincrement=True)
    route_code = Column(String(500), nullable=False, unique=True, index=True)
    origin = Column(String(100))
    destination = Column(String(100))
    stops_json = Column(Text)                # JSON: ["BE2030", "FR95500"]
    estimated_distance_km = Column(Float)
    distance_method = Column(String(50))
    place_names_json = Column(Text)          # JSON: {"ROT": "Rotterdam", ...}
    created_at = Column(DateTime, default=datetime.utcnow)

    quotations = relationship("Quotation", back_populates="route", cascade="all, delete-orphan")


class Quotation(Base):
    __tablename__ = "quotations"
    id = Column(Integer, primary_key=True, autoincrement=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    route_id = Column(Integer, ForeignKey("routes.id"), nullable=False)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=False)
    price = Column(Float)
    currency = Column(String(10), default="EUR")
    price_unit = Column(String(50))
    valid_date = Column(Date)
    expiry_date = Column(Date)
    raw_text = Column(Text)
    source = Column(String(50), default="manual")
    created_at = Column(DateTime, default=datetime.utcnow)

    customer = relationship("Customer", back_populates="quotations")
    route = relationship("Route", back_populates="quotations")
    supplier = relationship("Supplier", back_populates="quotations")


# ========== 建表 ==========

def create_tables():
    Base.metadata.create_all(engine)


# ========== CRUD ==========

def get_session():
    return SessionLocal()


def get_or_create_customer(session, name, contact=None, notes=None):
    """获取或新建客户"""
    obj = session.query(Customer).filter_by(name=name).first()
    if not obj:
        obj = Customer(name=name, contact=contact, notes=notes)
        session.add(obj)
        session.flush()
    return obj


def get_or_create_supplier(session, name, region=None, contact=None, notes=None):
    """获取或新建供应商"""
    obj = session.query(Supplier).filter_by(name=name).first()
    if not obj:
        obj = Supplier(name=name, region=region, contact=contact, notes=notes)
        session.add(obj)
        session.flush()
    return obj


def get_or_create_route(session, route_code, origin=None, destination=None,
                        stops_json=None, distance_km=None, method=None,
                        place_names_json=None):
    """获取或新建路线"""
    obj = session.query(Route).filter_by(route_code=route_code).first()
    if not obj:
        obj = Route(
            route_code=route_code,
            origin=origin,
            destination=destination,
            stops_json=stops_json,
            estimated_distance_km=distance_km,
            distance_method=method,
            place_names_json=place_names_json,
        )
        session.add(obj)
        session.flush()
    elif distance_km and obj.estimated_distance_km is None:
        # 补全之前缺失的距离信息
        obj.estimated_distance_km = distance_km
        obj.distance_method = method
        obj.place_names_json = place_names_json
        session.flush()
    return obj


def add_quotation(session, customer_name, route_code, supplier_name,
                  price, currency="EUR", price_unit=None,
                  valid_date=None, expiry_date=None,
                  raw_text=None, source="manual",
                  route_origin=None, route_dest=None,
                  route_stops_json=None, route_distance_km=None,
                  route_distance_method=None, route_place_names_json=None,
                  supplier_region=None):
    """添加一条询价记录（自动创建缺失的客户/路线/供应商）"""
    customer = get_or_create_customer(session, customer_name)
    route = get_or_create_route(
        session, route_code,
        origin=route_origin,
        destination=route_dest,
        stops_json=route_stops_json,
        distance_km=route_distance_km,
        method=route_distance_method,
        place_names_json=route_place_names_json,
    )
    supplier = get_or_create_supplier(session, supplier_name, region=supplier_region)

    q = Quotation(
        customer_id=customer.id,
        route_id=route.id,
        supplier_id=supplier.id,
        price=price,
        currency=currency or "EUR",
        price_unit=price_unit,
        valid_date=valid_date,
        expiry_date=expiry_date,
        raw_text=raw_text,
        source=source,
    )
    session.add(q)
    session.flush()
    return q


def query_by_customer(session, customer_name):
    """查询某客户的所有询价"""
    customer = session.query(Customer).filter_by(name=customer_name).first()
    if not customer:
        return []
    return session.query(Quotation).filter_by(customer_id=customer.id).order_by(Quotation.created_at.desc()).all()


def query_by_route(session, route_code):
    """查询某路线的所有询价"""
    route = session.query(Route).filter_by(route_code=route_code).first()
    if not route:
        return []
    return session.query(Quotation).filter_by(route_id=route.id).order_by(Quotation.price).all()


def query_all_quotations(session, limit=200):
    """获取全部询价记录"""
    return session.query(Quotation).order_by(Quotation.created_at.desc()).limit(limit).all()


def list_customers(session):
    return session.query(Customer).order_by(Customer.name).all()


def list_suppliers(session):
    return session.query(Supplier).order_by(Supplier.name).all()


def list_routes(session):
    return session.query(Route).order_by(Route.route_code).all()


# ========== 删除操作 ==========

def delete_quotation(session, qid):
    """删除单条询价记录"""
    obj = session.query(Quotation).filter_by(id=qid).first()
    if obj:
        session.delete(obj)
        return True
    return False


def delete_route(session, rid):
    """删除路线（级联删除其关联的 Quotation）"""
    obj = session.query(Route).filter_by(id=rid).first()
    if obj:
        session.delete(obj)  # cascade="all, delete-orphan" handles quotations
        return True
    return False


def delete_customer(session, cid):
    """删除客户（级联删除其关联的 Quotation）"""
    obj = session.query(Customer).filter_by(id=cid).first()
    if obj:
        session.delete(obj)
        return True
    return False


def delete_supplier(session, sid):
    """删除供应商（级联删除其关联的 Quotation）"""
    obj = session.query(Supplier).filter_by(id=sid).first()
    if obj:
        session.delete(obj)
        return True
    return False


def clear_table(session, model):
    """清空整张表"""
    session.query(model).delete()
