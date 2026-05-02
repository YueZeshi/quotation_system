"""
network_map.py - 欧洲运输网络交互式可视化

基于 folium 生成交互式地图，含：
- 97个欧洲枢纽节点（按类型分色：港口/机场/城市）
- 4,656条OSRM实测路线（按距离着色渐变）
- 点击节点显示详细信息
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

import folium
from folium.plugins import MarkerCluster, Fullscreen
from folium import IFrame
from route_engine import EUROPEAN_HUBS
from database import get_session, RouteEdge
from collections import defaultdict

# 类型颜色映射
TYPE_COLORS = {
    "port": "blue",
    "airport": "green",
    "city": "orange",
    "hub": "red",
}
MEGA_HUBS = {"ROT", "AMS", "ANR", "HAM", "BRE", "FRA", "DUI", "CDG", "BCN", "ALG"}


def build_network_map(selected_codes=None):
    """构建交互式网络地图
    
    Args:
        selected_codes: set/list of hub codes to filter by; 
                        if None or empty, show all hubs
    """
    m = folium.Map(
        location=[52.0, 10.0],
        zoom_start=4,
        control_scale=True,
        tiles="CartoDB positron",
    )
    Fullscreen(position="topright").add_to(m)

    # 读取数据
    session = get_session()
    try:
        edges = list(
            session.query(RouteEdge.from_code, RouteEdge.to_code, RouteEdge.distance_km).all()
        )
    finally:
        session.close()

    # 将 selected_codes 转为 set 以便快速查找
    filter_set = set(selected_codes) if selected_codes else None

    # 计算度数（仅当有筛选时按实际边计算）
    degree = defaultdict(int)
    dist_map = defaultdict(dict)
    for f, t, d in edges:
        if filter_set and (f not in filter_set or t not in filter_set):
            continue
        degree[f] += 1
        degree[t] += 1
        dist_map[f][t] = d
        dist_map[t][f] = d

    # 只取筛选后的距离范围
    filtered_dists = [e[2] for e in edges 
                      if not filter_set or (e[0] in filter_set and e[1] in filter_set)]
    if not filtered_dists:
        filtered_dists = [0, 1]
    d_min, d_max = min(filtered_dists), max(filtered_dists)
    d_range = d_max - d_min or 1

    def dist_color(d):
        """短距绿→长距红渐变"""
        ratio = (d - d_min) / d_range
        r = int(255 * ratio)
        g = int(255 * (1 - ratio))
        return f"#{r:02x}{g:02x}00"

    # ---- 绘制路线（按距离渐变透明度）----
    edge_layer = folium.FeatureGroup(name="📦 Route Edges")
    for f, t, d in edges:
        if filter_set and (f not in filter_set or t not in filter_set):
            continue
        if f not in EUROPEAN_HUBS or t not in EUROPEAN_HUBS:
            continue
        fi = EUROPEAN_HUBS[f]
        ti = EUROPEAN_HUBS[t]
        opacity = max(0.15, 1.0 - (d - d_min) / d_range * 0.7)
        weight = max(0.5, 2.0 - (d - d_min) / d_range * 1.5)
        folium.PolyLine(
            locations=[(fi["lat"], fi["lon"]), (ti["lat"], ti["lon"])],
            color=dist_color(d),
            weight=weight,
            opacity=opacity,
            popup=f"{f} ↔ {t}: {d:.0f} km",
            tooltip=f"{d:.0f} km",
        ).add_to(edge_layer)
    edge_layer.add_to(m)

    # ---- 绘制节点 ----
    node_layer = folium.FeatureGroup(name="🏙️ Hubs")
    marker_cluster = MarkerCluster().add_to(node_layer)

    for code, info in EUROPEAN_HUBS.items():
        # 如果指定了筛选集且当前节点不在其中，跳过
        if filter_set and code not in filter_set:
            continue
        lat, lon = info["lat"], info["lon"]
        name = info.get("name", code)
        country = info.get("country", "")
        typ = info.get("type", "city")
        deg = degree.get(code, 0)
        color = TYPE_COLORS.get(typ, "gray")
        is_mega = code in MEGA_HUBS
        radius = 10 if is_mega else max(5, min(8, deg / 15))

        # 弹出框
        popup_html = f"""
        <div style="min-width:200px">
            <h4>{name} ({code})</h4>
            <p><b>Country:</b> {country}</p>
            <p><b>Type:</b> {typ} | <b>Connections:</b> {deg}/96</p>
            <table style="font-size:11px">
        """
        # 最近的5条路线
        if code in dist_map:
            neighbors = sorted(dist_map[code].items(), key=lambda x: x[1])[:10]
            for nc, nd in neighbors:
                nname = EUROPEAN_HUBS.get(nc, {}).get("name", nc)
                popup_html += f"<tr><td>→ {nc}</td><td>{nname[:20]}</td><td style='text-align:right'>{nd:.0f} km</td></tr>"
        popup_html += "</table></div>"

        iframe = IFrame(popup_html, width=280, height=200)
        popup = folium.Popup(iframe, max_width=300)

        folium.CircleMarker(
            location=[lat, lon],
            radius=radius,
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.8,
            popup=popup,
            tooltip=f"{code} - {name} ({deg} routes)",
        ).add_to(marker_cluster)

    node_layer.add_to(m)

    # ---- 图例层 ----
    legend_html = """
    <div style="position:fixed; bottom:20px; left:20px; z-index:9999; background:white;
                padding:10px; border-radius:5px; box-shadow:0 0 10px rgba(0,0,0,0.3);
                font-family:sans-serif; font-size:12px; min-width:150px">
        <b>🏭 枢纽类型</b><br>
        <span style="color:red">●</span> Mega Hub<br>
        <span style="color:blue">●</span> Port<br>
        <span style="color:green">●</span> Airport<br>
        <span style="color:orange">●</span> City<br><br>
        <b>📏 路线距离</b><br>
        <span style="color:#00ff00">─</span> Short<br>
        <span style="color:#ffff00">─</span> Medium<br>
        <span style="color:#ff0000">─</span> Long<br><br>
        🖱️ Click node for details
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))

    # 图层控制
    folium.LayerControl(position="topright", collapsed=True).add_to(m)

    return m


def get_map_html(selected_codes=None):
    """返回地图的HTML字符串
    
    Args:
        selected_codes: 可选，只显示选中城市的子集
    """
    m = build_network_map(selected_codes)
    return m.get_root().render()


def build_route_map(points, segments=None, place_names=None, route_code=""):
    """构建单条路线迷你地图
    
    Args:
        points: list of hub codes, e.g. ["ROT", "BE2030", "FR95500"]
        segments: list of dicts with "from", "to", "distance_km"
        place_names: dict mapping code to display name
        route_code: 路线代码（可选）
    
    Returns:
        folium.Map 对象
    """
    # 过滤出已知坐标的节点
    known = [(code, EUROPEAN_HUBS[code]) for code in points if code in EUROPEAN_HUBS]
    if not known:
        # 回退到空地图
        m = folium.Map(location=[52.0, 10.0], zoom_start=4, control_scale=True,
                       tiles="CartoDB positron")
        m.add_child(folium.Marker([52.0, 10.0], popup="No known hubs"))
        return m

    lats = [v["lat"] for _, v in known]
    lons = [v["lon"] for _, v in known]
    center_lat = sum(lats) / len(lats)
    center_lon = sum(lons) / len(lons)

    # 自动计算缩放
    max_lat = max(lats)
    min_lat = min(lats)
    max_lon = max(lons)
    min_lon = min(lons)
    lat_pad = max((max_lat - min_lat) * 0.3, 0.5)
    lon_pad = max((max_lon - min_lon) * 0.3, 0.5)

    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=5,
        control_scale=True,
        tiles="CartoDB positron",
    )
    Fullscreen(position="topright").add_to(m)

    # 绘制路线线段
    if segments:
        for seg in segments:
            f_code, t_code = seg["from"], seg["to"]
            if f_code in EUROPEAN_HUBS and t_code in EUROPEAN_HUBS:
                fi = EUROPEAN_HUBS[f_code]
                ti = EUROPEAN_HUBS[t_code]
                dist = seg.get("distance_km", 0)
                method = seg.get("method", "")
                # 判断距离类型
                is_estimated = "geodesic" in method or "estimated" in method
                label_prefix = "≈" if is_estimated else ""
                unit_suffix = " km(估)" if is_estimated else " km"
                popup_text = f"{f_code} → {t_code}: {label_prefix}{dist:.0f}{unit_suffix}" if dist else f"{f_code} → {t_code}"
                tooltip_text = f"🚛 {label_prefix}{dist:.0f}{unit_suffix}" if dist else None
                # 路线用较粗的蓝色线
                folium.PolyLine(
                    locations=[(fi["lat"], fi["lon"]), (ti["lat"], ti["lon"])],
                    color="#1f77b4",
                    weight=4,
                    opacity=0.8,
                    popup=popup_text,
                    tooltip=tooltip_text,
                ).add_to(m)
                # 线段中点添加距离标签
                if dist:
                    mid_lat = (fi["lat"] + ti["lat"]) / 2
                    mid_lon = (fi["lon"] + ti["lon"]) / 2
                    bg = "#fff3cd" if is_estimated else "white"
                    folium.Marker(
                        location=[mid_lat, mid_lon],
                        icon=folium.DivIcon(html=f'<div style="font-size:10px;font-weight:bold;color:#1f77b4;background:{bg};padding:1px 4px;border-radius:4px;border:1px solid #ccc;white-space:nowrap;">🚛 {label_prefix}{dist:.0f}{unit_suffix}</div>'),
                    ).add_to(m)

    # 如果没传 segments 但 points >= 2，自动连直线
    elif len(points) >= 2:
        for i in range(len(points) - 1):
            f_code, t_code = points[i], points[i + 1]
            if f_code in EUROPEAN_HUBS and t_code in EUROPEAN_HUBS:
                fi = EUROPEAN_HUBS[f_code]
                ti = EUROPEAN_HUBS[t_code]
                folium.PolyLine(
                    locations=[(fi["lat"], fi["lon"]), (ti["lat"], ti["lon"])],
                    color="#1f77b4", weight=3, opacity=0.6,
                ).add_to(m)

    # 绘制节点标记
    for i, (code, info) in enumerate(known):
        name = (place_names or {}).get(code, info.get("name", code))
        # 起点: 绿色大圆, 终点: 红色大圆, 中间: 蓝色小圆
        if i == 0:
            icon_color = "green"
            prefix = "🟢 "
        elif i == len(known) - 1:
            icon_color = "red"
            prefix = "🔴 "
        else:
            icon_color = "blue"
            prefix = "🔵 "
        popup_html = f"<b>{prefix}{code}</b><br>{name}<br>类型: {info.get('type', '?')}<br>国家: {info.get('country', '?')}"
        folium.Marker(
            location=[info["lat"], info["lon"]],
            popup=folium.Popup(popup_html, max_width=250),
            tooltip=f"{code} - {name}",
            icon=folium.Icon(color=icon_color, icon="info-sign"),
        ).add_to(m)

    # 添加标题
    title_html = f'<div style="position:absolute;top:10px;left:50px;z-index:1000;background:rgba(255,255,255,0.9);padding:6px 12px;border-radius:6px;font-size:14px;font-weight:bold;">{"🗺️ " + route_code if route_code else "🗺️ 路线示意"}</div>'
    # 添加距离说明（仅在有 segments 时）
    if segments:
        note_html = '<div style="position:absolute;bottom:20px;right:10px;z-index:1000;background:rgba(255,255,255,0.85);padding:4px 8px;border-radius:4px;font-size:11px;color:#555;border:1px solid #ddd;">🚛 标注距离为 OSRM 公路实测<br>线段为示意，非实际道路走向</div>'
        m.get_root().html.add_child(folium.Element(note_html))
    m.get_root().html.add_child(folium.Element(title_html))

    # 自适应边界
    m.fit_bounds([[min_lat - lat_pad, min_lon - lon_pad],
                  [max_lat + lat_pad, max_lon + lon_pad]])

    return m


def get_route_map_html(points, segments=None, place_names=None, route_code=""):
    """返回单条路线迷你地图的HTML字符串
    
    Args:
        points: list of hub codes
        segments: list of dicts with "from", "to", "distance_km"
        place_names: dict mapping code to display name
        route_code: 路线代码
    """
    m = build_route_map(points, segments, place_names, route_code)
    return m.get_root().render()


def get_map_obj(selected_codes=None):
    """返回 folium Map 对象（供 streamlit-folium 使用）"""
    return build_network_map(selected_codes)


def get_route_map_obj(points, segments=None, place_names=None, route_code=""):
    """返回 folium Map 对象（供 streamlit-folium 使用）"""
    return build_route_map(points, segments, place_names, route_code)


if __name__ == "__main__":
    m = build_network_map()
    out = os.path.join(os.path.dirname(__file__), "static", "interactive_network_map.html")
    m.save(out)
    print(f"✅ 交互地图已保存: {out}")