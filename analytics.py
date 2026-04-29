"""
analytics.py - 数据分析 & 报表

提供：
1. 热门路线排行 (按询价次数)
2. 各路线最低价供应商
3. 某客户历史询价汇总
4. 供应商报价对比
"""
from collections import defaultdict
from sqlalchemy import func
from database import (
    get_session, Quotation, Route, Customer, Supplier
)


def hot_routes(session=None, top_n=10):
    """热门路线 TOP N（按询价次数）"""
    auto_session = session is None
    if auto_session:
        session = get_session()

    try:
        rows = (
            session.query(
                Route.route_code,
                func.count(Quotation.id).label("count"),
                func.avg(Quotation.price).label("avg_price"),
                func.min(Quotation.price).label("min_price"),
                func.max(Quotation.price).label("max_price"),
            )
            .join(Quotation, Quotation.route_id == Route.id)
            .group_by(Route.route_code)
            .order_by(func.count(Quotation.id).desc())
            .limit(top_n)
            .all()
        )
        return [
            {
                "route": r.route_code,
                "count": r.count,
                "avg_price": round(r.avg_price, 2) if r.avg_price else None,
                "min_price": r.min_price,
                "max_price": r.max_price,
                "spread": round(r.max_price - r.min_price, 2) if r.min_price and r.max_price else None,
            }
            for r in rows
        ]
    finally:
        if auto_session:
            session.close()


def best_supplier_by_route(session=None):
    """每条路线的最低报价供应商"""
    auto_session = session is None
    if auto_session:
        session = get_session()

    try:
        # 子查询：每条路线的最低价格
        subq = (
            session.query(
                Quotation.route_id,
                func.min(Quotation.price).label("min_p")
            )
            .group_by(Quotation.route_id)
            .subquery()
        )

        rows = (
            session.query(
                Route.route_code,
                Supplier.name,
                Quotation.price,
                Quotation.currency,
                Quotation.created_at,
            )
            .join(Route, Quotation.route_id == Route.id)
            .join(Supplier, Quotation.supplier_id == Supplier.id)
            .join(subq, (Quotation.route_id == subq.c.route_id)
                  & (Quotation.price == subq.c.min_p))
            .order_by(Route.route_code)
            .all()
        )

        # 去重（同一最低价可能有多个供应商）
        result = defaultdict(list)
        for r in rows:
            result[r.route_code].append({
                "supplier": r.name,
                "price": r.price,
                "currency": r.currency,
                "date": str(r.created_at.date()) if r.created_at else None,
            })
        return dict(result)
    finally:
        if auto_session:
            session.close()


def customer_summary(session=None, customer_name=None):
    """某客户的历史询价汇总"""
    auto_session = session is None
    if auto_session:
        session = get_session()

    try:
        queries = [Quotation.customer_id == Customer.id]
        if customer_name:
            queries.append(Customer.name == customer_name)

        rows = (
            session.query(
                Customer.name.label("customer"),
                Route.route_code.label("route"),
                Supplier.name.label("supplier"),
                Quotation.price,
                Quotation.currency,
                Quotation.created_at,
            )
            .join(Route, Quotation.route_id == Route.id)
            .join(Supplier, Quotation.supplier_id == Supplier.id)
            .join(Customer, Quotation.customer_id == Customer.id)
            .filter(*queries)
            .order_by(Customer.name, Quotation.created_at.desc())
            .all()
        )

        # 按客户分组
        grouped = defaultdict(list)
        for r in rows:
            grouped[r.customer].append({
                "route": r.route,
                "supplier": r.supplier,
                "price": r.price,
                "currency": r.currency,
                "date": str(r.created_at.date()) if r.created_at else None,
            })
        return dict(grouped)
    finally:
        if auto_session:
            session.close()


def supplier_stats(session=None):
    """供应商报价统计"""
    auto_session = session is None
    if auto_session:
        session = get_session()

    try:
        rows = (
            session.query(
                Supplier.name,
                func.count(Quotation.id).label("count"),
                func.avg(Quotation.price).label("avg_price"),
                func.min(Quotation.price).label("min_price"),
                func.max(Quotation.price).label("max_price"),
            )
            .join(Quotation, Quotation.supplier_id == Supplier.id)
            .group_by(Supplier.name)
            .order_by(func.count(Quotation.id).desc())
            .all()
        )
        return [
            {
                "supplier": r.name,
                "total_quotes": r.count,
                "avg_price": round(r.avg_price, 2) if r.avg_price else None,
                "min_price": r.min_price,
                "max_price": r.max_price,
            }
            for r in rows
        ]
    finally:
        if auto_session:
            session.close()


def distance_price_ratio(session=None):
    """路线距离 vs 价格 对比（含估算距离的路线）"""
    auto_session = session is None
    if auto_session:
        session = get_session()

    try:
        rows = (
            session.query(
                Route.route_code,
                Route.estimated_distance_km,
                func.avg(Quotation.price).label("avg_price"),
                func.count(Quotation.id).label("count"),
            )
            .join(Quotation, Quotation.route_id == Route.id)
            .filter(Route.estimated_distance_km != None)
            .group_by(Route.route_code)
            .order_by(Route.estimated_distance_km)
            .all()
        )
        return [
            {
                "route": r.route_code,
                "distance_km": r.estimated_distance_km,
                "avg_price": round(r.avg_price, 2) if r.avg_price else None,
                "price_per_km": round(r.avg_price / r.estimated_distance_km, 2)
                if r.avg_price and r.estimated_distance_km else None,
                "count": r.count,
            }
            for r in rows
        ]
    finally:
        if auto_session:
            session.close()