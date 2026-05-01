"""
app.py - Streamlit 主应用

Tab 页:
  1. 📝 智能录入  - 粘贴自由文本，LLM 自动提取
  2. ✍️ 手动录入  - 填表模式 + 路线距离预览
  3. 📋 记录列表  - 搜索/筛选/查看所有记录
  4. 📊 数据分析  - 热门路线、最佳供应商、距离价格比
"""
import sys
import os

# 确保项目根目录在 path 中
sys.path.insert(0, os.path.dirname(__file__))

import streamlit as st
import pandas as pd
from datetime import date, datetime

from config import DEEPSEEK_MODEL
from database import (
    create_tables, get_session, add_quotation,
    query_all_quotations, query_by_customer, query_by_route,
    list_customers, list_suppliers, list_routes,
    delete_quotation, delete_route, delete_customer, delete_supplier, clear_table,
    update_quotation, update_route, update_customer, update_supplier,
    restore_quotation, restore_route, restore_customer, restore_supplier,
    list_backups, delete_backup, clear_backups,
    Quotation, Route, Customer, Supplier,
    QuotationBackup, RouteBackup, CustomerBackup, SupplierBackup,
)
from route_engine import parse_route, estimate_distance_only
from llm_extractor import extract_quotation
from analytics import (
    hot_routes, best_supplier_by_route,
    customer_summary, supplier_stats, distance_price_ratio,
)


# ===================== 页面配置 =====================
st.set_page_config(
    page_title="物流询价记录系统",
    page_icon="🚚",
    layout="wide",
)

# ===================== 初始化数据库 =====================
@st.cache_resource
def init_db():
    create_tables()

init_db()


# ===================== 辅助函数 =====================

def render_quote_detail(q, session):
    """渲染单条询价记录详情"""
    route = session.query(Route).filter_by(id=q.route_id).first()
    customer = session.query(Customer).filter_by(id=q.customer_id).first()
    supplier = session.query(Supplier).filter_by(id=q.supplier_id).first()

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("💰 价格", f"{q.price or 'N/A'} {q.currency or ''}")
        st.caption(f"单位: {q.price_unit or 'per shipment'}")
    with col2:
        st.metric("👤 客户", customer.name if customer else "N/A")
        st.metric("🚛 供应商", supplier.name if supplier else "N/A")
    with col3:
        st.metric("🛣️ 路线", route.route_code if route else "N/A")
        if route and route.estimated_distance_km:
            st.caption(f"距离: {route.estimated_distance_km} km")
            if q.price:
                st.caption(f"单价: {round(q.price / route.estimated_distance_km, 2)} /km")

    if q.valid_date:
        st.caption(f"有效期: {q.valid_date}  |  到期: {q.expiry_date or 'N/A'}")
    if q.raw_text:
        with st.expander("📄 原始文本"):
            st.text(q.raw_text)
    if route and route.place_names_json:
        with st.expander("🗺️ 地点详情"):
            st.json(route.place_names_json)


# ===================== 主界面 =====================
st.title("🚚 物流询价记录系统")
st.caption(f"LLM: {DEEPSEEK_MODEL} | 数据库: SQLite")

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "📝 智能录入",
    "✍️ 手动录入",
    "📋 记录列表",
    "🗺️ 路线解析",
    "📊 数据分析",
    "⚙️ 数据管理",
])


# ===================== Tab 1: 智能录入 =====================
with tab1:
    st.subheader("📝 智能录入 — 粘贴一段文字，AI 自动提取")

    col_left, col_right = st.columns([3, 2])

    with col_left:
        text_input = st.text_area(
            "粘贴聊天记录 / 邮件内容 / 任何格式的询价文字",
            placeholder="""示例：
客户ABC问了一下 ROT--BE2030--FR95500--ROT 这条线路的运费，
物流商DHL报了2100欧元含油，有效期到6月底。

或者：
老王：ROT→BE2030→FR95500→ROT 啥价格？
小李：DSV刚报的 1850EUR all-in 到7月中旬""",
            height=200,
        )

        if st.button("🔍 智能提取", type="primary", disabled=not text_input.strip()):
            with st.spinner("调用 DeepSeek 提取中..."):
                extracted = extract_quotation(text_input)

            if "error" in extracted:
                st.error(f"提取失败: {extracted['error']}")
                if "raw_response" in extracted:
                    st.text(f"原始响应: {extracted['raw_response'][:500]}")
            else:
                st.success(f"提取完成 (置信度: {extracted.get('confidence', 0):.0%})")
                st.session_state["extracted_data"] = extracted
                st.session_state["extracted_route"] = None  # reset route cache

    with col_right:
        if "extracted_data" in st.session_state:
            ed = st.session_state["extracted_data"]
            st.subheader("提取结果")
            st.json({
                "客户": ed.get("customer"),
                "路线": ed.get("route_code"),
                "供应商": ed.get("supplier"),
                "价格": f"{ed.get('price')} {ed.get('currency', 'EUR')}",
                "单位": ed.get("price_unit"),
                "有效期": ed.get("valid_date"),
                "备注": ed.get("notes"),
            })

            # 路线距离预览
            route_code = ed.get("route_code", "")
            if route_code:
                with st.expander("🗺️ 路线距离预览"):
                    r = parse_route(route_code)
                    if "error" in r:
                        st.warning(r["error"])
                    else:
                        st.write(f"总距离: **{r.get('total_distance_km', 'N/A')} km** ({r.get('distance_method', '')})")
                        st.write(f"环线: {'✅' if r.get('is_circular') else '❌'}")
                        st.json(r.get("place_names", {}))
                        st.session_state["extracted_route"] = r

            # 确认录入按钮
            if st.button("✅ 确认录入", type="primary"):
                session = get_session()
                try:
                    route_data = st.session_state.get("extracted_route") or parse_route(ed.get("route_code", ""))
                    stops_json = str(ed.get("stops", route_data.get("points", [])))
                    place_json = str(route_data.get("place_names", {})) if not isinstance(route_data.get("place_names"), str) else route_data.get("place_names")

                    q = add_quotation(
                        session,
                        customer_name=ed.get("customer", "未知客户"),
                        route_code=ed.get("route_code", "未知路线"),
                        supplier_name=ed.get("supplier", "未知供应商"),
                        price=ed.get("price"),
                        currency=ed.get("currency", "EUR"),
                        price_unit=ed.get("price_unit"),
                        valid_date=datetime.strptime(ed["valid_date"], "%Y-%m-%d").date() if ed.get("valid_date") else None,
                        expiry_date=datetime.strptime(ed["expiry_date"], "%Y-%m-%d").date() if ed.get("expiry_date") else None,
                        raw_text=text_input,
                        source="llm_extract",
                        route_origin=route_data.get("points", [None])[0] if "points" in route_data else None,
                        route_dest=route_data.get("points", [None])[-1] if "points" in route_data else None,
                        route_stops_json=stops_json,
                        route_distance_km=route_data.get("total_distance_km") if isinstance(route_data, dict) else None,
                        route_distance_method=route_data.get("distance_method") if isinstance(route_data, dict) else None,
                        route_place_names_json=place_json,
                    )
                    session.commit()
                    st.toast(f"✅ 已录入 #{q.id} — {ed.get('customer')} {ed.get('route_code')}")
                    # 清除缓存
                    del st.session_state["extracted_data"]
                    if "extracted_route" in st.session_state:
                        del st.session_state["extracted_route"]
                except Exception as e:
                    session.rollback()
                    st.error(f"录入失败: {e}")
                finally:
                    session.close()


# ===================== Tab 2: 手动录入 =====================
with tab2:
    st.subheader("✍️ 手动录入")

    col_form1, col_form2 = st.columns(2)

    with col_form1:
        customer_options = ["(新建)"] + [c.name for c in list_customers(get_session())]
        customer_sel = st.selectbox("客户", customer_options)
        customer_input = st.text_input("新客户名称（选「新建」时填写）", key="man_cust_name") if customer_sel == "(新建)" else customer_sel

        route_input = st.text_input("路线代码", placeholder="ROT--BE2030--FR95500--ROT", key="man_route")
        if route_input:
            with st.spinner("..."):
                _, dist_info = estimate_distance_only(route_input)
            if _:
                st.info(f"🏷️ 估算距离: **{_} km** ({dist_info})")
                st.session_state["man_route_km"] = _
            else:
                st.warning(f"⚠️ {dist_info}")
                st.session_state["man_route_km"] = None
        else:
            st.session_state["man_route_km"] = None

    with col_form2:
        supplier_options = ["(新建)"] + [s.name for s in list_suppliers(get_session())]
        supplier_sel = st.selectbox("供应商", supplier_options)
        supplier_input = st.text_input("新供应商名称（选「新建」时填写）", key="man_sup_name") if supplier_sel == "(新建)" else supplier_sel

        price_input = st.number_input("价格", min_value=0.0, step=100.0, format="%.2f", key="man_price")
        currency_input = st.selectbox("货币", ["EUR", "USD", "CNY", "GBP"], key="man_currency")
        unit_input = st.selectbox("价格单位", ["per shipment", "per km", "per kg", "per container"], key="man_unit")

        valid_date_input = st.date_input("有效期至", key="man_valid_date")

    raw_text_input = st.text_area("原始文本（可选）", placeholder="粘贴原始沟通记录...", height=80, key="man_raw")

    if st.button("💾 保存记录", type="primary"):
        if not customer_input or not route_input or not supplier_input or not price_input:
            st.error("客户、路线、供应商、价格 为必填项")
        else:
            session = get_session()
            try:
                route_data = parse_route(route_input)
                route_km = st.session_state.get("man_route_km")
                if route_km is None and "total_distance_km" in route_data and route_data["total_distance_km"]:
                    route_km = route_data["total_distance_km"]

                q = add_quotation(
                    session,
                    customer_name=customer_input,
                    route_code=route_data.get("route_code", route_input),
                    supplier_name=supplier_input,
                    price=price_input,
                    currency=currency_input,
                    price_unit=unit_input,
                    valid_date=valid_date_input,
                    raw_text=raw_text_input or None,
                    source="manual",
                    route_origin=route_data.get("points", [None])[0] if route_data.get("points") else None,
                    route_dest=route_data.get("points", [None])[-1] if route_data.get("points") else None,
                    route_stops_json=str(route_data.get("points", [])),
                    route_distance_km=route_km,
                    route_distance_method=route_data.get("distance_method"),
                    route_place_names_json=str(route_data.get("place_names", {})),
                )
                session.commit()
                st.toast(f"✅ 已录入 #{q.id}")
                st.rerun()
            except Exception as e:
                session.rollback()
                st.error(f"录入失败: {e}")
            finally:
                session.close()


# ===================== Tab 3: 记录列表 =====================
with tab3:
    st.subheader("📋 询价记录")

    # 筛选
    filter_col1, filter_col2, filter_col3 = st.columns(3)
    with filter_col1:
        filter_type = st.selectbox("筛选方式", ["全部", "按客户", "按路线", "按供应商"], key="list_filter")
    with filter_col2:
        if filter_type == "按客户":
            filter_val = st.selectbox("选择客户", [c.name for c in list_customers(get_session())], key="list_cust")
        elif filter_type == "按路线":
            filter_val = st.selectbox("选择路线", [r.route_code for r in list_routes(get_session())], key="list_route")
        elif filter_type == "按供应商":
            filter_val = st.selectbox("选择供应商", [s.name for s in list_suppliers(get_session())], key="list_sup")
        else:
            filter_val = None
    with filter_col3:
        show_n = st.slider("显示数量", 10, 200, 50, key="list_n")

    # 查询数据
    session = get_session()
    try:
        if filter_type == "按客户" and filter_val:
            quotes = query_by_customer(session, filter_val)
        elif filter_type == "按路线" and filter_val:
            quotes = query_by_route(session, filter_val)
        else:
            quotes = query_all_quotations(session, limit=show_n)

        quotes = quotes[:show_n]

        st.metric("记录数", len(quotes))

        if not quotes:
            st.info("暂无记录，请先录入")
        else:
            # 以表格展示
            table_data = []
            for q in quotes:
                route = session.query(Route).filter_by(id=q.route_id).first()
                customer = session.query(Customer).filter_by(id=q.customer_id).first()
                supplier = session.query(Supplier).filter_by(id=q.supplier_id).first()
                table_data.append({
                    "ID": q.id,
                    "客户": customer.name if customer else "",
                    "路线": route.route_code if route else "",
                    "供应商": supplier.name if supplier else "",
                    "价格": f"{q.price} {q.currency}" if q.price else "",
                    "单位": q.price_unit or "",
                    "有效期": str(q.valid_date) if q.valid_date else "",
                    "距离(km)": route.estimated_distance_km if route else "",
                    "来源": q.source,
                    "时间": str(q.created_at.date()) if q.created_at else "",
                })

            df = pd.DataFrame(table_data)
            st.dataframe(df, use_container_width=True, hide_index=True)

            # 点击查看详情
            if st.button("🔄 刷新"):
                st.rerun()

            with st.expander("🔍 查看某条记录详情"):
                qid = st.number_input("输入记录 ID", min_value=1, step=1, key="detail_qid")
                if st.button("查看"):
                    q = session.query(Quotation).filter_by(id=qid).first()
                    if q:
                        render_quote_detail(q, session)
                    else:
                        st.warning("未找到该记录")
    finally:
        session.close()


# ===================== Tab 4: 路线解析器 =====================
with tab4:
    st.subheader("🗺️ 路线解析器")

    test_route = st.text_input(
        "输入路线字符串",
        placeholder="ROT--BE2030--FR95500--ROT",
        value="ROT--BE2030--FR95500--ROT",
        key="tab4_route",
    )

    if st.button("🔍 解析路线", type="primary"):
        with st.spinner("地理编码中... (Nominatim)"):
            result = parse_route(test_route)

        if "error" in result:
            st.error(result["error"])
        else:
            col_a, col_b, col_c = st.columns(3)
            with col_a:
                st.metric("总距离 (公路估算)", f"{result.get('total_distance_km', 'N/A')} km")
            with col_b:
                st.metric("段数", len(result.get("segments", [])))
            with col_c:
                st.metric("环线", "✅" if result.get("is_circular") else "❌")

            st.subheader("逐段距离")
            seg_data = []
            for seg in result.get("segments", []):
                seg_data.append({
                    "起点": seg["from"],
                    "终点": seg["to"],
                    "直线(km)": seg["km"],
                    "公路估算(km)": seg["km_road_estimated"],
                })
            st.dataframe(pd.DataFrame(seg_data), use_container_width=True, hide_index=True)

            st.subheader("地点识别")
            st.json(result.get("place_names", {}))


# ===================== Tab 5: 数据分析 =====================
with tab5:
    st.subheader("📊 数据分析")

    session = get_session()
    try:
        total_count = session.query(Quotation).count()
        if total_count == 0:
            st.warning("暂无数据，请先录入一些记录")
        else:
            st.metric("总记录数", total_count)

            # 热门路线
            with st.expander("🔥 热门路线 TOP 10", expanded=True):
                hr = hot_routes(session, top_n=10)
                if hr:
                    df_hr = pd.DataFrame(hr)
                    st.dataframe(df_hr, use_container_width=True, hide_index=True)
                    if df_hr.shape[0] >= 3:
                        st.bar_chart(df_hr.set_index("route")["count"])
                else:
                    st.info("暂无数据")

            col_ana1, col_ana2 = st.columns(2)

            with col_ana1:
                with st.expander("🏆 各路线最优供应商"):
                    best = best_supplier_by_route(session)
                    if best:
                        for route, suppliers in list(best.items())[:10]:
                            st.write(f"**{route}**")
                            for s in suppliers[:3]:
                                st.write(f"  - {s['supplier']}: {s['price']} {s['currency']} ({s['date']})")
                    else:
                        st.info("暂无数据")

            with col_ana2:
                with st.expander("📈 供应商报价统计"):
                    ss = supplier_stats(session)
                    if ss:
                        df_ss = pd.DataFrame(ss)
                        st.dataframe(df_ss, use_container_width=True, hide_index=True)
                    else:
                        st.info("暂无数据")

            with st.expander("🗺️ 距离 vs 价格 分析"):
                dpr = distance_price_ratio(session)
                if dpr:
                    df_dpr = pd.DataFrame(dpr)
                    st.dataframe(df_dpr, use_container_width=True, hide_index=True)
                    if len(dpr) >= 2:
                        chart_data = df_dpr[["distance_km", "avg_price"]].dropna()
                        if not chart_data.empty:
                            st.scatter_chart(
                                chart_data.set_index("distance_km"),
                                x_label="距离 (km)",
                                y_label="平均价格",
                            )
                else:
                    st.info("暂无带距离数据的记录")

            # 客户汇总
            with st.expander("👤 客户询价汇总"):
                cs = customer_summary(session)
                if cs:
                    for cust, items in cs.items():
                        st.write(f"**{cust}** ({len(items)} 条)")
                        for item in items[:5]:
                            st.write(f"  - {item['route']} | {item['supplier']} | {item['price']} {item['currency']} | {item['date']}")
                        if len(items) > 5:
                            st.caption(f"  ... 还有 {len(items) - 5} 条")
                else:
                    st.info("暂无数据")
    finally:
        session.close()


# ===================== Tab 6: 数据管理 =====================
with tab6:
    st.subheader("⚙️ 数据管理 — 查看/编辑/删除数据库记录")
    st.caption("🔒 删除的记录会先存入备份表，可在下方恢复")

    session_mgr = get_session()
    try:
        # 统计概览
        col_m1, col_m2, col_m3, col_m4 = st.columns(4)
        with col_m1:
            st.metric("📋 询价记录", session_mgr.query(Quotation).count())
        with col_m2:
            st.metric("🛣️ 路线", session_mgr.query(Route).count())
        with col_m3:
            st.metric("👤 客户", session_mgr.query(Customer).count())
        with col_m4:
            st.metric("🚛 供应商", session_mgr.query(Supplier).count())

        # ========== 🔄 备份恢复面板 ==========
        with st.expander("🔄 备份记录与恢复", expanded=False):
            tab_bak1, tab_bak2, tab_bak3, tab_bak4 = st.tabs(["📋 询价备份", "🛣️ 路线备份", "👤 客户备份", "🚛 供应商备份"])

            with tab_bak1:
                q_backups = list_backups(session_mgr, QuotationBackup)
                if q_backups:
                    for b in q_backups:
                        col_b1, col_b2 = st.columns([8, 1])
                        with col_b1:
                            st.write(f"原ID #{b.original_id} | 💰{b.price} {b.currency} | 删除于 {b.deleted_at}")
                        with col_b2:
                            if st.button("🔄", key=f"restore_q_{b.id}", help="恢复此记录"):
                                restore_quotation(session_mgr, b.id)
                                session_mgr.commit()
                                st.success(f"已恢复 #{b.original_id}")
                                st.rerun()
                    if st.button("🗑️ 清空所有备份", key="clear_q_bak"):
                        clear_backups(session_mgr, QuotationBackup)
                        session_mgr.commit()
                        st.warning("已清空询价备份")
                        st.rerun()
                else:
                    st.info("暂无备份")

            with tab_bak2:
                r_backups = list_backups(session_mgr, RouteBackup)
                if r_backups:
                    for b in r_backups:
                        col_b1, col_b2 = st.columns([8, 1])
                        with col_b1:
                            st.write(f"原ID #{b.original_id} | {b.route_code} | {b.estimated_distance_km:.1f}km | 删除于 {b.deleted_at}")
                        with col_b2:
                            if st.button("🔄", key=f"restore_r_{b.id}", help="恢复此路线"):
                                restore_route(session_mgr, b.id)
                                session_mgr.commit()
                                st.success(f"已恢复路线 {b.route_code}")
                                st.rerun()
                    if st.button("🗑️ 清空所有备份", key="clear_r_bak"):
                        clear_backups(session_mgr, RouteBackup)
                        session_mgr.commit()
                        st.warning("已清空路线备份")
                        st.rerun()
                else:
                    st.info("暂无备份")

            with tab_bak3:
                c_backups = list_backups(session_mgr, CustomerBackup)
                if c_backups:
                    for b in c_backups:
                        col_b1, col_b2 = st.columns([8, 1])
                        with col_b1:
                            st.write(f"原ID #{b.original_id} | {b.name} | 删除于 {b.deleted_at}")
                        with col_b2:
                            if st.button("🔄", key=f"restore_c_{b.id}", help="恢复此客户"):
                                restore_customer(session_mgr, b.id)
                                session_mgr.commit()
                                st.success(f"已恢复客户 {b.name}")
                                st.rerun()
                    if st.button("🗑️ 清空所有备份", key="clear_c_bak"):
                        clear_backups(session_mgr, CustomerBackup)
                        session_mgr.commit()
                        st.warning("已清空客户备份")
                        st.rerun()
                else:
                    st.info("暂无备份")

            with tab_bak4:
                s_backups = list_backups(session_mgr, SupplierBackup)
                if s_backups:
                    for b in s_backups:
                        col_b1, col_b2 = st.columns([8, 1])
                        with col_b1:
                            st.write(f"原ID #{b.original_id} | {b.name} | 删除于 {b.deleted_at}")
                        with col_b2:
                            if st.button("🔄", key=f"restore_s_{b.id}", help="恢复此供应商"):
                                restore_supplier(session_mgr, b.id)
                                session_mgr.commit()
                                st.success(f"已恢复供应商 {b.name}")
                                st.rerun()
                    if st.button("🗑️ 清空所有备份", key="clear_s_bak"):
                        clear_backups(session_mgr, SupplierBackup)
                        session_mgr.commit()
                        st.warning("已清空供应商备份")
                        st.rerun()
                else:
                    st.info("暂无备份")

        # ========== 📋 询价记录 ==========
        with st.expander("📋 询价记录 (Quotation)", expanded=False):
            quotations = session_mgr.query(Quotation).order_by(Quotation.created_at.desc()).limit(200).all()
            if quotations:
                for q in quotations:
                    route = session_mgr.query(Route).filter_by(id=q.route_id).first()
                    customer = session_mgr.query(Customer).filter_by(id=q.customer_id).first()
                    supplier = session_mgr.query(Supplier).filter_by(id=q.supplier_id).first()
                    col_q1, col_q2, col_q3 = st.columns([7, 1, 1])
                    with col_q1:
                        st.write(f"#{q.id} | 💰{q.price} {q.currency} | 👤{customer.name if customer else '?'} | 🚛{supplier.name if supplier else '?'} | 🛣️{route.route_code if route else '?'} | {q.created_at}")
                    with col_q2:
                        if st.button("✏️", key=f"edit_q_{q.id}", help="编辑"):
                            st.session_state["edit_q_id"] = q.id
                    with col_q3:
                        if st.button("🗑️", key=f"del_q_{q.id}", help="删除(可恢复)"):
                            delete_quotation(session_mgr, q.id)
                            session_mgr.commit()
                            st.success(f"已删除记录 #{q.id}，可在备份中恢复")
                            st.rerun()

                # 编辑弹窗
                if "edit_q_id" in st.session_state and st.session_state["edit_q_id"]:
                    edit_id = st.session_state["edit_q_id"]
                    edit_obj = session_mgr.query(Quotation).filter_by(id=edit_id).first()
                    if edit_obj:
                        st.divider()
                        st.markdown(f"### ✏️ 编辑询价记录 #{edit_id}")
                        with st.form(key="edit_q_form"):
                            new_price = st.number_input("价格", value=float(edit_obj.price or 0), step=0.01)
                            new_currency = st.text_input("币种", value=edit_obj.currency or "CNY")
                            new_price_unit = st.text_input("价格单位", value=edit_obj.price_unit or "")
                            new_source = st.text_input("来源", value=edit_obj.source or "")
                            col_f1, col_f2 = st.columns(2)
                            with col_f1:
                                if st.form_submit_button("💾 保存"):
                                    update_quotation(session_mgr, edit_id, 
                                        price=new_price, currency=new_currency,
                                        price_unit=new_price_unit, source=new_source)
                                    session_mgr.commit()
                                    st.success("已保存")
                                    del st.session_state["edit_q_id"]
                                    st.rerun()
                            with col_f2:
                                if st.form_submit_button("❌ 取消"):
                                    del st.session_state["edit_q_id"]
                                    st.rerun()
                if len(quotations) >= 200:
                    st.caption("(仅显示最近200条)")
            else:
                st.info("暂无记录")

        # ========== 🛣️ 路线 ==========
        with st.expander("🛣️ 路线 (Route)", expanded=False):
            routes = list_routes(session_mgr)
            if routes:
                for r in routes:
                    q_count = session_mgr.query(Quotation).filter_by(route_id=r.id).count()
                    col_r1, col_r2, col_r3 = st.columns([7, 1, 1])
                    with col_r1:
                        st.write(f"#{r.id} | {r.route_code} | {r.estimated_distance_km:.1f}km | 关联 {q_count} 条记录")
                    with col_r2:
                        if st.button("✏️", key=f"edit_r_{r.id}", help="编辑"):
                            st.session_state["edit_r_id"] = r.id
                    with col_r3:
                        if st.button("🗑️", key=f"del_r_{r.id}", help=f"删除路线及其 {q_count} 条关联记录"):
                            delete_route(session_mgr, r.id)
                            session_mgr.commit()
                            st.success(f"已删除路线 #{r.id}，可在备份中恢复")
                            st.rerun()

                if "edit_r_id" in st.session_state and st.session_state["edit_r_id"]:
                    edit_id = st.session_state["edit_r_id"]
                    edit_obj = session_mgr.query(Route).filter_by(id=edit_id).first()
                    if edit_obj:
                        st.divider()
                        st.markdown(f"### ✏️ 编辑路线 #{edit_id}")
                        with st.form(key="edit_r_form"):
                            new_code = st.text_input("路线编码", value=edit_obj.route_code or "")
                            new_dist = st.number_input("预估距离(km)", value=float(edit_obj.estimated_distance_km or 0), step=0.1)
                            col_f1, col_f2 = st.columns(2)
                            with col_f1:
                                if st.form_submit_button("💾 保存"):
                                    update_route(session_mgr, edit_id,
                                        route_code=new_code, estimated_distance_km=new_dist)
                                    session_mgr.commit()
                                    st.success("已保存")
                                    del st.session_state["edit_r_id"]
                                    st.rerun()
                            with col_f2:
                                if st.form_submit_button("❌ 取消"):
                                    del st.session_state["edit_r_id"]
                                    st.rerun()
            else:
                st.info("暂无路线")

        # ========== 👤 客户 ==========
        with st.expander("👤 客户 (Customer)", expanded=False):
            customers = list_customers(session_mgr)
            if customers:
                for c in customers:
                    q_count = session_mgr.query(Quotation).filter_by(customer_id=c.id).count()
                    col_c1, col_c2, col_c3 = st.columns([7, 1, 1])
                    with col_c1:
                        st.write(f"#{c.id} | {c.name} | 关联 {q_count} 条记录")
                    with col_c2:
                        if st.button("✏️", key=f"edit_c_{c.id}", help="编辑"):
                            st.session_state["edit_c_id"] = c.id
                    with col_c3:
                        if st.button("🗑️", key=f"del_c_{c.id}", help=f"删除客户及其 {q_count} 条关联记录"):
                            delete_customer(session_mgr, c.id)
                            session_mgr.commit()
                            st.success(f"已删除客户 '{c.name}'，可在备份中恢复")
                            st.rerun()

                if "edit_c_id" in st.session_state and st.session_state["edit_c_id"]:
                    edit_id = st.session_state["edit_c_id"]
                    edit_obj = session_mgr.query(Customer).filter_by(id=edit_id).first()
                    if edit_obj:
                        st.divider()
                        st.markdown(f"### ✏️ 编辑客户 #{edit_id}")
                        with st.form(key="edit_c_form"):
                            new_name = st.text_input("名称", value=edit_obj.name or "")
                            new_contact = st.text_input("联系方式", value=edit_obj.contact or "")
                            new_notes = st.text_area("备注", value=edit_obj.notes or "")
                            col_f1, col_f2 = st.columns(2)
                            with col_f1:
                                if st.form_submit_button("💾 保存"):
                                    update_customer(session_mgr, edit_id,
                                        name=new_name, contact=new_contact, notes=new_notes)
                                    session_mgr.commit()
                                    st.success("已保存")
                                    del st.session_state["edit_c_id"]
                                    st.rerun()
                            with col_f2:
                                if st.form_submit_button("❌ 取消"):
                                    del st.session_state["edit_c_id"]
                                    st.rerun()
            else:
                st.info("暂无客户")

        # ========== 🚛 供应商 ==========
        with st.expander("🚛 供应商 (Supplier)", expanded=False):
            suppliers = list_suppliers(session_mgr)
            if suppliers:
                for s in suppliers:
                    q_count = session_mgr.query(Quotation).filter_by(supplier_id=s.id).count()
                    col_s1, col_s2, col_s3 = st.columns([7, 1, 1])
                    with col_s1:
                        st.write(f"#{s.id} | {s.name} | 关联 {q_count} 条记录")
                    with col_s2:
                        if st.button("✏️", key=f"edit_s_{s.id}", help="编辑"):
                            st.session_state["edit_s_id"] = s.id
                    with col_s3:
                        if st.button("🗑️", key=f"del_s_{s.id}", help=f"删除供应商及其 {q_count} 条关联记录"):
                            delete_supplier(session_mgr, s.id)
                            session_mgr.commit()
                            st.success(f"已删除供应商 '{s.name}'，可在备份中恢复")
                            st.rerun()

                if "edit_s_id" in st.session_state and st.session_state["edit_s_id"]:
                    edit_id = st.session_state["edit_s_id"]
                    edit_obj = session_mgr.query(Supplier).filter_by(id=edit_id).first()
                    if edit_obj:
                        st.divider()
                        st.markdown(f"### ✏️ 编辑供应商 #{edit_id}")
                        with st.form(key="edit_s_form"):
                            new_name = st.text_input("名称", value=edit_obj.name or "")
                            new_contact = st.text_input("联系方式", value=edit_obj.contact or "")
                            new_notes = st.text_area("备注", value=edit_obj.notes or "")
                            col_f1, col_f2 = st.columns(2)
                            with col_f1:
                                if st.form_submit_button("💾 保存"):
                                    update_supplier(session_mgr, edit_id,
                                        name=new_name, contact=new_contact, notes=new_notes)
                                    session_mgr.commit()
                                    st.success("已保存")
                                    del st.session_state["edit_s_id"]
                                    st.rerun()
                            with col_f2:
                                if st.form_submit_button("❌ 取消"):
                                    del st.session_state["edit_s_id"]
                                    st.rerun()
            else:
                st.info("暂无供应商")
    finally:
        session_mgr.close()


# ===================== 侧边栏信息 =====================
with st.sidebar:
    st.header("ℹ️ 关于")
    st.markdown(f"""
    **物流询价记录系统** v1.0
    
    - **LLM**: {DEEPSEEK_MODEL}
    - **数据库**: SQLite (data/quotations.db)
    - **距离**: Nominatim + 公路系数
    
    快捷键操作：
    1. 粘贴文字 → 智能提取
    2. 确认无误 → 一键入库
    3. 分析面板 → 决策辅助
    """)

    # 简单统计
    session = get_session()
    try:
        q_count = session.query(Quotation).count()
        c_count = session.query(Customer).count()
        s_count = session.query(Supplier).count()
        r_count = session.query(Route).count()
        st.metric("总记录", q_count)
        st.metric("客户", c_count)
        st.metric("供应商", s_count)
        st.metric("路线", r_count)
    finally:
        session.close()