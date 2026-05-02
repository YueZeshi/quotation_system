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
import json
from datetime import date, datetime

from config import LLM_MODEL
from ocr_utils import ocr_image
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
from route_engine import parse_route, estimate_distance_only, EUROPEAN_HUBS
from llm_extractor import extract_quotation
import memory_store
from database import get_fewshot_examples
from analytics import (
    hot_routes, best_supplier_by_route,
    customer_summary, supplier_stats, distance_price_ratio,
)
from i18n import t, t_list, LANGUAGES
from streamlit_folium import st_folium
from network_map import get_map_obj, get_route_map_obj

# ---- 缓存：路线地图生成（folium 很重，避免每次 rerun 重建） ----
@st.cache_resource(ttl=600, show_spinner=False)
def _render_route_map(points_tuple, segments_tuple, pn_dict_str, route_code):
    """缓存版 get_route_map_obj，参数需可哈希"""
    from network_map import get_route_map_obj
    points = list(points_tuple)
    segments = [dict(s) for s in segments_tuple] if segments_tuple else []
    pn_dict = json.loads(pn_dict_str) if pn_dict_str else {}
    return get_route_map_obj(points, segments, pn_dict, route_code)


def _show_route_map(points, segments, pn_dict, route_code, height=400):
    """统一入口：传入列表/字典，内部转成可哈希形式后调用缓存"""
    import json
    pts = tuple(points)
    segs = tuple(tuple(sorted(s.items())) for s in (segments or []))
    pns = json.dumps(pn_dict, ensure_ascii=False, default=str) if pn_dict else ""
    try:
        m = _render_route_map(pts, segs, pns, route_code or "")
        st_folium(m, height=height, use_container_width=True)
    except Exception as e:
        st.caption(f"⚠️ 地图加载失败: {e}")


# ===================== 页面配置 =====================
st.set_page_config(
    page_title=t("app_title"),
    page_icon="🚚",
    layout="wide",
)

# ===================== 初始化数据库 =====================
@st.cache_resource
def init_db():
    create_tables()

init_db()

# --- i18n: 初始化语言 ---
if "lang" not in st.session_state:
    st.session_state.lang = "zh"

# ===================== 辅助函数 =====================

def render_quote_detail(q, session):
    """渲染单条询价记录详情"""
    route = session.query(Route).filter_by(id=q.route_id).first()
    customer = session.query(Customer).filter_by(id=q.customer_id).first()
    supplier = session.query(Supplier).filter_by(id=q.supplier_id).first()

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric(t("price_label"), f"{q.price or 'N/A'} {q.currency or ''}")
        st.caption(t("unit_label", unit=q.price_unit or 'per shipment'))
    with col2:
        st.metric(t("customer_label"), customer.name if customer else "N/A")
        st.metric(t("supplier_label"), supplier.name if supplier else "N/A")
    with col3:
        st.metric(t("route_label"), route.route_code if route else "N/A")
        if route and route.estimated_distance_km:
            st.caption(t("distance_val", d=route.estimated_distance_km))
            if q.price:
                st.caption(t("unit_price_val", p=round(q.price / route.estimated_distance_km, 2)))

    if q.valid_date:
        st.caption(t("valid_expiry", vd=q.valid_date, ed=q.expiry_date or 'N/A'))
    if q.raw_text:
        with st.expander(t("raw_text")):
            st.text(q.raw_text)
    if route and route.place_names_json:
        with st.expander(t("place_details")):
            st.json(route.place_names_json)


# ===================== 主界面 =====================
st.title(t("app_title"))
st.caption(t("llm_db_info", model=LLM_MODEL))

# 路线解析 Tab 默认隐藏（sidebar 开关控制，用 session_state 跨执行同步）
if "show_route_parser" not in st.session_state:
    st.session_state["show_route_parser"] = False
_show_route_parser = st.session_state["show_route_parser"]

_tab_names = [
    t("tab_smart_input"),
    t("tab_manual_input"),
    t("tab_records"),
]
if _show_route_parser:
    _tab_names.append(t("tab_route_parse"))
_tab_names += [
    t("tab_analytics"),
    t("tab_data_mgmt"),
    "🗺️ Network Map",
]

if _show_route_parser:
    tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs(_tab_names)
else:
    tab1, tab2, tab3, tab5, tab6, tab7 = st.tabs(_tab_names)


# ===================== Tab 1: 智能录入 =====================
with tab1:
    st.subheader(t("smart_input_desc"))

    col_left, col_right = st.columns([3, 2])

    with col_left:
        # OCR 图片上传
        ocr_img = st.file_uploader(
            "📷 上传截图 (OCR识别文字)",
            type=["png", "jpg", "jpeg", "bmp", "webp"],
            key="tab1_ocr_img",
            help="上传路线/报价截图，OCR自动识别文字填入下方文本框"
        )
        if ocr_img is not None:
            ocr_key = f"ocr_text_{ocr_img.name}_{ocr_img.size}"
            if ocr_key not in st.session_state:
                from PIL import Image
                try:
                    img = Image.open(ocr_img)
                    ocr_result = ocr_image(img)
                    st.session_state[ocr_key] = ocr_result.get("text", "") if ocr_result else ""
                except Exception as ocr_err:
                    st.session_state[ocr_key] = f"[OCR失败: {ocr_err}]"
            ocr_text = st.session_state[ocr_key]
            with st.expander("📝 OCR识别结果 (点击展开查看/编辑)", expanded=True):
                ocr_edited = st.text_area("OCR文字", value=ocr_text, height=120, key="ocr_edit")
        else:
            ocr_edited = ""

        text_input = st.text_area(
            t("paste_text_placeholder"),
            placeholder=t("smart_input_example"),
            height=200,
            value=ocr_edited if ocr_edited else None,
        )

        if st.button(t("smart_extract"), type="primary"):
            if not text_input.strip():
                st.warning(t("input_empty"))
                st.stop()
            with st.spinner(t("extracting_with_llm")):
                # 从数据库获取历史修正作为 few-shot 示例（空库时返回 []）
                sess_fs = get_session()
                try:
                    examples = get_fewshot_examples(sess_fs)
                except Exception:
                    examples = []
                finally:
                    sess_fs.close()
                # 构建用户偏好提示（无记录时返回空字符串）
                pref_prompt = memory_store.build_preference_prompt()
                extracted = extract_quotation(
                    text_input,
                    fewshot_examples=examples,
                    preference_prompt=pref_prompt
                )

            if "error" in extracted:
                st.error(t("extract_failed", error=extracted['error']))
                if "raw_response" in extracted:
                    st.text(t("raw_response", response=extracted['raw_response'][:500]))
            else:
                st.success(t("extraction_done", confidence=f"{extracted.get('confidence', 0):.0%}"))
                st.session_state["extracted_data"] = extracted
                st.session_state["extracted_raw_input"] = text_input
                st.session_state["extracted_route"] = None
                st.rerun()

    with col_right:
        if "extracted_data" in st.session_state:
            ed = st.session_state["extracted_data"]
            raw_input = st.session_state.get("extracted_raw_input", "")
            st.subheader(t("extract_result"))

            # ===== 可编辑表单（替换原先的 st.json） =====
            with st.form("edit_extracted_form"):
                f_customer = st.text_input(t("customer"), value=ed.get("customer") or "")
                f_route = st.text_input(t("route"), value=ed.get("route_code") or "", help=t("route_format_hint"))
                f_supplier = st.text_input(t("supplier"), value=ed.get("supplier") or "")
                c1, c2, c3 = st.columns(3)
                with c1:
                    f_price = st.number_input(t("price"), value=float(ed["price"]) if ed.get("price") else 0.0, min_value=0.0, format="%.2f")
                with c2:
                    f_currency = st.selectbox(t("currency"), ["EUR", "USD", "CNY", "GBP", "JPY", "HKD", "SGD", "AUD", "CAD", "CHF", "NOK", "SEK"], index=0 if not ed.get("currency") else ["EUR", "USD", "CNY", "GBP", "JPY", "HKD", "SGD", "AUD", "CAD", "CHF", "NOK", "SEK"].index(ed["currency"]) if ed["currency"] in ["EUR", "USD", "CNY", "GBP", "JPY", "HKD", "SGD", "AUD", "CAD", "CHF", "NOK", "SEK"] else 0)
                with c3:
                    price_units = t_list("price_unit_options")
                    unit_val = ed.get("price_unit") or ""
                    unit_idx = price_units.index(unit_val) if unit_val in price_units else 0
                    f_unit = st.selectbox(t("unit"), price_units, index=unit_idx)
                f_valid = st.date_input(t("validity"), value=datetime.strptime(ed["valid_date"], "%Y-%m-%d").date() if ed.get("valid_date") else date.today())
                f_notes = st.text_area(t("remarks"), value=ed.get("notes") or "")

                # 保存按钮
                saved = st.form_submit_button(t("confirm_save"), type="primary")

            # 路线距离预览
            route_code = f_route if saved else (ed.get("route_code") or "")
            if route_code:
                # spinner 在 expander 外，确保解析卡顿时用户能看到反馈而非灰屏
                with st.spinner(t("calculating_distance")):
                    r = parse_route(route_code)
                with st.expander(t("route_distance_preview")):
                    if "error" in r:
                        st.warning(r["error"])
                    else:
                        st.write(t("total_distance_display", km=r.get('total_distance_km', 'N/A'), method=r.get('distance_method', '')))
                        st.write(t("circular_display", icon='✅' if r.get('is_circular') else '❌'))
                        st.json(r.get("place_names", {}))
                        # 路线迷你地图
                        if "points" in r and len(r["points"]) >= 2:
                            try:
                                points = r["points"]
                                segments = r.get("segments", [])
                                pn_list = r.get("place_names", [])
                                if isinstance(pn_list, list) and len(pn_list) == len(points):
                                    pn_dict = dict(zip(points, pn_list))
                                else:
                                    pn_dict = {}
                                _show_route_map(points, segments, pn_dict, r.get("route_code", ""), height=400)
                            except Exception as map_err:
                                st.caption(f"⚠️ 地图加载失败: {map_err}")
                        st.session_state["extracted_route"] = r

            # ===== 保存处理 =====
            if saved:
                if not f_route.strip():
                    st.warning(t("missing_route_code"))
                else:
                    session = get_session()
                    try:
                        route_data = st.session_state.get("extracted_route") or parse_route(f_route)
                        stops_json = str(ed.get("stops", route_data.get("points", [])))
                        place_json = str(route_data.get("place_names", {})) if not isinstance(route_data.get("place_names"), str) else route_data.get("place_names")

                        # 构建最终数据（用户编辑后的值）
                        final_data = {
                            "customer": f_customer,
                            "route_code": f_route,
                            "supplier": f_supplier,
                            "price": f_price if f_price > 0 else None,
                            "currency": f_currency,
                            "price_unit": f_unit,
                            "valid_date": f_valid.strftime("%Y-%m-%d") if f_valid else None,
                            "notes": f_notes,
                        }

                        q = add_quotation(
                            session,
                            customer_name=f_customer,
                            route_code=f_route,
                            supplier_name=f_supplier,
                            price=f_price if f_price > 0 else None,
                            currency=f_currency,
                            price_unit=f_unit or None,
                            valid_date=f_valid,
                            expiry_date=None,
                            raw_text=raw_input,
                            source="llm_extract_edited",
                            route_origin=route_data.get("points", [None])[0] if "points" in route_data else None,
                            route_dest=route_data.get("points", [None])[-1] if "points" in route_data else None,
                            route_stops_json=stops_json,
                            route_distance_km=route_data.get("total_distance_km") if isinstance(route_data, dict) else None,
                            route_distance_method=route_data.get("distance_method") if isinstance(route_data, dict) else None,
                            route_place_names_json=place_json,
                            extracted_json=json.dumps(final_data, ensure_ascii=False),
                        )
                        session.commit()

                        # 记录用户修正偏好（diff追踪）
                        fields_to_track = ["customer", "route_code", "supplier", "price", "currency", "price_unit", "valid_date", "notes"]
                        for fname in fields_to_track:
                            raw_val = ed.get(fname)
                            final_val = final_data.get(fname)
                            memory_store.record_edit(fname, raw_val, final_val, raw_text=raw_input)

                        st.toast(t("saved_record", id=q.id, customer=f_customer, route=f_route))
                        # 清除缓存
                        del st.session_state["extracted_data"]
                        del st.session_state["extracted_raw_input"]
                        if "extracted_route" in st.session_state:
                            del st.session_state["extracted_route"]
                        st.rerun()
                    except Exception as e:
                        session.rollback()
                        st.error(t("entry_failed", e=e))
                    finally:
                        session.close()


# ===================== Tab 2: 手动录入 =====================
with tab2:
    st.subheader(t("tab_manual_input"))

    col_form1, col_form2 = st.columns(2)

    with col_form1:
        customer_options = [t("new_option")] + [c.name for c in list_customers(get_session())]
        customer_sel = st.selectbox(t("customer"), customer_options)
        customer_input = st.text_input(t("new_customer_name"), key="man_cust_name") if customer_sel == t("new_option") else customer_sel

        route_input = st.text_input(t("route_code"), placeholder="ROT--BE2030--FR95500--ROT", key="man_route")
        if route_input and len(route_input) >= 8:
            if st.session_state.get("man_last_route") != route_input:
                st.session_state["man_last_route"] = route_input
                with st.spinner("..."):
                    r = parse_route(route_input)
                if "error" not in r:
                    km = r.get("total_distance_km")
                    info = r.get("distance_method", "")
                    st.info(t("estimated_distance", km=km, info=info))
                    st.session_state["man_route_km"] = km
                    st.session_state["man_route_data"] = r
                else:
                    st.warning(f"⚠️ {r['error']}")
                    st.session_state["man_route_km"] = None
                    st.session_state["man_route_data"] = None
            # 路线迷你地图
            route_data = st.session_state.get("man_route_data")
            if route_data and "points" in route_data and len(route_data["points"]) >= 2:
                show_map = st.checkbox("🗺️ 显示路线地图", key="man_show_map", value=False)
                if show_map:
                    try:
                        points = route_data["points"]
                        segments = route_data.get("segments", [])
                        pn_list = route_data.get("place_names", [])
                        if isinstance(pn_list, list) and len(pn_list) == len(points):
                            pn_dict = dict(zip(points, pn_list))
                        else:
                            pn_dict = {}
                        _show_route_map(points, segments, pn_dict, route_data.get("route_code", ""), height=350)
                    except Exception as map_err:
                        st.caption(f"⚠️ 地图加载失败: {map_err}")
        else:
            st.session_state["man_route_km"] = None
            st.session_state["man_last_route"] = ""
            st.session_state["man_route_data"] = None

    with col_form2:
        supplier_options = [t("new_option")] + [s.name for s in list_suppliers(get_session())]
        supplier_sel = st.selectbox(t("supplier"), supplier_options)
        supplier_input = st.text_input(t("new_supplier_name"), key="man_sup_name") if supplier_sel == t("new_option") else supplier_sel

        price_input = st.number_input(t("price"), min_value=0.0, step=100.0, format="%.2f", key="man_price")
        currency_input = st.selectbox(t("currency"), ["EUR", "USD", "CNY", "GBP"], key="man_currency")
        unit_input = st.selectbox(t("price_unit"), t_list("price_unit_options"), key="man_unit")

        valid_date_input = st.date_input(t("valid_until"), key="man_valid_date")

    raw_text_input = st.text_area(t("raw_text_optional"), placeholder=t("paste_original_text"), height=80, key="man_raw")

    if st.button(t("save_record"), type="primary"):
        if not customer_input or not route_input or not supplier_input or not price_input:
            st.error(t("required_fields_error"))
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
                st.toast(t("saved_record_simple", id=q.id))
                st.rerun()
            except Exception as e:
                session.rollback()
                st.error(t("entry_failed", e=e))
            finally:
                session.close()


# ===================== Tab 3: 记录列表 =====================
with tab3:
    st.subheader(t("record_list_title"))

    # 筛选
    filter_col1, filter_col2, filter_col3 = st.columns(3)
    with filter_col1:
        filter_type = st.selectbox(t("filter_type"), [t("all"), t("by_customer"), t("by_route"), t("by_supplier")], key="list_filter")
    with filter_col2:
        if filter_type == t("by_customer"):
            filter_val = st.selectbox(t("select_customer"), [c.name for c in list_customers(get_session())], key="list_cust")
        elif filter_type == t("by_route"):
            filter_val = st.selectbox(t("select_route"), [r.route_code for r in list_routes(get_session())], key="list_route")
        elif filter_type == t("by_supplier"):
            filter_val = st.selectbox(t("select_supplier"), [s.name for s in list_suppliers(get_session())], key="list_sup")
        else:
            filter_val = None
    with filter_col3:
        show_n = st.slider(t("show_count"), 10, 200, 50, key="list_n")

    # 查询数据
    session = get_session()
    try:
        if filter_type == t("by_customer") and filter_val:
            quotes = query_by_customer(session, filter_val)
        elif filter_type == t("by_route") and filter_val:
            quotes = query_by_route(session, filter_val)
        else:
            quotes = query_all_quotations(session, limit=show_n)

        quotes = quotes[:show_n]

        st.metric(t("record_count"), len(quotes))

        if not quotes:
            st.info(t("no_records"))
        else:
            # 以表格展示
            table_data = []
            for q in quotes:
                route = session.query(Route).filter_by(id=q.route_id).first()
                customer = session.query(Customer).filter_by(id=q.customer_id).first()
                supplier = session.query(Supplier).filter_by(id=q.supplier_id).first()
                table_data.append({
                    "ID": q.id,
                    t("customer"): customer.name if customer else "",
                    t("route"): route.route_code if route else "",
                    t("supplier"): supplier.name if supplier else "",
                    t("price"): f"{q.price} {q.currency}" if q.price else "",
                    t("unit"): q.price_unit or "",
                    t("validity"): str(q.valid_date) if q.valid_date else "",
                    t("distance_col"): route.estimated_distance_km if route else "",
                    t("source_col"): q.source,
                    t("time_col"): str(q.created_at.date()) if q.created_at else "",
                })

            df = pd.DataFrame(table_data)
            st.dataframe(df, use_container_width=True, hide_index=True)

            # 点击查看详情
            if st.button(t("btn_refresh")):
                st.rerun()

            with st.expander(t("view_record_detail")):
                qid = st.number_input("输入记录 ID", min_value=1, step=1, key="detail_qid")
                if st.button(t("view")):
                    q = session.query(Quotation).filter_by(id=qid).first()
                    if q:
                        render_quote_detail(q, session)
                    else:
                        st.warning(t("record_not_found"))
    finally:
        session.close()


# ===================== Tab 4: 路线解析器 =====================
if _show_route_parser:
 with tab4:
    st.subheader(t("route_parser"))

    # 图片上传 OCR 识别
    uploaded_img = st.file_uploader("📷 上传路线截图 (OCR自动识别)", type=["png", "jpg", "jpeg", "bmp", "webp"], key="tab4_ocr_img")
    if uploaded_img is not None:
        from image_route_parser import parse_route_from_image
        from PIL import Image as PIL_Image
        st.image(uploaded_img, caption="已上传图片", width=400)
        if st.button("🔍 OCR识别并解析路线", key="tab4_ocr_btn", type="secondary"):
            with st.spinner("🔄 OCR识别中..."):
                result = parse_route_from_image(uploaded_img)
            if "error" in result:
                st.error(result["error"])
                if result.get("ocr_raw_text"):
                    with st.expander("OCR 原始文本"):
                        st.code(result["ocr_raw_text"])
                        st.code(result.get("ocr_sorted_text", ""))
                        st.code(result.get("ocr_route_text", ""))
            else:
                st.success(f"✅ 识别到路线: **{result.get('ocr_route_text', '')}**")
                with st.expander("OCR 原始识别结果"):
                    st.code(f"原始文本: {result['ocr_raw_text']}\n排序合并: {result.get('ocr_sorted_text', '')}\n提取路线: {result.get('ocr_route_text', '')}")
                # 显示解析结果
                col_a, col_b, col_c = st.columns(3)
                with col_a:
                    st.metric("🚗 陆运总距离", f"{result.get('total_distance_km', 'N/A')} km")
                with col_b:
                    st.metric("📦 段数", len(result.get("segments", [])))
                with col_c:
                    st.metric("🔄 环形", "✅" if result.get("is_circular") else "❌")

                st.subheader("📏 分段距离")
                seg_data = []
                for seg in result.get("segments", []):
                    seg_data.append({
                        t("origin_col"): seg["from"],
                        t("dest_col"): seg["to"],
                        t("road_est_col"): seg.get("distance_km", "N/A"),
                    })
                st.dataframe(pd.DataFrame(seg_data), use_container_width=True, hide_index=True)

                st.subheader("📍 地点识别")
                st.json(result.get("place_names", {}))

                # 迷你地图
                if "points" in result and len(result["points"]) >= 2:
                    try:
                        points = result["points"]
                        segments = result.get("segments", [])
                        pn_list = result.get("place_names", [])
                        if isinstance(pn_list, list) and len(pn_list) == len(points):
                            pn_dict = dict(zip(points, pn_list))
                        else:
                            pn_dict = {}
                        _show_route_map(points, segments, pn_dict, result.get("route_code", ""), height=400)
                    except Exception as map_err:
                        st.caption(f"⚠️ 地图加载失败: {map_err}")

    st.divider()
    st.caption("或手动输入路线代码:")

    test_route = st.text_input(
        t("route_string_input"),
        placeholder="ROT--BE2030--FR95500--ROT",
        value="ROT--BE2030--FR95500--ROT",
        key="tab4_route",
    )

    if st.button(t("parse_route"), type="primary"):
        with st.spinner(t("geocoding")):
            result = parse_route(test_route)

        if "error" in result:
            st.error(result["error"])
        else:
            col_a, col_b, col_c = st.columns(3)
            with col_a:
                st.metric(t("total_distance_road"), f"{result.get('total_distance_km', 'N/A')} km")
            with col_b:
                st.metric(t("segment_count_label"), len(result.get("segments", [])))
            with col_c:
                st.metric(t("circular_label"), "✅" if result.get("is_circular") else "❌")

            st.subheader(t("segment_distances"))
            seg_data = []
            for seg in result.get("segments", []):
                seg_data.append({
                    t("origin_col"): seg["from"],
                    t("dest_col"): seg["to"],
                    t("road_est_col"): seg.get("distance_km", "N/A"),
                })
            st.dataframe(pd.DataFrame(seg_data), use_container_width=True, hide_index=True)

            st.subheader(t("location_recognition"))
            st.json(result.get("place_names", {}))

            # 路线迷你地图
            if "points" in result and len(result["points"]) >= 2:
                try:
                    points = result["points"]
                    segments = result.get("segments", [])
                    pn_list = result.get("place_names", [])
                    if isinstance(pn_list, list) and len(pn_list) == len(points):
                        pn_dict = dict(zip(points, pn_list))
                    else:
                        pn_dict = {}
                    _show_route_map(points, segments, pn_dict, result.get("route_code", ""), height=400)
                except Exception as map_err:
                    st.caption(f"⚠️ 地图加载失败: {map_err}")


# ===================== Tab 5: 数据分析 =====================
with tab5:
    st.subheader(t("tab_analytics"))

    session = get_session()
    try:
        total_count = session.query(Quotation).count()
        if total_count == 0:
            st.warning(t("no_data_for_analysis"))
        else:
            st.metric(t("total_records"), total_count)

            # 热门路线
            with st.expander(t("hot_routes_top10"), expanded=True):
                hr = hot_routes(session, top_n=10)
                if hr:
                    df_hr = pd.DataFrame(hr)
                    st.dataframe(df_hr, use_container_width=True, hide_index=True)
                    if df_hr.shape[0] >= 3:
                        st.bar_chart(df_hr.set_index("route")["count"])
                else:
                    st.info(t("no_data"))

            col_ana1, col_ana2 = st.columns(2)

            with col_ana1:
                with st.expander(t("best_supplier_per_route")):
                    best = best_supplier_by_route(session)
                    if best:
                        for route, suppliers in list(best.items())[:10]:
                            st.write(f"**{route}**")
                            for s in suppliers[:3]:
                                st.write(f"  - {s['supplier']}: {s['price']} {s['currency']} ({s['date']})")
                    else:
                        st.info(t("no_data"))

            with col_ana2:
                with st.expander(t("supplier_quote_stats")):
                    ss = supplier_stats(session)
                    if ss:
                        df_ss = pd.DataFrame(ss)
                        st.dataframe(df_ss, use_container_width=True, hide_index=True)
                    else:
                        st.info(t("no_data"))

            with st.expander(t("dist_vs_price_analysis")):
                dpr = distance_price_ratio(session)
                if dpr:
                    df_dpr = pd.DataFrame(dpr)
                    st.dataframe(df_dpr, use_container_width=True, hide_index=True)
                    if len(dpr) >= 2:
                        chart_data = df_dpr[["distance_km", "avg_price"]].dropna()
                        if not chart_data.empty:
                            st.scatter_chart(
                                chart_data.set_index("distance_km"),
                                x_label=t("distance_km_label"),
                                y_label=t("avg_price_label"),
                            )
                else:
                    st.info(t("no_dist_data"))

            # 客户汇总
            with st.expander(t("customer_inquiry_summary")):
                cs = customer_summary(session)
                if cs:
                    for cust, items in cs.items():
                        st.write(t("customer_count", name=cust, count=len(items)))
                        for item in items[:5]:
                            st.write(f"  - {item['route']} | {item['supplier']} | {item['price']} {item['currency']} | {item['date']}")
                        if len(items) > 5:
                            st.caption(t("more_items", n=len(items)-5))
                else:
                    st.info(t("no_data"))
    finally:
        session.close()


# ===================== Tab 6: 数据管理 =====================
with tab6:
    st.subheader(t("data_management"))
    st.caption(t("deleted_to_backup"))

    session_mgr = get_session()
    try:
        # 统计概览
        col_m1, col_m2, col_m3, col_m4 = st.columns(4)
        with col_m1:
            st.metric(t("record_list_title"), session_mgr.query(Quotation).count())
        with col_m2:
            st.metric(t("route_label"), session_mgr.query(Route).count())
        with col_m3:
            st.metric(t("customer_label"), session_mgr.query(Customer).count())
        with col_m4:
            st.metric(t("supplier_label"), session_mgr.query(Supplier).count())

        # ========== 🔄 备份恢复面板 ==========
        with st.expander(t("backup_and_restore"), expanded=False):
            tab_bak1, tab_bak2, tab_bak3, tab_bak4 = st.tabs(t_list(["bak_quote", "bak_route", "bak_customer", "bak_supplier"]))

            with tab_bak1:
                q_backups = list_backups(session_mgr, QuotationBackup)
                if q_backups:
                    for b in q_backups:
                        col_b1, col_b2 = st.columns([8, 1])
                        with col_b1:
                            st.write(t("backup_quote_row", id=b.original_id, price=b.price, currency=b.currency, deleted_at=b.deleted_at))
                        with col_b2:
                            if st.button("🔄", key=f"restore_q_{b.id}", help=t("restore_record")):
                                restore_quotation(session_mgr, b.id)
                                session_mgr.commit()
                                st.success(t("restored_id", id=b.original_id))
                                st.rerun()
                    if st.button(t("clear_all_backups"), key="clear_q_bak"):
                        clear_backups(session_mgr, QuotationBackup)
                        session_mgr.commit()
                        st.warning(t("cleared_backup"))
                        st.rerun()
                else:
                    st.info(t("no_backups"))

            with tab_bak2:
                r_backups = list_backups(session_mgr, RouteBackup)
                if r_backups:
                    for b in r_backups:
                        col_b1, col_b2 = st.columns([8, 1])
                        with col_b1:
                            st.write(t("backup_route_row", id=b.original_id, route_code=b.route_code, distance=(b.estimated_distance_km or "?"), deleted_at=b.deleted_at))
                        with col_b2:
                            if st.button("🔄", key=f"restore_r_{b.id}", help=t("restore_route")):
                                restore_route(session_mgr, b.id)
                                session_mgr.commit()
                                st.success(t("restored_route", code=b.route_code))
                                st.rerun()
                    if st.button(t("clear_all_backups"), key="clear_r_bak"):
                        clear_backups(session_mgr, RouteBackup)
                        session_mgr.commit()
                        st.warning(t("cleared_route_backup"))
                        st.rerun()
                else:
                    st.info(t("no_backups"))

            with tab_bak3:
                c_backups = list_backups(session_mgr, CustomerBackup)
                if c_backups:
                    for b in c_backups:
                        col_b1, col_b2 = st.columns([8, 1])
                        with col_b1:
                            st.write(t("backup_customer_row", id=b.original_id, name=b.name, deleted_at=b.deleted_at))
                        with col_b2:
                            if st.button("🔄", key=f"restore_c_{b.id}", help=t("restore_customer")):
                                restore_customer(session_mgr, b.id)
                                session_mgr.commit()
                                st.success(t("restored_customer", name=b.name))
                                st.rerun()
                    if st.button(t("clear_all_backups"), key="clear_c_bak"):
                        clear_backups(session_mgr, CustomerBackup)
                        session_mgr.commit()
                        st.warning(t("cleared_customer_backup"))
                        st.rerun()
                else:
                    st.info(t("no_backups"))

            with tab_bak4:
                s_backups = list_backups(session_mgr, SupplierBackup)
                if s_backups:
                    for b in s_backups:
                        col_b1, col_b2 = st.columns([8, 1])
                        with col_b1:
                            st.write(t("backup_customer_row", id=b.original_id, name=b.name, deleted_at=b.deleted_at))
                        with col_b2:
                            if st.button("🔄", key=f"restore_s_{b.id}", help=t("restore_supplier")):
                                restore_supplier(session_mgr, b.id)
                                session_mgr.commit()
                                st.success(t("restored_supplier", name=b.name))
                                st.rerun()
                    if st.button(t("clear_all_backups"), key="clear_s_bak"):
                        clear_backups(session_mgr, SupplierBackup)
                        session_mgr.commit()
                        st.warning(t("cleared_supplier_backup"))
                        st.rerun()
                else:
                    st.info(t("no_backups"))

        # ========== 📋 询价记录 ==========
        with st.expander(t("quotation_records"), expanded=False):
            quotations = session_mgr.query(Quotation).order_by(Quotation.created_at.desc()).limit(200).all()
            if quotations:
                for q in quotations:
                    route = session_mgr.query(Route).filter_by(id=q.route_id).first()
                    customer = session_mgr.query(Customer).filter_by(id=q.customer_id).first()
                    supplier = session_mgr.query(Supplier).filter_by(id=q.supplier_id).first()
                    col_q1, col_q2, col_q3 = st.columns([7, 1, 1])
                    with col_q1:
                        st.write(t("quotation_row", id=q.id, price=q.price, currency=q.currency, customer=customer.name if customer else '?', supplier=supplier.name if supplier else '?', route=route.route_code if route else '?', date=q.created_at))
                    with col_q2:
                        if st.button("✏️", key=f"edit_q_{q.id}", help=t("edit")):
                            st.session_state["edit_q_id"] = q.id
                    with col_q3:
                        if st.button("🗑️", key=f"del_q_{q.id}", help=t("delete_recoverable")):
                            delete_quotation(session_mgr, q.id)
                            session_mgr.commit()
                            st.success(t("deleted_recoverable", id=q.id))
                            st.rerun()

                # 编辑弹窗
                if "edit_q_id" in st.session_state and st.session_state["edit_q_id"]:
                    edit_id = st.session_state["edit_q_id"]
                    edit_obj = session_mgr.query(Quotation).filter_by(id=edit_id).first()
                    if edit_obj:
                        st.divider()
                        st.markdown(f"### {t('edit_quote')} #{edit_id}")
                        with st.form(key="edit_q_form"):
                            new_price = st.number_input(t("price"), value=float(edit_obj.price or 0), step=0.01)
                            new_currency = st.text_input(t("currency_col"), value=edit_obj.currency or "CNY")
                            new_price_unit = st.text_input(t("price_unit"), value=edit_obj.price_unit or "")
                            new_source = st.text_input(t("source_col"), value=edit_obj.source or "")
                            col_f1, col_f2 = st.columns(2)
                            with col_f1:
                                if st.form_submit_button(t("save")):
                                    update_quotation(session_mgr, edit_id, 
                                        price=new_price, currency=new_currency,
                                        price_unit=new_price_unit, source=new_source)
                                    session_mgr.commit()
                                    st.success(t("saved"))
                                    del st.session_state["edit_q_id"]
                                    st.rerun()
                            with col_f2:
                                if st.form_submit_button(t("cancel")):
                                    del st.session_state["edit_q_id"]
                                    st.rerun()
                if len(quotations) >= 200:
                    st.caption(t("show_recent_200"))
            else:
                st.info(t("no_quotes"))

        # ========== 🛣️ 路线 ==========
        with st.expander(t("route_records"), expanded=False):
            routes = list_routes(session_mgr)
            if routes:
                for r in routes:
                    q_count = session_mgr.query(Quotation).filter_by(route_id=r.id).count()
                    col_r1, col_r2, col_r3 = st.columns([7, 1, 1])
                    with col_r1:
                        st.write(t("route_row", id=r.id, route_code=r.route_code, distance=(r.estimated_distance_km or "?"), count=q_count))
                    with col_r2:
                        if st.button("✏️", key=f"edit_r_{r.id}", help=t("edit")):
                            st.session_state["edit_r_id"] = r.id
                    with col_r3:
                        if st.button("🗑️", key=f"del_r_{r.id}", help=t("delete_route_with_records", count=q_count)):
                            delete_route(session_mgr, r.id)
                            session_mgr.commit()
                            st.success(t("deleted_route_recoverable", id=r.id))
                            st.rerun()

                if "edit_r_id" in st.session_state and st.session_state["edit_r_id"]:
                    edit_id = st.session_state["edit_r_id"]
                    edit_obj = session_mgr.query(Route).filter_by(id=edit_id).first()
                    if edit_obj:
                        st.divider()
                        st.markdown(f"### {t('edit_route')} #{edit_id}")
                        with st.form(key="edit_r_form"):
                            new_code = st.text_input(t("route_code_label"), value=edit_obj.route_code or "")
                            new_dist = st.number_input(t("estimated_distance_label"), value=float(edit_obj.estimated_distance_km or 0), step=0.1)
                            col_f1, col_f2 = st.columns(2)
                            with col_f1:
                                if st.form_submit_button(t("save")):
                                    update_route(session_mgr, edit_id,
                                        route_code=new_code, estimated_distance_km=new_dist)
                                    session_mgr.commit()
                                    st.success(t("saved"))
                                    del st.session_state["edit_r_id"]
                                    st.rerun()
                            with col_f2:
                                if st.form_submit_button(t("cancel")):
                                    del st.session_state["edit_r_id"]
                                    st.rerun()
            else:
                st.info(t("no_routes"))

        # ========== 👤 客户 ==========
        with st.expander(t("customer_records"), expanded=False):
            customers = list_customers(session_mgr)
            if customers:
                for c in customers:
                    q_count = session_mgr.query(Quotation).filter_by(customer_id=c.id).count()
                    col_c1, col_c2, col_c3 = st.columns([7, 1, 1])
                    with col_c1:
                        st.write(t("customer_row", id=c.id, name=c.name, count=q_count))
                    with col_c2:
                        if st.button("✏️", key=f"edit_c_{c.id}", help=t("edit")):
                            st.session_state["edit_c_id"] = c.id
                    with col_c3:
                        if st.button("🗑️", key=f"del_c_{c.id}", help=t("delete_customer_with_records", count=q_count)):
                            delete_customer(session_mgr, c.id)
                            session_mgr.commit()
                            st.success(t("deleted_customer_recoverable", name=c.name))
                            st.rerun()

                if "edit_c_id" in st.session_state and st.session_state["edit_c_id"]:
                    edit_id = st.session_state["edit_c_id"]
                    edit_obj = session_mgr.query(Customer).filter_by(id=edit_id).first()
                    if edit_obj:
                        st.divider()
                        st.markdown(f"### {t('edit_customer')} #{edit_id}")
                        with st.form(key="edit_c_form"):
                            new_name = st.text_input(t("name"), value=edit_obj.name or "")
                            new_contact = st.text_input(t("contact_label"), value=edit_obj.contact or "")
                            new_notes = st.text_area(t("remarks"), value=edit_obj.notes or "")
                            col_f1, col_f2 = st.columns(2)
                            with col_f1:
                                if st.form_submit_button(t("save")):
                                    update_customer(session_mgr, edit_id,
                                        name=new_name, contact=new_contact, notes=new_notes)
                                    session_mgr.commit()
                                    st.success(t("saved"))
                                    del st.session_state["edit_c_id"]
                                    st.rerun()
                            with col_f2:
                                if st.form_submit_button(t("cancel")):
                                    del st.session_state["edit_c_id"]
                                    st.rerun()
            else:
                st.info(t("no_customers"))

        # ========== 🚛 供应商 ==========
        with st.expander(t("supplier_records"), expanded=False):
            suppliers = list_suppliers(session_mgr)
            if suppliers:
                for s in suppliers:
                    q_count = session_mgr.query(Quotation).filter_by(supplier_id=s.id).count()
                    col_s1, col_s2, col_s3 = st.columns([7, 1, 1])
                    with col_s1:
                        st.write(t("supplier_row", id=s.id, name=s.name, count=q_count))
                    with col_s2:
                        if st.button("✏️", key=f"edit_s_{s.id}", help=t("edit")):
                            st.session_state["edit_s_id"] = s.id
                    with col_s3:
                        if st.button("🗑️", key=f"del_s_{s.id}", help=t("delete_supplier_with_records", count=q_count)):
                            delete_supplier(session_mgr, s.id)
                            session_mgr.commit()
                            st.success(t("deleted_supplier_recoverable", name=s.name))
                            st.rerun()

                if "edit_s_id" in st.session_state and st.session_state["edit_s_id"]:
                    edit_id = st.session_state["edit_s_id"]
                    edit_obj = session_mgr.query(Supplier).filter_by(id=edit_id).first()
                    if edit_obj:
                        st.divider()
                        st.markdown(f"### {t('edit_supplier')} #{edit_id}")
                        with st.form(key="edit_s_form"):
                            new_name = st.text_input(t("name"), value=edit_obj.name or "")
                            new_contact = st.text_input(t("contact_label"), value=edit_obj.contact or "")
                            new_notes = st.text_area(t("remarks"), value=edit_obj.notes or "")
                            col_f1, col_f2 = st.columns(2)
                            with col_f1:
                                if st.form_submit_button(t("save")):
                                    update_supplier(session_mgr, edit_id,
                                        name=new_name, contact=new_contact, notes=new_notes)
                                    session_mgr.commit()
                                    st.success(t("saved"))
                                    del st.session_state["edit_s_id"]
                                    st.rerun()
                            with col_f2:
                                if st.form_submit_button(t("cancel")):
                                    del st.session_state["edit_s_id"]
                                    st.rerun()
            else:
                st.info(t("no_suppliers"))
    finally:
        session_mgr.close()


# ===================== Tab 7: 网络地图 =====================
with tab7:
    # ---- 🔍 路线数据库检索 ----
    with st.expander("🔍 检索已有路线数据库", expanded=False):
        search_route_code = st.text_input("输入路线代码搜索（支持模糊）", placeholder="ROT--FRA 或部分代码", key="tab7_search")
        col_s1, col_s2 = st.columns([3,1])
        with col_s1:
            if st.button("🔎 搜索路线", key="tab7_search_btn", use_container_width=True):
                sess = get_session()
                try:
                    q = sess.query(Route)
                    if search_route_code:
                        q = q.filter(Route.route_code.ilike(f"%{search_route_code}%"))
                    routes = q.order_by(Route.route_code).limit(50).all()
                    tab7_routes = []
                    for r2 in routes:
                        stops = r2.stops_json if r2.stops_json else []
                        pn = r2.place_names_json if r2.place_names_json else {}
                        tab7_routes.append({
                            "code": r2.route_code, "origin": r2.origin, "dest": r2.destination,
                            "stops": stops, "place_names": pn
                        })
                    st.session_state["tab7_routes"] = tab7_routes
                finally:
                    sess.close()
                if not st.session_state["tab7_routes"]:
                    st.info("未找到匹配路线")
        with col_s2:
            if st.button("🗑️ 清空", key="tab7_clear_btn", use_container_width=True):
                st.session_state.pop("tab7_routes", None)
                st.rerun()
        
        if st.session_state.get("tab7_routes"):
            route_labels = [f"{r['code']}  ({r['origin']}→{r['dest']})" for r in st.session_state["tab7_routes"]]
            sel_idx = st.selectbox("选择路线查看地图", range(len(route_labels)), 
                                   format_func=lambda i: route_labels[i], key="tab7_route_sel")
            selected_route = st.session_state["tab7_routes"][sel_idx]
            st.caption(f"途经 {len(selected_route['stops'])} 个站点")
            st.json(selected_route["place_names"])
            if len(selected_route["stops"]) >= 2:
                try:
                    codes = selected_route["stops"]
                    pn = selected_route["place_names"]
                    # 用 parse_route 获取 segments
                    route_str = "--".join(codes)
                    parsed = parse_route(route_str)
                    segments = parsed.get("segments", [])
                    if not isinstance(pn, dict):
                        pn = {}
                    _show_route_map(codes, segments, pn, selected_route["code"], height=400)
                except Exception as map_err:
                    st.caption(f"⚠️ 地图加载失败: {map_err}")

    # ---- 现有网络地图 ----
    st.subheader("🗺️ 欧洲运输网络可视化")
    
    # 构造城市选择选项： "ROT - Rotterdam (port, Netherlands)" 格式
    hub_options = {f"{code} - {info['name']} ({info.get('type','')}, {info.get('country','')})": code
                   for code, info in sorted(EUROPEAN_HUBS.items(), key=lambda x: x[1]['name'])}
    
    # 用 session_state 记忆选择
    if "selected_hubs" not in st.session_state:
        st.session_state["selected_hubs"] = []
    
    selected_labels = st.multiselect(
        "🏙️ 选择要显示的城市",
        options=list(hub_options.keys()),
        default=st.session_state["selected_hubs"],
        placeholder="点击选择城市（空则不显示地图）...",
    )
    st.session_state["selected_hubs"] = selected_labels
    
    selected_codes = [hub_options[lab] for lab in selected_labels] if selected_labels else []
    
    # 统计信息
    n_selected = len(selected_codes)
    if n_selected == 0:
        st.caption("💡 请在上方选择城市以显示地图")
    else:
        st.caption(f"已选择 {n_selected} 个枢纽")
    
    col1, col2 = st.columns([3, 1])
    
    with col2:
        st.markdown("""
        ### 🏭 图例
        - 🔴 **Mega Hub** (核心枢纽)
        - 🔵 **Port** (港口)
        - 🟢 **Airport** (机场)
        - 🟠 **City** (城市)
        
        ### 📏 路线着色
        - 🟢 短距
        - 🟡 中距
        - 🔴 长距
        
        *点击节点查看详细信息*
        """)
        
        # 静态图切换开关
        use_static = st.checkbox("🖼️ 使用静态地图(快速加载)", value=False)
        # 快速筛选按钮
        st.markdown("##### ⚡ 快速选择")
        col_q1, col_q2 = st.columns(2)
        with col_q1:
            if st.button("🇳🇱 荷比卢", use_container_width=True):
                st.session_state["selected_hubs"] = [k for k, v in hub_options.items() 
                    if v in ("ROT","ANR","AMS","BRU","LGG","ZEE")][:6]
                st.rerun()
        with col_q2:
            if st.button("🇩🇪 德国", use_container_width=True):
                st.session_state["selected_hubs"] = [k for k, v in hub_options.items()
                    if v in ("FRA","HAM","BRE","DUI","MUC","CGN","DUS","HAJ","LEJ","NUE","STR","BER","KSC","MHG","DRE","FMO")][:16]
                st.rerun()
        col_q3, col_q4 = st.columns(2)
        with col_q3:
            if st.button("🇫🇷 法国", use_container_width=True):
                st.session_state["selected_hubs"] = [k for k, v in hub_options.items()
                    if v in ("CDG","LEH","MRS","LYS","LIL","BOD","TLS","NTE","SXB","DIJ","RHE","MPL","URO")][:13]
                st.rerun()
        with col_q4:
            if st.button("🇬🇧 英国", use_container_width=True):
                st.session_state["selected_hubs"] = [k for k, v in hub_options.items()
                    if v in ("FEL","SOU","LHR","LIV","BHX","MAN")][:6]
                st.rerun()
        col_q5, col_q6 = st.columns(2)
        with col_q5:
            if st.button("🇮🇹 意大利", use_container_width=True):
                st.session_state["selected_hubs"] = [k for k, v in hub_options.items()
                    if v in ("GOA","TRS","MIL","ROM","VCE","NAP","BRI","TRN","BLQ","FLR","VRN","PAD","PMO","CTA")][:14]
                st.rerun()
        with col_q6:
            if st.button("🇪🇸 西班牙/葡萄牙", use_container_width=True):
                st.session_state["selected_hubs"] = [k for k, v in hub_options.items()
                    if v in ("BCN","VLC","ALG","MAD","LIS","OPO","BIO","ZAZ","SVQ")][:9]
                st.rerun()
        if st.button("🔄 清空选择", use_container_width=True):
            st.session_state["selected_hubs"] = []
            st.rerun()
    
    with col1:
        if not selected_codes:
            st.info("👆 请在上方选择城市后，地图将自动显示")
        elif use_static:
            st.image("static/europe_transport_network.png", 
                     caption="97节点 × 4,656条OSRM路线 | 欧洲运输网络",
                     use_container_width=True)
        else:
            st.caption("🔄 加载交互地图中... 请稍候")
            from network_map import get_map_obj
            m = get_map_obj(selected_codes)
            st_folium(m, height=750, use_container_width=True)
    
    st.divider()
    col3, col4, col5 = st.columns(3)
    with col3:
        total_nodes = len(selected_codes)
        st.metric("🏙️ 显示节点", str(total_nodes) if total_nodes else "0")
    with col4:
        st.metric("🛤️ 数据来源", "OSRM (Open Source Routing Machine)")
    with col5:
        st.metric("📡 全量数据库", "97节点 / 4,656条路线")


# ===================== 侧边栏信息 =====================
with st.sidebar:
    # --- i18n: 语言选择器 ---
    lang_keys = list(LANGUAGES.keys())
    lang_labels = list(LANGUAGES.values())
    selected_lang = st.selectbox(
        t("lang_selector_label"),
        options=lang_keys,
        format_func=lambda x: LANGUAGES[x],
        index=lang_keys.index(st.session_state.get("lang", "zh")),
        key="lang_selector",
    )
    if selected_lang != st.session_state.get("lang"):
        st.session_state.lang = selected_lang
        st.rerun()
    st.divider()

    # 路线解析 Tab 默认隐藏（sidebar 开关控制，通过 key 绑定 session_state）
    st.checkbox(
        t("show_route_parser", "🔧 显示路线解析器"), value=False, key="show_route_parser",
        help="启用后可在独立 Tab 中上传路线截图进行 OCR 解析"
    )
    st.divider()

    st.header(t("about"))
    st.markdown(f"""
    **{t('system_name')}**
    
    - {t('sidebar_llm', model=LLM_MODEL)}
    - {t('sidebar_db')}
    - {t('sidebar_distance')}
    
    **{t('shortcuts_title')}**：
    {t('shortcut_paste')}
    {t('shortcut_confirm')}
    {t('shortcut_analyze')}
    """)

    # 简单统计
    session = get_session()
    try:
        q_count = session.query(Quotation).count()
        c_count = session.query(Customer).count()
        s_count = session.query(Supplier).count()
        r_count = session.query(Route).count()
        st.metric(t("total_records"), q_count)
        st.metric(t("customer"), c_count)
        st.metric(t("supplier"), s_count)
        st.metric(t("route"), r_count)
    finally:
        session.close()