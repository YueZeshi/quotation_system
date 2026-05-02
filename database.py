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
    extracted_json = Column(Text)          # LLM 原始提取的 JSON 全文（用于 few-shot）
    created_at = Column(DateTime, default=datetime.utcnow)

    customer = relationship("Customer", back_populates="quotations")
    route = relationship("Route", back_populates="quotations")
    supplier = relationship("Supplier", back_populates="quotations")


# ========== 备份模型 (软删除: 先备份到这些表, 再删原记录) ==========

class CustomerBackup(Base):
    __tablename__ = "customers_backup"
    id = Column(Integer, primary_key=True)
    original_id = Column(Integer, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    contact = Column(String(200))
    notes = Column(Text)
    created_at = Column(DateTime)
    deleted_at = Column(DateTime, default=datetime.utcnow)


class SupplierBackup(Base):
    __tablename__ = "suppliers_backup"
    id = Column(Integer, primary_key=True)
    original_id = Column(Integer, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    region = Column(String(200))
    contact = Column(String(200))
    notes = Column(Text)
    created_at = Column(DateTime)
    deleted_at = Column(DateTime, default=datetime.utcnow)


class RouteBackup(Base):
    __tablename__ = "routes_backup"
    id = Column(Integer, primary_key=True)
    original_id = Column(Integer, nullable=False, index=True)
    route_code = Column(String(500), nullable=False)
    origin = Column(String(100))
    destination = Column(String(100))
    stops_json = Column(Text)
    estimated_distance_km = Column(Float)
    distance_method = Column(String(50))
    place_names_json = Column(Text)
    created_at = Column(DateTime)
    deleted_at = Column(DateTime, default=datetime.utcnow)


class QuotationBackup(Base):
    __tablename__ = "quotations_backup"
    id = Column(Integer, primary_key=True)
    original_id = Column(Integer, nullable=False, index=True)
    customer_id = Column(Integer)
    customer_name = Column(String(200))
    route_id = Column(Integer)
    route_code = Column(String(500))
    supplier_id = Column(Integer)
    supplier_name = Column(String(200))
    price = Column(Float)
    currency = Column(String(10))
    price_unit = Column(String(50))
    valid_date = Column(Date)
    expiry_date = Column(Date)
    raw_text = Column(Text)
    source = Column(String(50))
    created_at = Column(DateTime)
    deleted_at = Column(DateTime, default=datetime.utcnow)


class RouteNode(Base):
    """路线节点（交通枢纽 / 城市 / 港口 / 机场）"""
    __tablename__ = "route_nodes"
    code = Column(String(50), primary_key=True)          # e.g. "ROT", "BE2030", "FR95500"
    lat = Column(Float, nullable=False)
    lon = Column(Float, nullable=False)
    display_name = Column(String(500))
    country = Column(String(100))
    node_type = Column(String(50))                       # "port", "airport", "city", "terminal", "warehouse"
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class RouteEdge(Base):
    """路线边（路段距离缓存）—— 构成欧洲运输网络图"""
    __tablename__ = "route_edges"
    id = Column(Integer, primary_key=True, autoincrement=True)
    from_code = Column(String(50), nullable=False, index=True)
    to_code = Column(String(50), nullable=False, index=True)
    distance_km = Column(Float, nullable=False)
    duration_min = Column(Float, nullable=True)           # 行车时间（分钟）
    method = Column(String(50), default="osrm")           # "osrm", "geodesic", "manual"
    source = Column(String(200))                          # API来源 / 数据来源
    hit_count = Column(Integer, default=1)                # 被查询次数
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# ========== 建表 ==========

def create_tables():
    Base.metadata.create_all(engine)
    # 迁移：为已有数据库添加 extracted_json 列
    from sqlalchemy import inspect
    inspector = inspect(engine)
    cols = [c['name'] for c in inspector.get_columns('quotations')]
    if 'extracted_json' not in cols:
        with engine.connect() as conn:
            conn.exec_driver_sql("ALTER TABLE quotations ADD COLUMN extracted_json TEXT")
            conn.commit()
    # 迁移：route_edges 添加 duration_min 列（已有表时）
    try:
        edge_cols = [c['name'] for c in inspector.get_columns('route_edges')]
        if 'duration_min' not in edge_cols:
            with engine.connect() as conn:
                conn.exec_driver_sql("ALTER TABLE route_edges ADD COLUMN duration_min Float")
                conn.commit()
    except Exception:
        pass  # 表尚不存在则忽略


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
                  extracted_json=None,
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
        extracted_json=extracted_json,
    )
    session.add(q)
    session.flush()
    return q


def get_fewshot_examples(session, n=3, min_score=0.5):
    """抽取高质量历史记录作为 LLM few-shot 示例

    条件：必须同时有 raw_text 和 extracted_json，且 confidence >= min_score。
    返回 list[{"raw_text": ..., "parsed": {...}}]
    """
    import json, random
    rows = session.query(Quotation).filter(
        Quotation.raw_text.isnot(None),
        Quotation.extracted_json.isnot(None),
        Quotation.extracted_json != "",
    ).order_by(Quotation.created_at.desc()).limit(50).all()

    candidates = []
    for r in rows:
        try:
            parsed = json.loads(r.extracted_json)
            score = parsed.get("confidence", 0)
            if score >= min_score:
                candidates.append({
                    "raw_text": r.raw_text,
                    "parsed": {k: v for k, v in parsed.items() if k != "confidence"}
                })
        except (json.JSONDecodeError, TypeError):
            continue

    random.shuffle(candidates)
    return candidates[:n]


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


# ========== 删除操作（先备份再删除） ==========

def _backup_quotation(session, q):
    """将 Quotation 记录写入备份表"""
    customer = session.query(Customer).filter_by(id=q.customer_id).first()
    supplier = session.query(Supplier).filter_by(id=q.supplier_id).first()
    route = session.query(Route).filter_by(id=q.route_id).first()
    backup = QuotationBackup(
        original_id=q.id,
        customer_id=q.customer_id,
        customer_name=customer.name if customer else "?",
        route_id=q.route_id,
        route_code=route.route_code if route else "?",
        supplier_id=q.supplier_id,
        supplier_name=supplier.name if supplier else "?",
        price=q.price,
        currency=q.currency,
        price_unit=q.price_unit,
        valid_date=q.valid_date,
        expiry_date=q.expiry_date,
        raw_text=q.raw_text,
        source=q.source,
        created_at=q.created_at,
    )
    session.add(backup)
    session.flush()


def _backup_route(session, r):
    """将 Route 记录写入备份表"""
    backup = RouteBackup(
        original_id=r.id,
        route_code=r.route_code,
        origin=r.origin,
        destination=r.destination,
        stops_json=r.stops_json,
        estimated_distance_km=r.estimated_distance_km,
        distance_method=r.distance_method,
        place_names_json=r.place_names_json,
        created_at=r.created_at,
    )
    session.add(backup)
    session.flush()


def _backup_customer(session, c):
    """将 Customer 记录写入备份表"""
    backup = CustomerBackup(
        original_id=c.id,
        name=c.name,
        contact=c.contact,
        notes=c.notes,
        created_at=c.created_at,
    )
    session.add(backup)
    session.flush()


def _backup_supplier(session, s):
    """将 Supplier 记录写入备份表"""
    backup = SupplierBackup(
        original_id=s.id,
        name=s.name,
        region=s.region,
        contact=s.contact,
        notes=s.notes,
        created_at=s.created_at,
    )
    session.add(backup)
    session.flush()


def delete_quotation(session, qid):
    """删除单条询价记录（先备份）"""
    obj = session.query(Quotation).filter_by(id=qid).first()
    if obj:
        _backup_quotation(session, obj)
        session.delete(obj)
        return True
    return False


def delete_route(session, rid):
    """删除路线（级联删除关联 Quotation，全部先备份）"""
    obj = session.query(Route).filter_by(id=rid).first()
    if obj:
        # 先备份关联的 Quotation
        for q in obj.quotations:
            _backup_quotation(session, q)
        _backup_route(session, obj)
        session.delete(obj)
        return True
    return False


def delete_customer(session, cid):
    """删除客户（级联删除关联 Quotation，全部先备份）"""
    obj = session.query(Customer).filter_by(id=cid).first()
    if obj:
        for q in obj.quotations:
            _backup_quotation(session, q)
        _backup_customer(session, obj)
        session.delete(obj)
        return True
    return False


def delete_supplier(session, sid):
    """删除供应商（级联删除关联 Quotation，全部先备份）"""
    obj = session.query(Supplier).filter_by(id=sid).first()
    if obj:
        for q in obj.quotations:
            _backup_quotation(session, q)
        _backup_supplier(session, obj)
        session.delete(obj)
        return True
    return False


def clear_table(session, model):
    """清空整张表（无备份，慎用）"""
    session.query(model).delete()


# ========== 更新操作 ==========

def update_quotation(session, qid, **kwargs):
    """更新询价记录字段 (price, currency, price_unit, valid_date, expiry_date, raw_text)"""
    obj = session.query(Quotation).filter_by(id=qid).first()
    if not obj:
        return False
    allowed = {"price", "currency", "price_unit", "valid_date", "expiry_date", "raw_text"}
    for k, v in kwargs.items():
        if k in allowed:
            setattr(obj, k, v)
    session.flush()
    return True


def update_customer(session, cid, **kwargs):
    """更新客户字段 (name, contact, notes)"""
    obj = session.query(Customer).filter_by(id=cid).first()
    if not obj:
        return False
    allowed = {"name", "contact", "notes"}
    for k, v in kwargs.items():
        if k in allowed:
            setattr(obj, k, v)
    session.flush()
    return True


def update_supplier(session, sid, **kwargs):
    """更新供应商字段 (name, region, contact, notes)"""
    obj = session.query(Supplier).filter_by(id=sid).first()
    if not obj:
        return False
    allowed = {"name", "region", "contact", "notes"}
    for k, v in kwargs.items():
        if k in allowed:
            setattr(obj, k, v)
    session.flush()
    return True


def update_route(session, rid, **kwargs):
    """更新路线字段 (route_code, origin, destination, estimated_distance_km)"""
    obj = session.query(Route).filter_by(id=rid).first()
    if not obj:
        return False
    allowed = {"route_code", "origin", "destination", "estimated_distance_km", "stops_json", "place_names_json"}
    for k, v in kwargs.items():
        if k in allowed:
            setattr(obj, k, v)
    session.flush()
    return True


# ========== 恢复操作 ==========

def restore_quotation(session, backup_id):
    """从备份恢复一条询价记录（需客户/路线/供应商仍存在）"""
    backup = session.query(QuotationBackup).filter_by(id=backup_id).first()
    if not backup:
        return None, "备份记录不存在"
    # 检查关联实体是否存在
    customer = session.query(Customer).filter_by(id=backup.customer_id).first()
    if not customer:
        return None, f"关联客户(id={backup.customer_id})已不存在，无法恢复"
    route = session.query(Route).filter_by(id=backup.route_id).first()
    if not route:
        return None, f"关联路线(id={backup.route_id})已不存在，无法恢复"
    supplier = session.query(Supplier).filter_by(id=backup.supplier_id).first()
    if not supplier:
        return None, f"关联供应商(id={backup.supplier_id})已不存在，无法恢复"
    q = Quotation(
        customer_id=backup.customer_id,
        route_id=backup.route_id,
        supplier_id=backup.supplier_id,
        price=backup.price,
        currency=backup.currency,
        price_unit=backup.price_unit,
        valid_date=backup.valid_date,
        expiry_date=backup.expiry_date,
        raw_text=backup.raw_text,
        source=backup.source,
    )
    session.add(q)
    session.delete(backup)
    session.flush()
    return q, None


def restore_route(session, backup_id):
    """从备份恢复一条路线"""
    backup = session.query(RouteBackup).filter_by(id=backup_id).first()
    if not backup:
        return None, "备份记录不存在"
    existing = session.query(Route).filter_by(route_code=backup.route_code).first()
    if existing:
        return None, f"路线 '{backup.route_code}' 已存在(id={existing.id})，请先删除或改名"
    r = Route(
        route_code=backup.route_code,
        origin=backup.origin,
        destination=backup.destination,
        stops_json=backup.stops_json,
        estimated_distance_km=backup.estimated_distance_km,
        distance_method=backup.distance_method,
        place_names_json=backup.place_names_json,
    )
    session.add(r)
    session.delete(backup)
    session.flush()
    return r, None


def restore_customer(session, backup_id):
    """从备份恢复一个客户"""
    backup = session.query(CustomerBackup).filter_by(id=backup_id).first()
    if not backup:
        return None, "备份记录不存在"
    existing = session.query(Customer).filter_by(name=backup.name).first()
    if existing:
        return None, f"客户 '{backup.name}' 已存在(id={existing.id})，请先删除或改名"
    c = Customer(
        name=backup.name,
        contact=backup.contact,
        notes=backup.notes,
    )
    session.add(c)
    session.delete(backup)
    session.flush()
    return c, None


def restore_supplier(session, backup_id):
    """从备份恢复一个供应商"""
    backup = session.query(SupplierBackup).filter_by(id=backup_id).first()
    if not backup:
        return None, "备份记录不存在"
    existing = session.query(Supplier).filter_by(name=backup.name).first()
    if existing:
        return None, f"供应商 '{backup.name}' 已存在(id={existing.id})，请先删除或改名"
    s = Supplier(
        name=backup.name,
        region=backup.region,
        contact=backup.contact,
        notes=backup.notes,
    )
    session.add(s)
    session.delete(backup)
    session.flush()
    return s, None


def list_backups(session, model_class):
    """列出备份表所有记录"""
    return session.query(model_class).order_by(model_class.deleted_at.desc()).all()


def delete_backup(session, model_class, backup_id):
    """永久删除一条备份记录"""
    obj = session.query(model_class).filter_by(id=backup_id).first()
    if obj:
        session.delete(obj)
        return True
    return False


def clear_backups(session, model_class=None):
    """清空备份表(model_class=None则清空所有备份表)"""
    if model_class:
        session.query(model_class).delete()
    else:
        for m in [QuotationBackup, RouteBackup, CustomerBackup, SupplierBackup]:
            session.query(m).delete()
