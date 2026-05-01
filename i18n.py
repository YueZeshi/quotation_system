"""
i18n.py - 三语翻译模块 (zh/en/fr)
用法:
    from i18n import t, t_list, LANGUAGES
    t("key")                # 静态文本
    t("key", name="Bob")    # 动态文本，使用 {name} 占位
    t_list("key")           # 列表类型翻译
"""

LANGUAGES = {
    "zh": "🇨🇳 中文",
    "en": "🇬🇧 English",
    "fr": "🇫🇷 Français",
}

TEXTS = {
    "app_title": {
        "zh": "🚚 物流询价记录系统",
        "en": "🚚 Logistics Quotation System",
        "fr": "🚚 Système de Cotation Logistique",
    },
    "app_subtitle": {
        "zh": "LLM: {model} | 数据库: SQLite",
        "en": "LLM: {model} | Database: SQLite",
        "fr": "LLM: {model} | Base de données: SQLite",
    },
    "tab_smart_entry": {
        "zh": "📝 智能录入 — 粘贴一段文字，AI 自动提取",
        "en": "📝 Smart Entry — Paste text, AI auto-extracts",
        "fr": "📝 Saisie Intelligente — Collez du texte, extraction IA",
    },
    "tab_manual_entry": {
        "zh": "✍️ 手动录入",
        "en": "✍️ Manual Entry",
        "fr": "✍️ Saisie Manuelle",
    },
    "tab_record_list": {
        "zh": "📋 询价记录",
        "en": "📋 Quotation Records",
        "fr": "📋 Enregistrements de Cotation",
    },
    "tab_data_analysis": {
        "zh": "📊 数据分析",
        "en": "📊 Data Analysis",
        "fr": "📊 Analyse de Données",
    },
    "tab_route_parser": {
        "zh": "🗺️ 路线解析器",
        "en": "🗺️ Route Parser",
        "fr": "🗺️ Analyseur d'Itinéraire",
    },
    "tab_data_mgmt": {
        "zh": "⚙️ 数据管理 — 查看/编辑/删除数据库记录",
        "en": "⚙️ Data Management — View/Edit/Delete records",
        "fr": "⚙️ Gestion des Données — Voir/Modifier/Supprimer",
    },
    "save_btn": {
        "zh": "💾 保存",
        "en": "💾 Save",
        "fr": "💾 Enregistrer",
    },
    "cancel_btn": {
        "zh": "❌ 取消",
        "en": "❌ Cancel",
        "fr": "❌ Annuler",
    },
    "refresh_btn": {
        "zh": "🔄 刷新",
        "en": "🔄 Refresh",
        "fr": "🔄 Actualiser",
    },
    "search_btn": {
        "zh": "🔍 智能提取",
        "en": "🔍 Smart Extract",
        "fr": "🔍 Extraire",
    },
    "confirm_save_btn": {
        "zh": "✅ 确认录入",
        "en": "✅ Confirm Save",
        "fr": "✅ Confirmer",
    },
    "parse_route_btn": {
        "zh": "🔍 解析路线",
        "en": "🔍 Parse Route",
        "fr": "🔍 Analyser l'itinéraire",
    },
    "view_btn": {
        "zh": "查看",
        "en": "View",
        "fr": "Voir",
    },
    "sidebar_about": {
        "zh": "ℹ️ 关于",
        "en": "ℹ️ About",
        "fr": "ℹ️ À propos",
    },
    "database_label": {
        "zh": "数据库",
        "en": "Database",
        "fr": "Base de données",
    },
    "distance_label": {
        "zh": "距离",
        "en": "Distance",
        "fr": "Distance",
    },
    "shortcuts_label": {
        "zh": "快捷键操作",
        "en": "Shortcuts",
        "fr": "Raccourcis",
    },
    "shortcut_1": {
        "zh": "粘贴文字 → 智能提取",
        "en": "Paste text → Smart extract",
        "fr": "Coller le texte → Extraction",
    },
    "shortcut_2": {
        "zh": "确认无误 → 一键入库",
        "en": "Verify → One-click save",
        "fr": "Vérifier → Sauvegarder",
    },
    "shortcut_3": {
        "zh": "分析面板 → 决策辅助",
        "en": "Analysis panel → Decision support",
        "fr": "Panneau d'analyse → Aide à la décision",
    },
    "total_records": {
        "zh": "总记录",
        "en": "Total Records",
        "fr": "Total Enregistrements",
    },
    "customers_label": {
        "zh": "客户",
        "en": "Customers",
        "fr": "Clients",
    },
    "suppliers_label": {
        "zh": "供应商",
        "en": "Suppliers",
        "fr": "Fournisseurs",
    },
    "routes_label": {
        "zh": "路线",
        "en": "Routes",
        "fr": "Itinéraires",
    },
    "smart_entry_description": {
        "zh": "📝 智能录入",
        "en": "📝 Smart Entry",
        "fr": "📝 Saisie Intelligente",
    },
    "raw_text_input": {
        "zh": "原始文本（可选）",
        "en": "Raw Text (optional)",
        "fr": "Texte brut (optionnel)",
    },
    "extracting": {
        "zh": "调用 DeepSeek 提取中...",
        "en": "Extracting with DeepSeek...",
        "fr": "Extraction avec DeepSeek...",
    },
    "extract_result": {
        "zh": "提取结果",
        "en": "Extraction Result",
        "fr": "Résultat d'extraction",
    },
    "raw_response_label": {
        "zh": "📄 原始文本",
        "en": "📄 Raw Text",
        "fr": "📄 Texte brut",
    },
    "save_record": {
        "zh": "💾 保存记录",
        "en": "💾 Save Record",
        "fr": "💾 Enregistrer",
    },
    "saved_msg": {
        "zh": "已保存",
        "en": "Saved",
        "fr": "Enregistré",
    },
    "saved_detail": {
        "zh": "✅ 已录入 #{id}",
        "en": "✅ Saved #{id}",
        "fr": "✅ Enregistré #{id}",
    },
    "saved_detail_full": {
        "zh": "✅ 已录入 #{id} — {customer} {route_code}",
        "en": "✅ Saved #{id} — {customer} {route_code}",
        "fr": "✅ Enregistré #{id} — {customer} {route_code}",
    },
    "extract_failed": {
        "zh": "提取失败: {error}",
        "en": "Extraction failed: {error}",
        "fr": "Échec de l'extraction: {error}",
    },
    "extract_confidence": {
        "zh": "提取完成 (置信度: {confidence:.0%})",
        "en": "Extraction complete (confidence: {confidence:.0%})",
        "fr": "Extraction terminée (confiance: {confidence:.0%})",
    },
    "save_failed": {
        "zh": "录入失败: {error}",
        "en": "Save failed: {error}",
        "fr": "Échec de l'enregistrement: {error}",
    },
    "source_label": {
        "zh": "来源",
        "en": "Source",
        "fr": "Source",
    },
    "required_fields_warning": {
        "zh": "客户、路线、供应商、价格 为必填项",
        "en": "Customer, Route, Supplier, Price are required",
        "fr": "Client, Itinéraire, Fournisseur, Prix sont obligatoires",
    },
    "select_customer": {
        "zh": "选择客户",
        "en": "Select Customer",
        "fr": "Sélectionner le client",
    },
    "new_customer_name": {
        "zh": "新客户名称（选「新建」时填写）",
        "en": "New customer name (if 'New' selected)",
        "fr": "Nom du nouveau client (si 'Nouveau')",
    },
    "select_supplier": {
        "zh": "选择供应商",
        "en": "Select Supplier",
        "fr": "Sélectionner le fournisseur",
    },
    "new_supplier_name": {
        "zh": "新供应商名称（选「新建」时填写）",
        "en": "New supplier name (if 'New' selected)",
        "fr": "Nom du nouveau fournisseur (si 'Nouveau')",
    },
    "select_route": {
        "zh": "选择路线",
        "en": "Select Route",
        "fr": "Sélectionner l'itinéraire",
    },
    "route_code": {
        "zh": "路线代码",
        "en": "Route Code",
        "fr": "Code d'itinéraire",
    },
    "price_label": {
        "zh": "价格",
        "en": "Price",
        "fr": "Prix",
    },
    "price_unit": {
        "zh": "价格单位",
        "en": "Price Unit",
        "fr": "Unité de prix",
    },
    "currency_label": {
        "zh": "币种",
        "en": "Currency",
        "fr": "Devise",
    },
    "currency": {
        "zh": "货币",
        "en": "Currency",
        "fr": "Devise",
    },
    "valid_until": {
        "zh": "有效期至",
        "en": "Valid Until",
        "fr": "Valable jusqu'au",
    },
    "notes": {
        "zh": "备注",
        "en": "Notes",
        "fr": "Remarques",
    },
    "route_distance_preview": {
        "zh": "🗺️ 路线距离预览",
        "en": "🗺️ Route Distance Preview",
        "fr": "🗺️ Aperçu de la distance",
    },
    "route_format_hint": {
        "zh": "格式: 起始城市→途经城市→终点城市 (用 → 或 - 分隔)",
        "en": "Format: origin→via→destination (use → or -)",
        "fr": "Format: origine→via→destination (utilisez → ou -)",
    },
    "estimated_distance_km": {
        "zh": "预估距离(km)",
        "en": "Est. Distance (km)",
        "fr": "Distance estimée (km)",
    },
    "geocoding": {
        "zh": "地理编码中... (Nominatim)",
        "en": "Geocoding... (Nominatim)",
        "fr": "Géocodage... (Nominatim)",
    },
    "total_distance_km": {
        "zh": "总距离: **{distance} km** ({method})",
        "en": "Total distance: **{distance} km** ({method})",
        "fr": "Distance totale: **{distance} km** ({method})",
    },
    "is_circular": {
        "zh": "环线: {circular}",
        "en": "Circular: {circular}",
        "fr": "Circulaire: {circular}",
    },
    "segment_distances": {
        "zh": "逐段距离",
        "en": "Segment Distances",
        "fr": "Distances par segment",
    },
    "segment_count": {
        "zh": "段数",
        "en": "Segments",
        "fr": "Segments",
    },
    "location_detail": {
        "zh": "🗺️ 地点详情",
        "en": "🗺️ Location Detail",
        "fr": "🗺️ Détail du lieu",
    },
    "estimated_distance_preview": {
        "zh": "🏷️ 估算距离: **{distance} km** ({info})",
        "en": "🏷️ Est. distance: **{distance} km** ({info})",
        "fr": "🏷️ Distance estimée: **{distance} km** ({info})",
    },
    "record_list_desc": {
        "zh": "📋 询价记录 (Quotation)",
        "en": "📋 Quotation Records",
        "fr": "📋 Enregistrements (Cotation)",
    },
    "search_by_customer": {
        "zh": "👤 客户",
        "en": "👤 Customer",
        "fr": "👤 Client",
    },
    "search_by_route": {
        "zh": "🛣️ 路线",
        "en": "🛣️ Route",
        "fr": "🛣️ Itinéraire",
    },
    "search_by_supplier": {
        "zh": "🚛 供应商",
        "en": "🚛 Supplier",
        "fr": "🚛 Fournisseur",
    },
    "search_by_price": {
        "zh": "💰 价格",
        "en": "💰 Price",
        "fr": "💰 Prix",
    },
    "filter_method": {
        "zh": "筛选方式",
        "en": "Filter Method",
        "fr": "Méthode de filtrage",
    },
    "record_count": {
        "zh": "记录数",
        "en": "Record Count",
        "fr": "Nombre d'enregistrements",
    },
    "total_records_count": {
        "zh": "总记录数",
        "en": "Total Records",
        "fr": "Total des enregistrements",
    },
    "no_records": {
        "zh": "暂无记录",
        "en": "No records",
        "fr": "Aucun enregistrement",
    },
    "no_records_hint": {
        "zh": "暂无记录，请先录入",
        "en": "No records yet, please add some",
        "fr": "Aucun enregistrement, veuillez en ajouter",
    },
    "no_data": {
        "zh": "暂无数据",
        "en": "No data",
        "fr": "Aucune donnée",
    },
    "no_data_hint": {
        "zh": "暂无数据，请先录入一些记录",
        "en": "No data yet, please add records",
        "fr": "Aucune donnée, veuillez ajouter des enregistrements",
    },
    "and_more": {
        "zh": "  ... 还有 {n} 条",
        "en": "  ... and {n} more",
        "fr": "  ... et {n} de plus",
    },
    "showing_recent": {
        "zh": "(仅显示最近200条)",
        "en": "(Showing recent 200)",
        "fr": "(Affichage des 200 récents)",
    },
    "distance_km": {
        "zh": "距离 (km)",
        "en": "Distance (km)",
        "fr": "Distance (km)",
    },
    "unit": {
        "zh": "单位",
        "en": "Unit",
        "fr": "Unité",
    },
    "unit_price_km": {
        "zh": "单价: {price} /km",
        "en": "Unit price: {price} /km",
        "fr": "Prix unitaire: {price} /km",
    },
    "unit_price_default": {
        "zh": "单位: {unit}",
        "en": "Unit: {unit}",
        "fr": "Unité: {unit}",
    },
    "validity": {
        "zh": "有效期",
        "en": "Validity",
        "fr": "Validité",
    },
    "distance_info": {
        "zh": "距离: {distance} km",
        "en": "Distance: {distance} km",
        "fr": "Distance: {distance} km",
    },
    "name_label": {
        "zh": "名称",
        "en": "Name",
        "fr": "Nom",
    },
    "contact_label": {
        "zh": "联系方式",
        "en": "Contact",
        "fr": "Contact",
    },
    "record_id_input": {
        "zh": "输入记录 ID",
        "en": "Enter Record ID",
        "fr": "Entrer l'ID de l'enregistrement",
    },
    "view_detail_expander": {
        "zh": "🔍 查看某条记录详情",
        "en": "🔍 View Record Details",
        "fr": "🔍 Voir les détails",
    },
    "record_not_found": {
        "zh": "未找到该记录",
        "en": "Record not found",
        "fr": "Enregistrement non trouvé",
    },
    "display_count": {
        "zh": "显示数量",
        "en": "Display Count",
        "fr": "Nombre affiché",
    },
    "hot_routes_top10": {
        "zh": "🔥 热门路线 TOP 10",
        "en": "🔥 Hot Routes TOP 10",
        "fr": "🔥 Itinéraires Populaires TOP 10",
    },
    "best_supplier_per_route": {
        "zh": "🏆 各路线最优供应商",
        "en": "🏆 Best Supplier per Route",
        "fr": "🏆 Meilleur Fournisseur par Itinéraire",
    },
    "supplier_price_stats": {
        "zh": "📈 供应商报价统计",
        "en": "📈 Supplier Price Statistics",
        "fr": "📈 Statistiques des Prix par Fournisseur",
    },
    "distance_vs_price": {
        "zh": "🗺️ 距离 vs 价格 分析",
        "en": "🗺️ Distance vs Price Analysis",
        "fr": "🗺️ Analyse Distance vs Prix",
    },
    "avg_price": {
        "zh": "平均价格",
        "en": "Average Price",
        "fr": "Prix moyen",
    },
    "total_distance_road": {
        "zh": "总距离 (公路估算)",
        "en": "Total Distance (Road est.)",
        "fr": "Distance totale (est. routière)",
    },
    "no_distance_data": {
        "zh": "暂无带距离数据的记录",
        "en": "No records with distance data",
        "fr": "Aucun enregistrement avec distance",
    },
    "place_recognition": {
        "zh": "地点识别",
        "en": "Place Recognition",
        "fr": "Reconnaissance de lieu",
    },
    "route_encoding": {
        "zh": "路线编码",
        "en": "Route Encoding",
        "fr": "Codage d'itinéraire",
    },
    "backup_restore": {
        "zh": "🔄 备份记录与恢复",
        "en": "🔄 Backup & Restore",
        "fr": "🔄 Sauvegarde & Restauration",
    },
    "delete_recoverable_hint": {
        "zh": "🔒 删除的记录会先存入备份表，可在下方恢复",
        "en": "🔒 Deleted records go to backup, restorable below",
        "fr": "🔒 Les enregistrements supprimés sont sauvegardés",
    },
    "clear_all_backups_btn": {
        "zh": "🗑️ 清空所有备份",
        "en": "🗑️ Clear All Backups",
        "fr": "🗑️ Vider les sauvegardes",
    },
    "no_backups": {
        "zh": "暂无备份",
        "en": "No backups",
        "fr": "Aucune sauvegarde",
    },
    "backup_row_q": {
        "zh": "原ID #{id} | 💰{price} {currency} | 删除于 {deleted_at}",
        "en": "Orig ID #{id} | 💰{price} {currency} | Deleted {deleted_at}",
        "fr": "ID orig #{id} | 💰{price} {currency} | Supprimé {deleted_at}",
    },
    "backup_row_r": {
        "zh": "原ID #{id} | {route_code} | {distance}km | 删除于 {deleted_at}",
        "en": "Orig ID #{id} | {route_code} | {distance}km | Deleted {deleted_at}",
        "fr": "ID orig #{id} | {route_code} | {distance}km | Supprimé {deleted_at}",
    },
    "backup_row_c": {
        "zh": "原ID #{id} | {name} | 删除于 {deleted_at}",
        "en": "Orig ID #{id} | {name} | Deleted {deleted_at}",
        "fr": "ID orig #{id} | {name} | Supprimé {deleted_at}",
    },
    "deleted_q_msg": {
        "zh": "已删除记录 #{id}，可在备份中恢复",
        "en": "Deleted record #{id}, restorable from backup",
        "fr": "Enregistrement #{id} supprimé, restaurable",
    },
    "deleted_r_msg": {
        "zh": "已删除路线 #{id}，可在备份中恢复",
        "en": "Deleted route #{id}, restorable from backup",
        "fr": "Itinéraire #{id} supprimé, restaurable",
    },
    "deleted_c_msg": {
        "zh": "已删除客户 '{name}'，可在备份中恢复",
        "en": "Deleted customer '{name}', restorable",
        "fr": "Client '{name}' supprimé, restaurable",
    },
    "deleted_s_msg": {
        "zh": "已删除供应商 '{name}'，可在备份中恢复",
        "en": "Deleted supplier '{name}', restorable",
        "fr": "Fournisseur '{name}' supprimé, restaurable",
    },
    "cleared_q_backup": {
        "zh": "已清空询价备份",
        "en": "Cleared quotation backups",
        "fr": "Sauvegardes de cotations vidées",
    },
    "cleared_r_backup": {
        "zh": "已清空路线备份",
        "en": "Cleared route backups",
        "fr": "Sauvegardes d'itinéraires vidées",
    },
    "cleared_c_backup": {
        "zh": "已清空客户备份",
        "en": "Cleared customer backups",
        "fr": "Sauvegardes de clients vidées",
    },
    "cleared_s_backup": {
        "zh": "已清空供应商备份",
        "en": "Cleared supplier backups",
        "fr": "Sauvegardes de fournisseurs vidées",
    },
    "restored_q_msg": {
        "zh": "已恢复 #{id}",
        "en": "Restored #{id}",
        "fr": "Restauré #{id}",
    },
    "restored_r_msg": {
        "zh": "已恢复路线 {route_code}",
        "en": "Restored route {route_code}",
        "fr": "Itinéraire {route_code} restauré",
    },
    "restored_c_msg": {
        "zh": "已恢复客户 {name}",
        "en": "Restored customer {name}",
        "fr": "Client {name} restauré",
    },
    "restored_s_msg": {
        "zh": "已恢复供应商 {name}",
        "en": "Restored supplier {name}",
        "fr": "Fournisseur {name} restauré",
    },
    "edit_quotation_title": {
        "zh": "### ✏️ 编辑询价记录 #{id}",
        "en": "### ✏️ Edit Quotation #{id}",
        "fr": "### ✏️ Modifier Cotation #{id}",
    },
    "edit_route_title": {
        "zh": "### ✏️ 编辑路线 #{id}",
        "en": "### ✏️ Edit Route #{id}",
        "fr": "### ✏️ Modifier Itinéraire #{id}",
    },
    "edit_customer_title": {
        "zh": "### ✏️ 编辑客户 #{id}",
        "en": "### ✏️ Edit Customer #{id}",
        "fr": "### ✏️ Modifier Client #{id}",
    },
    "edit_supplier_title": {
        "zh": "### ✏️ 编辑供应商 #{id}",
        "en": "### ✏️ Edit Supplier #{id}",
        "fr": "### ✏️ Modifier Fournisseur #{id}",
    },
    "customer_row": {
        "zh": "#{id} | {name} | 关联 {count} 条记录",
        "en": "#{id} | {name} | {count} records",
        "fr": "#{id} | {name} | {count} enregistrements",
    },
    "route_row": {
        "zh": "#{id} | {route_code} | {distance}km | 关联 {count} 条记录",
        "en": "#{id} | {route_code} | {distance}km | {count} records",
        "fr": "#{id} | {route_code} | {distance}km | {count} enregistrements",
    },
    "supplier_row": {
        "zh": "#{id} | {name} | 关联 {count} 条记录",
        "en": "#{id} | {name} | {count} records",
        "fr": "#{id} | {name} | {count} enregistrements",
    },
    "customer_query_summary": {
        "zh": "👤 客户询价汇总",
        "en": "👤 Customer Quotation Summary",
        "fr": "👤 Résumé des cotations client",
    },
    "customer_summary_label": {
        "zh": "**{customer}** ({count} 条)",
        "en": "**{customer}** ({count} records)",
        "fr": "**{customer}** ({count} enr.)",
    },
    "customer_section": {
        "zh": "👤 客户 (Customer)",
        "en": "👤 Customers",
        "fr": "👤 Clients",
    },
    "supplier_section": {
        "zh": "🚛 供应商 (Supplier)",
        "en": "🚛 Suppliers",
        "fr": "🚛 Fournisseurs",
    },
    "route_section": {
        "zh": "🛣️ 路线 (Route)",
        "en": "🛣️ Routes",
        "fr": "🛣️ Itinéraires",
    },
    "no_customers": {
        "zh": "暂无客户",
        "en": "No customers",
        "fr": "Aucun client",
    },
    "no_suppliers": {
        "zh": "暂无供应商",
        "en": "No suppliers",
        "fr": "Aucun fournisseur",
    },
    "no_routes": {
        "zh": "暂无路线",
        "en": "No routes",
        "fr": "Aucun itinéraire",
    },
    "raw_response_detail": {
        "zh": "原始响应: {response}",
        "en": "Raw response: {response}",
        "fr": "Réponse brute: {response}",
    },
    "cust_backup_tab": {
        "zh": "👤 客户备份",
        "en": "👤 Customer Backups",
        "fr": "👤 Sauvegardes Clients",
    },
    "sup_backup_tab": {
        "zh": "🚛 供应商备份",
        "en": "🚛 Supplier Backups",
        "fr": "🚛 Sauvegardes Fournisseurs",
    },
    "delete_hint_q": {
        "zh": "🔒 删除的记录会先存入备份表，可在下方恢复",
        "en": "🔒 Deleted records go to backup, restorable below",
        "fr": "🔒 Les enregistrements supprimés sont sauvegardés",
    },
    "delete_hint_r": {
        "zh": "🔒 删除的记录会先存入备份表，可在下方恢复",
        "en": "🔒 Deleted records go to backup, restorable below",
        "fr": "🔒 Les enregistrements supprimés sont sauvegardés",
    },
    "delete_hint_c": {
        "zh": "🔒 删除的记录会先存入备份表，可在下方恢复",
        "en": "🔒 Deleted records go to backup, restorable below",
        "fr": "🔒 Les enregistrements supprimés sont sauvegardés",
    },
    "delete_hint_s": {
        "zh": "🔒 删除的记录会先存入备份表，可在下方恢复",
        "en": "🔒 Deleted records go to backup, restorable below",
        "fr": "🔒 Les enregistrements supprimés sont sauvegardés",
    },
    "language": {
        "zh": "🌐 语言 / Language",
        "en": "🌐 Language",
        "fr": "🌐 Langue",
    },
    "price_units": {
        "zh": ["per shipment", "per km", "per ton", "per m³", "per container", "per pallet"],
        "en": ["per shipment", "per km", "per ton", "per m³", "per container", "per pallet"],
        "fr": ["par expédition", "par km", "par tonne", "par m³", "par conteneur", "par palette"],
    },
    "currencies": {
        "zh": ["CNY", "USD", "EUR", "GBP", "JPY", "KRW"],
        "en": ["CNY", "USD", "EUR", "GBP", "JPY", "KRW"],
        "fr": ["CNY", "USD", "EUR", "GBP", "JPY", "KRW"],
    },
    "filter_methods": {
        "zh": ["按客户", "按路线", "按供应商", "全部"],
        "en": ["By Customer", "By Route", "By Supplier", "All"],
        "fr": ["Par Client", "Par Itinéraire", "Par Fournisseur", "Tous"],
    },
    "about": {
        "zh": "关于",
        "en": "About",
        "fr": "À Propos",
    },
    "all": {
        "zh": "全部",
        "en": "All",
        "fr": "Tout",
    },
    "btn_refresh": {
        "zh": "🔄 刷新",
        "en": "🔄 Refresh",
        "fr": "🔄 Rafraîchir",
    },
    "by_customer": {
        "zh": "按客户",
        "en": "By Customer",
        "fr": "Par Client",
    },
    "by_route": {
        "zh": "按路线",
        "en": "By Route",
        "fr": "Par Itinéraire",
    },
    "by_supplier": {
        "zh": "按供应商",
        "en": "By Supplier",
        "fr": "Par Fournisseur",
    },
    "confidence": {
        "zh": "置信度",
        "en": "Confidence",
        "fr": "Confiance",
    },
    "confirm_save": {
        "zh": "确认保存",
        "en": "Confirm Save",
        "fr": "Confirmer",
    },
    "customer": {
        "zh": "客户",
        "en": "Customer",
        "fr": "Client",
    },
    "customer_label": {
        "zh": "客户",
        "en": "Customer",
        "fr": "Client",
    },
    "distance_method": {
        "zh": "距离计算方式",
        "en": "Distance Method",
        "fr": "Méthode de Distance",
    },
    "edit": {
        "zh": "编辑",
        "en": "Edit",
        "fr": "Modifier",
    },
    "expiry_date": {
        "zh": "到期日",
        "en": "Expiry Date",
        "fr": "Date d'Expiration",
    },
    "extracted_route": {
        "zh": "提取路线",
        "en": "Extracted Route",
        "fr": "Itinéraire Extrait",
    },
    "extracting_with_llm": {
        "zh": "调用 DeepSeek 提取中...",
        "en": "Extracting with DeepSeek...",
        "fr": "Extraction avec DeepSeek...",
    },
    "calculating_distance": {
        "zh": "正在解析路线距离...",
        "en": "Calculating route distance...",
        "fr": "Calcul de la distance...",
    },
    "filter_type": {
        "zh": "筛选方式",
        "en": "Filter Type",
        "fr": "Type de Filtre",
    },
    "lang": {
        "zh": "语言",
        "en": "Language",
        "fr": "Langue",
    },
    "man_route_km": {
        "zh": "手动输入(km)",
        "en": "Manual Input (km)",
        "fr": "Saisie Manuelle (km)",
    },
    "name": {
        "zh": "名称",
        "en": "Name",
        "fr": "Nom",
    },
    "paste_original_text": {
        "zh": "粘贴原始沟通记录...",
        "en": "Paste original chat record...",
        "fr": "Collez le texte original...",
    },
    "paste_text_placeholder": {
        "zh": "粘贴聊天记录 / 邮件内容 / 任何格式的询价文字",
        "en": "Paste chat / email / any quote text",
        "fr": "Collez chat / email / texte de devis",
    },
    "place_details": {
        "zh": "地点详情",
        "en": "Place Details",
        "fr": "Détails du Lieu",
    },
    "place_names": {
        "zh": "地名",
        "en": "Place Names",
        "fr": "Noms de Lieux",
    },
    "points": {
        "zh": "途经点",
        "en": "Waypoints",
        "fr": "Points de Passage",
    },
    "price": {
        "zh": "价格",
        "en": "Price",
        "fr": "Prix",
    },
    "price_unit_options": {
        "zh": ["per shipment", "per kg", "per ton", "per pallet", "per TEU", "per FEU", "per m³", "per container", "per load", "per ldm", "per km", "per piece"],
        "en": ["per shipment", "per kg", "per ton", "per pallet", "per TEU", "per FEU", "per m³", "per container", "per load", "per ldm", "per km", "per piece"],
        "fr": ["par envoi", "par kg", "par tonne", "par palette", "par TEU", "par FEU", "par m³", "par conteneur", "par chargement", "par mld", "par km", "par pièce"],
    },
    "system_name": {
        "zh": "物流询价记录系统 v1.0",
        "en": "Logistics Quotation System v1.0",
        "fr": "Système de Cotation Logistique v1.0",
    },
    "sidebar_llm": {
        "zh": "LLM: {model}",
        "en": "LLM: {model}",
        "fr": "LLM: {model}",
    },
    "sidebar_db": {
        "zh": "数据库: SQLite",
        "en": "Database: SQLite",
        "fr": "Base de données: SQLite",
    },
    "sidebar_distance": {
        "zh": "距离: Nominatim + 公路系数",
        "en": "Distance: Nominatim + Road Factor",
        "fr": "Distance: Nominatim + Coefficient Routier",
    },
    "shortcuts_title": {
        "zh": "快捷键操作",
        "en": "Quick Actions",
        "fr": "Raccourcis",
    },
    "shortcut_paste": {
        "zh": "1. 粘贴文字 → 智能提取",
        "en": "1. Paste text → AI Extraction",
        "fr": "1. Coller le texte → Extraction IA",
    },
    "shortcut_confirm": {
        "zh": "2. 确认无误 → 一键入库",
        "en": "2. Confirm → One-click Save",
        "fr": "2. Confirmer → Sauvegarde",
    },
    "shortcut_analyze": {
        "zh": "3. 分析面板 → 决策辅助",
        "en": "3. Analytics → Decision Support",
        "fr": "3. Analyse → Aide à la décision",
    },
    "avg_price_label": {
        "zh": "平均价格",
        "en": "Avg Price",
        "fr": "Prix moyen",
    },
    "backup_restore": {
        "zh": "备份记录与恢复",
        "en": "Backup & Restore",
        "fr": "Sauvegarde et restauration",
    },
    "best_supplier_per_route": {
        "zh": "各路线最优供应商",
        "en": "Best Supplier per Route",
        "fr": "Meilleur fournisseur par itinéraire",
    },
    "cancel": {
        "zh": "取消",
        "en": "Cancel",
        "fr": "Annuler",
    },
    "clear_all_backup": {
        "zh": "清空所有备份",
        "en": "Clear All Backup",
        "fr": "Vider toutes les sauvegardes",
    },
    "cleared_customer_backup": {
        "zh": "已清空客户备份",
        "en": "Cleared customer backup",
        "fr": "Sauvegarde des clients vidée",
    },
    "cleared_quotation_backup": {
        "zh": "已清空询价备份",
        "en": "Cleared quotation backup",
        "fr": "Sauvegarde des devis vidée",
    },
    "cleared_route_backup": {
        "zh": "已清空路线备份",
        "en": "Cleared route backup",
        "fr": "Sauvegarde des itinéraires vidée",
    },
    "cleared_supplier_backup": {
        "zh": "已清空供应商备份",
        "en": "Cleared supplier backup",
        "fr": "Sauvegarde des fournisseurs vidée",
    },
    "customer_backup_tab": {
        "zh": "客户备份",
        "en": "Customer Backup",
        "fr": "Sauvegarde des clients",
    },
    "customer_query_summary": {
        "zh": "客户询价汇总",
        "en": "Customer Query Summary",
        "fr": "Résumé des demandes clients",
    },
    "customer_records_expander": {
        "zh": "客户 (Customer)",
        "en": "Customers",
        "fr": "Clients",
    },
    "data_mgmt_desc": {
        "zh": "数据管理 — 查看/编辑/删除数据库记录",
        "en": "Data Management — View/Edit/Delete Records",
        "fr": "Gestion des données — Voir/Modifier/Supprimer",
    },
    "delete_customer_with_records": {
        "zh": "删除客户及其 {count} 条关联记录",
        "en": "Delete customer and {count} related records",
        "fr": "Supprimer le client et {count} enregistrements liés",
    },
    "delete_recoverable": {
        "zh": "删除(可恢复)",
        "en": "Delete (recoverable)",
        "fr": "Supprimer (réversible)",
    },
    "delete_route_with_records": {
        "zh": "删除路线及其 {count} 条关联记录",
        "en": "Delete route and {count} related records",
        "fr": "Supprimer l'itinéraire et {count} enregistrements liés",
    },
    "delete_supplier_with_records": {
        "zh": "删除供应商及其 {count} 条关联记录",
        "en": "Delete supplier and {count} related records",
        "fr": "Supprimer le fournisseur et {count} enregistrements liés",
    },
    "deleted_customer_with_backup": {
        "zh": "已删除客户 '{name}'，可在备份中恢复",
        "en": "Deleted customer '{name}', recoverable from backup",
        "fr": "Client '{name}' supprimé, récupérable",
    },
    "deleted_quotation_with_backup": {
        "zh": "已删除记录 #{id}，可在备份中恢复",
        "en": "Deleted record #{id}, recoverable from backup",
        "fr": "Enregistrement #{id} supprimé, récupérable",
    },
    "deleted_route_with_backup": {
        "zh": "已删除路线 #{id}，可在备份中恢复",
        "en": "Deleted route #{id}, recoverable from backup",
        "fr": "Itinéraire #{id} supprimé, récupérable",
    },
    "deleted_supplier_with_backup": {
        "zh": "已删除供应商 '{name}'，可在备份中恢复",
        "en": "Deleted supplier '{name}', recoverable from backup",
        "fr": "Fournisseur '{name}' supprimé, récupérable",
    },
    "destination": {
        "zh": "终点",
        "en": "Destination",
        "fr": "Destination",
    },
    "distance_col": {
        "zh": "距离",
        "en": "Distance",
        "fr": "Distance",
    },
    "distance_km_label": {
        "zh": "距离 (km)",
        "en": "Distance (km)",
        "fr": "Distance (km)",
    },
    "distance_vs_price": {
        "zh": "距离 vs 价格 分析",
        "en": "Distance vs Price Analysis",
        "fr": "Analyse Distance vs Prix",
    },
    "edit_customer": {
        "zh": "编辑客户",
        "en": "Edit Customer",
        "fr": "Modifier le client",
    },
    "edit_quotation": {
        "zh": "编辑询价记录",
        "en": "Edit Quotation",
        "fr": "Modifier le devis",
    },
    "edit_route": {
        "zh": "编辑路线",
        "en": "Edit Route",
        "fr": "Modifier l'itinéraire",
    },
    "edit_supplier": {
        "zh": "编辑供应商",
        "en": "Edit Supplier",
        "fr": "Modifier le fournisseur",
    },
    "enter_route_string": {
        "zh": "输入路线字符串",
        "en": "Enter route string",
        "fr": "Entrez la chaîne d'itinéraire",
    },
    "missing_route_code": {
        "zh": "⚠️ 未识别到路线信息，请手动输入路线编码",
        "en": "⚠️ No route detected, please enter route code manually",
        "fr": "⚠️ Aucun itinéraire détecté, veuillez saisir le code d'itinéraire",
    },
    "entry_failed": {
        "zh": "录入失败: {e}",
        "en": "Entry failed: {e}",
        "fr": "Saisie échouée: {e}",
    },
    "estimated_distance": {
        "zh": "估算距离",
        "en": "Estimated Distance",
        "fr": "Distance estimée",
    },
    "extract_failed": {
        "zh": "提取失败: {error}",
        "en": "Extraction failed: {error}",
        "fr": "Extraction échouée: {error}",
    },
    "geocoding_in_progress": {
        "zh": "地理编码中... (Nominatim)",
        "en": "Geocoding... (Nominatim)",
        "fr": "Géocodage... (Nominatim)",
    },
    "hot_routes_top10": {
        "zh": "热门路线 TOP 10",
        "en": "Hot Routes TOP 10",
        "fr": "Itinéraires populaires TOP 10",
    },
    "no_backup": {
        "zh": "暂无备份",
        "en": "No backup",
        "fr": "Aucune sauvegarde",
    },
    "no_customers": {
        "zh": "暂无客户",
        "en": "No customers",
        "fr": "Aucun client",
    },
    "no_data_hint": {
        "zh": "暂无数据，请先录入一些记录",
        "en": "No data yet, please add some records",
        "fr": "Aucune donnée, veuillez ajouter des enregistrements",
    },
    "no_distance_data": {
        "zh": "暂无带距离数据的记录",
        "en": "No records with distance data",
        "fr": "Aucun enregistrement avec distance",
    },
    "no_records": {
        "zh": "暂无记录",
        "en": "No records",
        "fr": "Aucun enregistrement",
    },
    "no_records_hint": {
        "zh": "暂无记录，请先录入",
        "en": "No records yet, please add some",
        "fr": "Aucun enregistrement, veuillez en ajouter",
    },
    "no_routes": {
        "zh": "暂无路线",
        "en": "No routes",
        "fr": "Aucun itinéraire",
    },
    "no_suppliers": {
        "zh": "暂无供应商",
        "en": "No suppliers",
        "fr": "Aucun fournisseur",
    },
    "origin": {
        "zh": "起点",
        "en": "Origin",
        "fr": "Origine",
    },
    "parse_route": {
        "zh": "解析路线",
        "en": "Parse Route",
        "fr": "Analyser l'itinéraire",
    },
    "place_recognition": {
        "zh": "地点识别",
        "en": "Place Recognition",
        "fr": "Reconnaissance de lieux",
    },
    "quotation_backup_tab": {
        "zh": "询价备份",
        "en": "Quotation Backup",
        "fr": "Sauvegarde des devis",
    },
    "quotation_records_expander": {
        "zh": "询价记录 (Quotation)",
        "en": "Quotation Records",
        "fr": "Enregistrements de devis",
    },
    "record_count": {
        "zh": "记录数",
        "en": "Records",
        "fr": "Enregistrements",
    },
    "record_not_found": {
        "zh": "未找到该记录",
        "en": "Record not found",
        "fr": "Enregistrement non trouvé",
    },
    "restore_this_customer": {
        "zh": "恢复此客户",
        "en": "Restore this customer",
        "fr": "Restaurer ce client",
    },
    "restore_this_record": {
        "zh": "恢复此记录",
        "en": "Restore this record",
        "fr": "Restaurer cet enregistrement",
    },
    "restore_this_route": {
        "zh": "恢复此路线",
        "en": "Restore this route",
        "fr": "Restaurer cet itinéraire",
    },
    "restore_this_supplier": {
        "zh": "恢复此供应商",
        "en": "Restore this supplier",
        "fr": "Restaurer ce fournisseur",
    },
    "restored": {
        "zh": "已恢复",
        "en": "Restored",
        "fr": "Restauré",
    },
    "road_estimated_km": {
        "zh": "公路估算(km)",
        "en": "Road Est. (km)",
        "fr": "Est. routière (km)",
    },
    "route_backup_tab": {
        "zh": "路线备份",
        "en": "Route Backup",
        "fr": "Sauvegarde des itinéraires",
    },
    "route_parser": {
        "zh": "路线解析器",
        "en": "Route Parser",
        "fr": "Analyseur d'itinéraire",
    },
    "route_records_expander": {
        "zh": "路线 (Route)",
        "en": "Routes",
        "fr": "Itinéraires",
    },
    "save": {
        "zh": "保存",
        "en": "Save",
        "fr": "Sauvegarder",
    },
    "saved": {
        "zh": "已保存",
        "en": "Saved",
        "fr": "Sauvegardé",
    },
    "segment_distances": {
        "zh": "逐段距离",
        "en": "Segment Distances",
        "fr": "Distances par segment",
    },
    "show_recent_200": {
        "zh": "(仅显示最近200条)",
        "en": "(Showing latest 200)",
        "fr": "(Affichage des 200 derniers)",
    },
    "source_col": {
        "zh": "来源",
        "en": "Source",
        "fr": "Source",
    },
    "straight_line_km": {
        "zh": "直线(km)",
        "en": "Straight Line (km)",
        "fr": "Ligne droite (km)",
    },
    "supplier_backup_tab": {
        "zh": "供应商备份",
        "en": "Supplier Backup",
        "fr": "Sauvegarde des fournisseurs",
    },
    "supplier_price_stats": {
        "zh": "供应商报价统计",
        "en": "Supplier Price Stats",
        "fr": "Statistiques des prix fournisseurs",
    },
    "supplier_records_expander": {
        "zh": "供应商 (Supplier)",
        "en": "Suppliers",
        "fr": "Fournisseurs",
    },
    "time_col": {
        "zh": "时间",
        "en": "Time",
        "fr": "Temps",
    },
    "total_distance_road": {
        "zh": "总距离 (公路估算)",
        "en": "Total Distance (Road Est.)",
        "fr": "Distance totale (est. routière)",
    },
    "total_records": {
        "zh": "总记录数",
        "en": "Total Records",
        "fr": "Total des enregistrements",
    },
    "view_record_detail": {
        "zh": "查看某条记录详情",
        "en": "View Record Details",
        "fr": "Voir les détails",
    },

    "raw_text": {
        "zh": "原始文本",
        "en": "Raw Text",
        "fr": "Texte Brut",
    },
    "raw_text_optional": {
        "zh": "原始文本（可选）",
        "en": "Raw Text (optional)",
        "fr": "Texte Brut (optionnel)",
    },
    "record_list_title": {
        "zh": "记录列表",
        "en": "Record List",
        "fr": "Liste des Enregistrements",
    },
    "remarks": {
        "zh": "备注",
        "en": "Remarks",
        "fr": "Remarques",
    },
    "required_fields_error": {
        "zh": "客户、路线、供应商、价格 为必填项",
        "en": "Customer, Route, Supplier, Price are required",
        "fr": "Client, Itinéraire, Fournisseur, Prix sont requis",
    },
    "route": {
        "zh": "路线",
        "en": "Route",
        "fr": "Itinéraire",
    },
    "route_label": {
        "zh": "路线",
        "en": "Route",
        "fr": "Itinéraire",
    },
    "segments": {
        "zh": "航段",
        "en": "Segments",
        "fr": "Segments",
    },
    "show_count": {
        "zh": "显示数量",
        "en": "Show Count",
        "fr": "Afficher le Nombre",
    },
    "smart_extract": {
        "zh": "🔍 提取询价信息",
        "en": "🔍 Extract Quote Info",
        "fr": "🔍 Extraire les Infos",
    },
    "smart_input_desc": {
        "zh": "📝 智能录入",
        "en": "📝 Smart Entry",
        "fr": "📝 Saisie Intelligente",
    },
    "stops": {
        "zh": "经停点",
        "en": "Stopovers",
        "fr": "Escales",
    },
    "supplier": {
        "zh": "供应商",
        "en": "Supplier",
        "fr": "Fournisseur",
    },
    "supplier_label": {
        "zh": "供应商",
        "en": "Supplier",
        "fr": "Fournisseur",
    },
    "tab_analytics": {
        "zh": "📊 数据分析",
        "en": "📊 Analytics",
        "fr": "📊 Analyses",
    },
    "tab_manual_input": {
        "zh": "✍️ 手动录入",
        "en": "✍️ Manual Entry",
        "fr": "✍️ Saisie Manuelle",
    },
    "tab_records": {
        "zh": "📋 记录列表",
        "en": "📋 Records",
        "fr": "📋 Enregistrements",
    },
    "tab_route_parse": {
        "zh": "🗺️ 路线解析",
        "en": "🗺️ Route Parse",
        "fr": "🗺️ Analyse d'Itinéraire",
    },
    "tab_smart_input": {
        "zh": "📝 智能录入",
        "en": "📝 Smart Entry",
        "fr": "📝 Saisie Intelligente",
    },
    "valid_date": {
        "zh": "有效期",
        "en": "Valid Date",
        "fr": "Date de Validité",
    },
    "view": {
        "zh": "查看",
        "en": "View",
        "fr": "Voir",
    },
    "币种": {
        "zh": "币种",
        "en": "Currency",
        "fr": "Devise",
    },
    "新供应商名称（选「新建」时填写）": {
        "zh": "新供应商名称（选「新建」时填写）",
        "en": "新供应商名称（选「新建」时填写）",
        "fr": "新供应商名称（选「新建」时填写）",
    },
    "新客户名称（选「新建」时填写）": {
        "zh": "新客户名称（选「新建」时填写）",
        "en": "新客户名称（选「新建」时填写）",
        "fr": "新客户名称（选「新建」时填写）",
    },
    "有效期至": {
        "zh": "有效期至",
        "en": "Valid Until",
        "fr": "Valable Jusqu'à",
    },
    "来源": {
        "zh": "来源",
        "en": "Source",
        "fr": "Source",
    },
    "联系方式": {
        "zh": "联系方式",
        "en": "Contact",
        "fr": "Contact",
    },
    "路线编码": {
        "zh": "路线编码",
        "en": "Route Code",
        "fr": "Code Itinéraire",
    },
    "输入记录 ID": {
        "zh": "输入记录 Id",
        "en": "输入记录 Id",
        "fr": "输入记录 Id",
    },
    "预估距离(km)": {
        "zh": "预估距离(Km)",
        "en": "预估距离(Km)",
        "fr": "预估距离(Km)",
    },
    "lang_selector_label": {
        "zh": "🌐 语言",
        "en": "🌐 Language",
        "fr": "🌐 Langue",
    },
    "llm_db_info": {
        "zh": "LLM: {model} | 数据库: SQLite",
        "en": "LLM: {model} | Database: SQLite",
        "fr": "LLM: {model} | Base de données: SQLite",
    },
    "bak_quote": {
        "zh": "📋 询价备份",
        "en": "📋 Quote Backup",
        "fr": "📋 Sauvegarde devis",
    },
    "bak_route": {
        "zh": "🛣️ 路线备份",
        "en": "🛣️ Route Backup",
        "fr": "🛣️ Sauvegarde itinéraire",
    },
    "bak_customer": {
        "zh": "👤 客户备份",
        "en": "👤 Customer Backup",
        "fr": "👤 Sauvegarde client",
    },
    "bak_supplier": {
        "zh": "🚛 供应商备份",
        "en": "🚛 Supplier Backup",
        "fr": "🚛 Sauvegarde fournisseur",
    },
    "app_title": {
        "zh": "物流询价记录系统",
        "en": "Logistics Quotation System",
        "fr": "Système de devis logistique",
    },
    "smart_input_example": {
        "zh": "示例：\n客户ABC问了一下 ROT--BE2030--FR95500--ROT从ROT到FR95500...\nA: 650EUR/UNIT\nB: 350EUR/UNIT",
        "en": "Example:\nCustomer ABC asked ROT--BE2030--FR95500--ROT from ROT to FR95500...\nA: 650EUR/UNIT\nB: 350EUR/UNIT",
        "fr": "Exemple :\nClient ABC a demandé ROT--BE2030--FR95500--ROT de ROT à FR95500...\nA: 650EUR/UNIT\nB: 350EUR/UNIT",
    },
    "raw_response": {
        "zh": "原始响应: {response}",
        "en": "Raw response: {response}",
        "fr": "Réponse brute : {response}",
    },
    "extraction_done": {
        "zh": "提取完成 (置信度: {confidence})",
        "en": "Extraction done (confidence: {confidence})",
        "fr": "Extraction terminée (confiance : {confidence})",
    },
    "total_distance_display": {
        "zh": "总距离: **{km} km** ({method})",
        "en": "Total distance: **{km} km** ({method})",
        "fr": "Distance totale : **{km} km** ({method})",
    },
    "circular_display": {
        "zh": "环线: {icon}",
        "en": "Circular: {icon}",
        "fr": "Circuit : {icon}",
    },
    "unknown_customer": {
        "zh": "未知客户",
        "en": "Unknown Customer",
        "fr": "Client inconnu",
    },
    "unknown_route": {
        "zh": "未知路线",
        "en": "Unknown Route",
        "fr": "Itinéraire inconnu",
    },
    "unknown_supplier": {
        "zh": "未知供应商",
        "en": "Unknown Supplier",
        "fr": "Fournisseur inconnu",
    },
    "saved_record": {
        "zh": "✅ 已录入 #{id} — {customer} {route}",
        "en": "✅ Saved #{id} — {customer} {route}",
        "fr": "✅ Enregistré #{id} — {customer} {route}",
    },
    "new_option": {
        "zh": "(新建)",
        "en": "(New)",
        "fr": "(Nouveau)",
    },
    "new_customer_name": {
        "zh": "新客户名称（选「新建」时填写）",
        "en": "New customer name (fill when selecting 'New')",
        "fr": "Nouveau nom client (à remplir si 'Nouveau')",
    },
    "new_supplier_name": {
        "zh": "新供应商名称（选「新建」时填写）",
        "en": "New supplier name (fill when selecting 'New')",
        "fr": "Nouveau nom fournisseur (à remplir si 'Nouveau')",
    },
    "dist_calc_failed": {
        "zh": "⚠️ {info}",
        "en": "⚠️ {info}",
        "fr": "⚠️ {info}",
    },
    "valid_until": {
        "zh": "有效期至",
        "en": "Valid Until",
        "fr": "Valable jusqu'au",
    },
    "saved_record_simple": {
        "zh": "✅ 已录入 #{id}",
        "en": "✅ Saved #{id}",
        "fr": "✅ Enregistré #{id}",
    },
    "distance_col": {
        "zh": "距离(km)",
        "en": "Dist(km)",
        "fr": "Dist(km)",
    },
    "source_col": {
        "zh": "来源",
        "en": "Source",
        "fr": "Source",
    },
    "time_col": {
        "zh": "时间",
        "en": "Time",
        "fr": "Temps",
    },
    "route_string_input": {
        "zh": "输入路线字符串",
        "en": "Enter route string",
        "fr": "Entrer la chaîne d'itinéraire",
    },
    "geocoding": {
        "zh": "地理编码中... (Nominatim)",
        "en": "Geocoding... (Nominatim)",
        "fr": "Géocodage... (Nominatim)",
    },
    "total_distance_road": {
        "zh": "总距离 (公路估算)",
        "en": "Total Distance (Road Est.)",
        "fr": "Distance totale (Est. routière)",
    },
    "segment_count_label": {
        "zh": "段数",
        "en": "Segments",
        "fr": "Segments",
    },
    "circular_label": {
        "zh": "环线",
        "en": "Circular",
        "fr": "Circuit",
    },
    "origin_col": {
        "zh": "起点",
        "en": "Origin",
        "fr": "Origine",
    },
    "dest_col": {
        "zh": "终点",
        "en": "Destination",
        "fr": "Destination",
    },
    "straight_line_col": {
        "zh": "直线(km)",
        "en": "Line(km)",
        "fr": "Ligne(km)",
    },
    "road_est_col": {
        "zh": "公路估算(km)",
        "en": "Road Est.(km)",
        "fr": "Est.routière(km)",
    },
    "customer_count": {
        "zh": "**{name}** ({count} 条)",
        "en": "**{name}** ({count} records)",
        "fr": "**{name}** ({count} enregistrements)",
    },
    "backup_quote_row": {
        "zh": "原ID #{id} | 💰{price} {currency} | 删除于 {deleted_at}",
        "en": "OrigID #{id} | 💰{price} {currency} | Deleted at {deleted_at}",
        "fr": "ID d'origine #{id} | 💰{price} {currency} | Supprimé le {deleted_at}",
    },
    "backup_route_row": {
        "zh": "原ID #{id} | {code} | {dist:.1f}km | 删除于 {deleted_at}",
        "en": "OrigID #{id} | {code} | {dist:.1f}km | Deleted at {deleted_at}",
        "fr": "ID d'origine #{id} | {code} | {dist:.1f}km | Supprimé le {deleted_at}",
    },
    "backup_name_row": {
        "zh": "原ID #{id} | {name} | 删除于 {deleted_at}",
        "en": "OrigID #{id} | {name} | Deleted at {deleted_at}",
        "fr": "ID d'origine #{id} | {name} | Supprimé le {deleted_at}",
    },
    "quotation_row": {
        "zh": "#{id} | 💰{price} {currency} | 👤{customer} | 🚛{supplier} | 🛣️{route} | {date}",
        "en": "#{id} | 💰{price} {currency} | 👤{customer} | 🚛{supplier} | 🛣️{route} | {date}",
        "fr": "#{id} | 💰{price} {currency} | 👤{customer} | 🚛{supplier} | 🛣️{route} | {date}",
    },
    "currency_col": {
        "zh": "币种",
        "en": "Currency",
        "fr": "Devise",
    },
    "route_code_label": {
        "zh": "路线编码",
        "en": "Route Code",
        "fr": "Code itinéraire",
    },
    "estimated_distance_label": {
        "zh": "预估距离(km)",
        "en": "Est. Distance(km)",
        "fr": "Dist. estimée(km)",
    },
    "route_row": {
        "zh": "#{id} | {code} | {dist:.1f}km | 关联 {count} 条记录",
        "en": "#{id} | {code} | {dist:.1f}km | {count} records",
        "fr": "#{id} | {code} | {dist:.1f}km | {count} enregistrements",
    },
    "customer_row": {
        "zh": "#{id} | {name} | 关联 {count} 条记录",
        "en": "#{id} | {name} | {count} records",
        "fr": "#{id} | {name} | {count} enregistrements",
    },
    "supplier_row": {
        "zh": "#{id} | {name} | 关联 {count} 条记录",
        "en": "#{id} | {name} | {count} records",
        "fr": "#{id} | {name} | {count} enregistrements",
    },
    "contact_label": {
        "zh": "联系方式",
        "en": "Contact",
        "fr": "Contact",
    },
    "backup_and_restore": {
        "zh": "🔄 备份恢复",
        "en": "🔄 Backup & Restore",
        "fr": "🔄 Sauvegarde et restauration",
    },
    "clear_all_backups": {
        "zh": "清空所有备份",
        "en": "Clear All Backups",
        "fr": "Vider toutes les sauvegardes",
    },
    "cleared_backup": {
        "zh": "已清空所有备份记录",
        "en": "All backup records cleared",
        "fr": "Tous les enregistrements de sauvegarde effacés",
    },
    "customer_inquiry_summary": {
        "zh": "客户询价汇总",
        "en": "Customer Inquiry Summary",
        "fr": "Résumé des demandes client",
    },
    "customer_records": {
        "zh": "👤 客户记录",
        "en": "👤 Customer Records",
        "fr": "👤 Enregistrements client",
    },
    "data_management": {
        "zh": "数据管理",
        "en": "Data Management",
        "fr": "Gestion des données",
    },
    "deleted_to_backup": {
        "zh": "删除的记录将移至备份区",
        "en": "Deleted records go to backup",
        "fr": "Les enregistrements supprimés vont dans la sauvegarde",
    },
    "dist_vs_price_analysis": {
        "zh": "距离-价格分析",
        "en": "Distance-Price Analysis",
        "fr": "Analyse distance-prix",
    },
    "edit_quote": {
        "zh": "编辑报价",
        "en": "Edit Quote",
        "fr": "Modifier le devis",
    },
    "location_recognition": {
        "zh": "📍 地址识别",
        "en": "📍 Location Recognition",
        "fr": "📍 Reconnaissance d'adresse",
    },
    "no_data_for_analysis": {
        "zh": "暂无数据进行分析",
        "en": "No data for analysis",
        "fr": "Aucune donnée à analyser",
    },
    "no_dist_data": {
        "zh": "暂无距离数据",
        "en": "No distance data",
        "fr": "Aucune donnée de distance",
    },
    "no_quotes": {
        "zh": "暂无报价记录",
        "en": "No quotation records",
        "fr": "Aucun enregistrement de devis",
    },
    "quotation_records": {
        "zh": "📋 询价记录",
        "en": "📋 Quotation Records",
        "fr": "📋 Enregistrements de devis",
    },
    "restore_customer": {
        "zh": "恢复客户",
        "en": "Restore Customer",
        "fr": "Restaurer le client",
    },
    "restore_record": {
        "zh": "恢复记录",
        "en": "Restore Record",
        "fr": "Restaurer l'enregistrement",
    },
    "restore_route": {
        "zh": "恢复路线",
        "en": "Restore Route",
        "fr": "Restaurer l'itinéraire",
    },
    "restore_supplier": {
        "zh": "恢复供应商",
        "en": "Restore Supplier",
        "fr": "Restaurer le fournisseur",
    },
    "route_records": {
        "zh": "🛣️ 路线记录",
        "en": "🛣️ Route Records",
        "fr": "🛣️ Enregistrements d'itinéraire",
    },
    "supplier_quote_stats": {
        "zh": "供应商报价统计",
        "en": "Supplier Quote Statistics",
        "fr": "Statistiques des devis fournisseur",
    },
    "supplier_records": {
        "zh": "🚛 供应商记录",
        "en": "🚛 Supplier Records",
        "fr": "🚛 Enregistrements fournisseur",
    },
}


def t(key, lang=None, **kwargs):
    """获取当前语言的翻译文本，支持格式化参数"""
    if lang is None:
        try:
            import streamlit as st
            lang = st.session_state.get("lang", "zh")
        except Exception:
            lang = "zh"

    text = TEXTS.get(key, {}).get(lang)
    if text is None:
        text = TEXTS.get(key, {}).get("en") or TEXTS.get(key, {}).get("zh", key)

    if kwargs:
        text = text.format(**kwargs)
    return text


import json as _json

def t_list(key, lang=None):
    """获取列表类型的翻译（如价格单位选项）。

    支持：
    - 字符串 key: 从 TEXTS 查找，兼容 JSON 字符串格式
    - 列表: 逐个翻译每个元素
    """
    if lang is None:
        try:
            import streamlit as st
            lang = st.session_state.get("lang", "zh")
        except Exception:
            lang = "zh"

    # 列表 -> 逐个翻译
    if isinstance(key, list):
        return [t_list(k, lang) for k in key]

    val = TEXTS.get(key, {}).get(lang, TEXTS.get(key, {}).get("zh", []))
    # 兼容 JSON 字符串格式（仅当字符串以 [ 或 { 开头时尝试解析）
    if isinstance(val, str) and val and val[0] in ('[', '{'):
        try:
            val = _json.loads(val)
        except Exception:
            pass  # 非 JSON 字符串，保持原样
    return val