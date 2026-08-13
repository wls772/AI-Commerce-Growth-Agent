"""
AI Commerce Growth Agent - Excel 导出工具
将所有数据库数据导出为格式化的 Excel 文件
"""

import json
import sqlite3
from pathlib import Path
from datetime import datetime

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter


BASE_DIR = Path(__file__).resolve().parent
DB_DIR = BASE_DIR / "database"
KB_DIR = BASE_DIR / "knowledge"
EXPORT_DIR = BASE_DIR / "exports"


# ==================== 数据库连接 ====================

def get_db_connection(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def query_all(db_path: Path, sql: str, params: tuple = ()) -> list[dict]:
    conn = get_db_connection(db_path)
    try:
        cursor = conn.execute(sql, params)
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


# ==================== Excel 样式 ====================

HEADER_FILL = PatternFill(start_color="2F5496", end_color="2F5496", fill_type="solid")
HEADER_FONT = Font(name="微软雅黑", size=11, bold=True, color="FFFFFF")
CELL_FONT = Font(name="微软雅黑", size=10)
THIN_BORDER = Border(
    left=Side(style="thin", color="D0D0D0"),
    right=Side(style="thin", color="D0D0D0"),
    top=Side(style="thin", color="D0D0D0"),
    bottom=Side(style="thin", color="D0D0D0"),
)
ALT_FILL = PatternFill(start_color="F2F7FB", end_color="F2F7FB", fill_type="solid")


def export_df_to_excel(df: pd.DataFrame, file_path: Path, sheet_name: str = "Sheet1"):
    if df.empty:
        df = pd.DataFrame({"提示": ["暂无数据"]})

    df.to_excel(file_path, sheet_name=sheet_name, index=False, engine="openpyxl")

    wb = load_workbook(file_path)
    ws = wb.active
    max_row = ws.max_row
    max_col = ws.max_column

    # 表头样式
    for col in range(1, max_col + 1):
        cell = ws.cell(row=1, column=col)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER

    # 数据样式
    for row in range(2, max_row + 1):
        for col in range(1, max_col + 1):
            cell = ws.cell(row=row, column=col)
            cell.font = CELL_FONT
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            cell.border = THIN_BORDER
            if row % 2 == 0:
                cell.fill = ALT_FILL

    # 自动列宽
    for col in range(1, max_col + 1):
        max_length = 0
        column_letter = get_column_letter(col)
        for row_cells in ws.iter_rows(min_col=col, max_col=col, values_only=False):
            for cell in row_cells:
                if cell.value:
                    cell_length = len(str(cell.value))
                    if cell_length > max_length:
                        max_length = cell_length
        ws.column_dimensions[column_letter].width = min(max(max_length + 2, 10), 60)

    ws.auto_filter.ref = f"A1:{get_column_letter(max_col)}{max_row}"
    ws.freeze_panes = "A2"
    wb.save(file_path)


# ==================== 数据查询函数 ====================

def get_products() -> list[dict]:
    sql = """SELECT id, name, brand, category, price, original_price,
                    sales, rating, review_count, highlights, source,
                    created_time, updated_time
             FROM products ORDER BY sales DESC"""
    rows = query_all(DB_DIR / "mcp_data.db", sql)
    for r in rows:
        mapping = [
            ("name", "商品名称"), ("brand", "品牌"), ("category", "分类"),
            ("price", "售价"), ("original_price", "原价"), ("sales", "销量"),
            ("rating", "评分"), ("review_count", "评论数"), ("source", "来源"),
            ("created_time", "创建时间"), ("updated_time", "更新时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                r[en] = r.pop(cn)
        if "highlights" in r and r["highlights"]:
            try:
                r["卖点"] = ", ".join(json.loads(r.pop("highlights")))
            except Exception:
                r["卖点"] = r.pop("highlights")
        else:
            r.pop("highlights", None)
    return rows


def get_reviews() -> list[dict]:
    sql = """SELECT r.id, r.product_id, p.name as 商品名称, r.content,
                    r.sentiment, r.sentiment_score, r.keywords,
                    r.likes, r.source, r.created_time
             FROM reviews r
             LEFT JOIN products p ON r.product_id = p.id
             ORDER BY r.created_time DESC"""
    rows = query_all(DB_DIR / "mcp_data.db", sql)
    for r in rows:
        mapping = [
            ("product_id", "商品ID"), ("content", "评论内容"),
            ("sentiment", "情感倾向"), ("sentiment_score", "情感分数"),
            ("keywords", "关键词"), ("likes", "点赞数"),
            ("source", "来源"), ("created_time", "创建时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                val = r.pop(cn)
                if cn == "content" and val and len(str(val)) > 500:
                    r[en] = str(val)[:500] + "..."
                elif cn == "keywords" and val:
                    try:
                        r[en] = ", ".join(json.loads(val))
                    except Exception:
                        r[en] = val
                else:
                    r[en] = val
    return rows


def get_competitors() -> list[dict]:
    sql = """SELECT id, brand, product_name, price, original_price,
                    market_ranking, sales_volume, change_percent,
                    highlights, source, tracked_date
             FROM competitor_tracking
             ORDER BY sales_volume DESC"""
    rows = query_all(DB_DIR / "mcp_data.db", sql)
    for r in rows:
        mapping = [
            ("brand", "品牌"), ("product_name", "产品名称"),
            ("price", "售价"), ("original_price", "原价"),
            ("market_ranking", "市场排名"), ("sales_volume", "销量"),
            ("change_percent", "变化率(%)"), ("source", "来源"),
            ("tracked_date", "追踪日期"),
        ]
        for cn, en in mapping:
            if cn in r:
                r[en] = r.pop(cn)
        if "highlights" in r and r["highlights"]:
            try:
                r["亮点"] = ", ".join(json.loads(r.pop("highlights")))
            except Exception:
                r["亮点"] = r.pop("highlights")
        else:
            r.pop("highlights", None)
    return rows


def get_metric_snapshots() -> list[dict]:
    sql = """SELECT id, snapshot_date, metric_type, metric_name,
                    metric_value, previous_value, change_percent,
                    data_source, created_time
             FROM metric_snapshots
             ORDER BY snapshot_date DESC, metric_type, metric_name"""
    rows = query_all(KB_DIR / "knowledge.db", sql)
    for r in rows:
        mapping = [
            ("snapshot_date", "快照日期"), ("metric_type", "指标类型"),
            ("metric_name", "指标名称"), ("metric_value", "指标值"),
            ("previous_value", "上期值"), ("change_percent", "变化率(%)"),
            ("data_source", "数据来源"), ("created_time", "创建时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                r[en] = r.pop(cn)
        r.pop("id", None)
        if "metadata" in r and r["metadata"]:
            try:
                r["元数据"] = json.dumps(json.loads(r["metadata"]), ensure_ascii=False)[:500]
            except Exception:
                r["元数据"] = str(r["metadata"])[:500]
            r.pop("metadata", None)
    return rows


def get_ad_campaigns() -> list[dict]:
    sql = """SELECT id, campaign_name, platform, date, product,
                    budget, impression, click, cost, conversion, revenue,
                    status, created_time
             FROM ad_campaigns
             ORDER BY cost DESC"""
    rows = query_all(KB_DIR / "knowledge.db", sql)
    for r in rows:
        mapping = [
            ("campaign_name", "活动名称"), ("platform", "平台"),
            ("date", "日期"), ("product", "产品"),
            ("budget", "预算"), ("impression", "曝光量"),
            ("click", "点击量"), ("cost", "花费"),
            ("conversion", "转化数"), ("revenue", "收入"),
            ("status", "状态"), ("created_time", "创建时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                r[en] = r.pop(cn)
        # 计算CTR和ROI
        if r.get("曝光量") and r.get("点击量"):
            r["CTR(%)"] = round(r["点击量"] / max(r["曝光量"], 1) * 100, 2)
        if r.get("花费") and r.get("收入"):
            r["ROI"] = round(r["收入"] / max(r["花费"], 1), 2)
    return rows


def get_ad_materials() -> list[dict]:
    sql = """SELECT id, campaign_id, material_name, material_type,
                    title, description, ctr, cvr, roi,
                    impression, click, conversion, status, created_time
             FROM ad_materials
             ORDER BY impression DESC"""
    rows = query_all(KB_DIR / "knowledge.db", sql)
    for r in rows:
        mapping = [
            ("campaign_id", "活动ID"), ("material_name", "素材名称"),
            ("material_type", "素材类型"), ("title", "标题"),
            ("description", "描述"), ("ctr", "CTR(%)"),
            ("cvr", "CVR(%)"), ("roi", "ROI"),
            ("impression", "曝光量"), ("click", "点击量"),
            ("conversion", "转化数"), ("status", "状态"),
            ("created_time", "创建时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                val = r.pop(cn)
                if cn == "description" and val and len(str(val)) > 300:
                    r[en] = str(val)[:300] + "..."
                else:
                    r[en] = val
    return rows


def get_agent_logs() -> list[dict]:
    sql = """SELECT id, agent_name, task, status, duration_ms,
                    input_summary, output_summary, result_data,
                    error_message, created_time
             FROM agent_execution_logs
             ORDER BY created_time DESC"""
    rows = query_all(KB_DIR / "knowledge.db", sql)
    for r in rows:
        mapping = [
            ("agent_name", "Agent名称"), ("task", "任务"),
            ("status", "状态"), ("duration_ms", "耗时(ms)"),
            ("input_summary", "输入摘要"), ("output_summary", "输出摘要"),
            ("result_data", "结果数据"), ("error_message", "错误信息"),
            ("created_time", "创建时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                val = r.pop(cn)
                if cn in ("input_summary", "output_summary", "result_data") and val and len(str(val)) > 500:
                    r[en] = str(val)[:500] + "..."
                else:
                    r[en] = val
    return rows


def get_alert_rules() -> list[dict]:
    sql = """SELECT id, rule_name, metric_type, condition, threshold,
                    level, enabled, description, created_time
             FROM alert_rules
             ORDER BY created_time DESC"""
    rows = query_all(KB_DIR / "knowledge.db", sql)
    for r in rows:
        mapping = [
            ("rule_name", "规则名称"), ("metric_type", "指标类型"),
            ("condition", "条件"), ("threshold", "阈值"),
            ("level", "严重程度"), ("enabled", "是否启用"),
            ("description", "描述"), ("created_time", "创建时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                r[en] = r.pop(cn)
    return rows


def get_alert_events() -> list[dict]:
    sql = """SELECT id, rule_id, alert_level, metric_type, metric_value,
                    threshold, message, resolved, resolved_time, created_time
             FROM alert_events
             ORDER BY created_time DESC"""
    rows = query_all(KB_DIR / "knowledge.db", sql)
    for r in rows:
        mapping = [
            ("rule_id", "规则ID"), ("alert_level", "告警级别"),
            ("metric_type", "指标类型"), ("metric_value", "当前值"),
            ("threshold", "阈值"), ("message", "告警消息"),
            ("resolved", "是否已解决"), ("resolved_time", "解决时间"),
            ("created_time", "创建时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                r[en] = r.pop(cn)
    return rows


def get_strategy_tasks() -> list[dict]:
    sql = """SELECT id, title, description, priority, status, agent_name,
                    source_insight, action_steps, created_time
             FROM strategy_tasks
             ORDER BY created_time DESC"""
    rows = query_all(KB_DIR / "knowledge.db", sql)
    for r in rows:
        mapping = [
            ("title", "任务标题"), ("description", "描述"),
            ("priority", "优先级"), ("status", "状态"),
            ("agent_name", "Agent"), ("source_insight", "来源洞察"),
            ("created_time", "创建时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                val = r.pop(cn)
                if cn == "description" and val and len(str(val)) > 300:
                    r[en] = str(val)[:300] + "..."
                else:
                    r[en] = val
        if "action_steps" in r and r["action_steps"]:
            try:
                r["执行步骤"] = json.dumps(json.loads(r["action_steps"]), ensure_ascii=False)[:500]
            except Exception:
                r["执行步骤"] = str(r["action_steps"])[:500]
            r.pop("action_steps")
    return rows


def get_daily_reports() -> list[dict]:
    sql = """SELECT id, report_date, sales_data, ad_data, user_data,
                    competitor_data, content, content_type, created_time
             FROM daily_reports
             ORDER BY report_date DESC"""
    rows = query_all(KB_DIR / "knowledge.db", sql)
    for r in rows:
        # 展开 JSON 字段
        for field, prefix in [("sales_data", "销售"), ("ad_data", "广告"),
                              ("user_data", "用户"), ("competitor_data", "竞品")]:
            if field in r and r[field]:
                try:
                    data = json.loads(r[field]) if isinstance(r[field], str) else r[field]
                    if field == "competitor_data":
                        r[f"{prefix}数据"] = json.dumps(data, ensure_ascii=False)[:500]
                    else:
                        for k, v in data.items():
                            r[f"{prefix}_{k}"] = v
                except Exception:
                    pass
                r.pop(field, None)

        mapping = [
            ("report_date", "报告日期"), ("content", "报告内容"),
            ("content_type", "格式"), ("created_time", "创建时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                val = r.pop(cn)
                if cn == "content" and val and len(str(val)) > 1000:
                    r[en] = str(val)[:1000] + "..."
                else:
                    r[en] = val
        r.pop("id", None)
    return rows


def get_growth_plans() -> list[dict]:
    sql = """SELECT id, goal, reason, trigger_source, status, progress,
                    approval_required, approved_time, completed_time,
                    created_time
             FROM growth_plans
             ORDER BY created_time DESC"""
    rows = query_all(KB_DIR / "knowledge.db", sql)
    for r in rows:
        mapping = [
            ("goal", "目标"), ("reason", "背景原因"),
            ("trigger_source", "触发来源"), ("status", "状态"),
            ("progress", "进度(%)"), ("approval_required", "需审批"),
            ("approved_time", "审批时间"), ("completed_time", "完成时间"),
            ("created_time", "创建时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                val = r.pop(cn)
                if cn == "reason" and val and len(str(val)) > 300:
                    r[en] = str(val)[:300] + "..."
                else:
                    r[en] = val
        r.pop("id", None)
        if "tasks" in r and r["tasks"]:
            try:
                r["任务"] = json.dumps(json.loads(r["tasks"]), ensure_ascii=False)[:500]
            except Exception:
                r["任务"] = str(r["tasks"])[:500]
            r.pop("tasks")
    return rows


def get_experiments() -> list[dict]:
    sql = """SELECT id, experiment_name, hypothesis, strategy, metrics,
                    variant_a, variant_b, result, status, winner,
                    confidence, start_time, end_time, created_time
             FROM experiments
             ORDER BY created_time DESC"""
    rows = query_all(KB_DIR / "knowledge.db", sql)
    for r in rows:
        mapping = [
            ("experiment_name", "实验名称"), ("hypothesis", "假设"),
            ("strategy", "策略"), ("metrics", "指标"),
            ("variant_a", "对照组A"), ("variant_b", "实验组B"),
            ("result", "结果"), ("status", "状态"),
            ("winner", "获胜组"), ("confidence", "置信度"),
            ("start_time", "开始时间"), ("end_time", "结束时间"),
            ("created_time", "创建时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                val = r.pop(cn)
                if cn in ("hypothesis", "strategy") and val and len(str(val)) > 200:
                    r[en] = str(val)[:200] + "..."
                elif cn in ("variant_a", "variant_b", "result", "metrics") and val:
                    try:
                        r[en] = json.dumps(json.loads(val) if isinstance(val, str) else val, ensure_ascii=False)[:500]
                    except Exception:
                        r[en] = str(val)[:500]
                else:
                    r[en] = val
        r.pop("id", None)
    return rows


def get_strategy_memory() -> list[dict]:
    sql = """SELECT id, strategy_type, strategy_name, strategy, result,
                    outcome, score, lessons, tags, created_time
             FROM strategy_memory
             ORDER BY created_time DESC"""
    rows = query_all(KB_DIR / "knowledge.db", sql)
    for r in rows:
        mapping = [
            ("strategy_type", "策略类型"), ("strategy_name", "策略名称"),
            ("outcome", "成果"), ("score", "评分"),
            ("created_time", "创建时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                r[en] = r.pop(cn)
        for field, cn in [("strategy", "策略详情"), ("result", "结果数据"),
                          ("lessons", "经验教训"), ("tags", "标签")]:
            if field in r and r[field]:
                try:
                    r[cn] = json.dumps(json.loads(r[field]) if isinstance(r[field], str) else r[field], ensure_ascii=False)[:500]
                except Exception:
                    r[cn] = str(r[field])[:500]
                r.pop(field)
        r.pop("id", None)
    return rows


def get_agent_tasks() -> list[dict]:
    sql = """SELECT id, plan_id, task_name, agent_name, task_type,
                    priority, status, approval_required, approved_by,
                    result_summary, error_message, created_time
             FROM agent_tasks
             ORDER BY created_time DESC"""
    rows = query_all(KB_DIR / "knowledge.db", sql)
    for r in rows:
        mapping = [
            ("plan_id", "计划ID"), ("task_name", "任务名称"),
            ("agent_name", "Agent名称"), ("task_type", "任务类型"),
            ("priority", "优先级"), ("status", "状态"),
            ("approval_required", "需审批"), ("approved_by", "审批人"),
            ("result_summary", "结果摘要"), ("error_message", "错误信息"),
            ("created_time", "创建时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                val = r.pop(cn)
                if cn == "result_summary" and val and len(str(val)) > 500:
                    r[en] = str(val)[:500] + "..."
                else:
                    r[en] = val
        # 处理 input_data/output_data
        for field, cn in [("input_data", "输入数据"), ("output_data", "输出数据")]:
            if field in r and r[field]:
                try:
                    r[cn] = json.dumps(json.loads(r[field]) if isinstance(r[field], str) else r[field], ensure_ascii=False)[:500]
                except Exception:
                    r[cn] = str(r[field])[:500]
                r.pop(field)
        r.pop("id", None)
    return rows


def get_approvals() -> list[dict]:
    sql = """SELECT id, task_id, task_name, approver, decision,
                    comment, risk_level, created_time
             FROM approvals
             ORDER BY created_time DESC"""
    rows = query_all(KB_DIR / "knowledge.db", sql)
    for r in rows:
        mapping = [
            ("task_id", "任务ID"), ("task_name", "任务名称"),
            ("approver", "审批人"), ("decision", "决定"),
            ("comment", "备注"), ("risk_level", "风险等级"),
            ("created_time", "创建时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                val = r.pop(cn)
                if cn == "comment" and val and len(str(val)) > 200:
                    r[en] = str(val)[:200] + "..."
                else:
                    r[en] = val
        r.pop("id", None)
    return rows


def get_knowledge_docs_kb() -> list[dict]:
    sql = """SELECT id, file_name, doc_type, chunk_count, file_size,
                    status, created_time, updated_time
             FROM knowledge_documents
             ORDER BY created_time DESC"""
    rows = query_all(KB_DIR / "knowledge.db", sql)
    for r in rows:
        mapping = [
            ("file_name", "文件名"), ("doc_type", "文档类型"),
            ("chunk_count", "分块数"), ("file_size", "文件大小"),
            ("status", "状态"), ("created_time", "创建时间"),
            ("updated_time", "更新时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                r[en] = r.pop(cn)
        r.pop("id", None)
    return rows


def get_copilot_sessions() -> list[dict]:
    sql = """SELECT id, user_id, title, status, created_at, updated_at
             FROM copilot_sessions
             ORDER BY updated_at DESC"""
    rows = query_all(DB_DIR / "copilot.db", sql)
    for r in rows:
        mapping = [
            ("user_id", "用户ID"), ("title", "标题"),
            ("status", "状态"), ("created_at", "创建时间"),
            ("updated_at", "更新时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                r[en] = r.pop(cn)
    return rows


def get_copilot_messages() -> list[dict]:
    sql = """SELECT id, session_id, role, content, agent_name,
                    token_usage, created_at
             FROM copilot_messages
             ORDER BY created_at ASC"""
    rows = query_all(DB_DIR / "copilot.db", sql)
    for r in rows:
        mapping = [
            ("session_id", "会话ID"), ("role", "角色"),
            ("content", "内容"), ("agent_name", "Agent名称"),
            ("token_usage", "Token用量"), ("created_at", "创建时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                val = r.pop(cn)
                if cn == "content" and val and len(str(val)) > 500:
                    r[en] = str(val)[:500] + "..."
                else:
                    r[en] = val
    return rows


def get_model_configs() -> list[dict]:
    sql = """SELECT id, name, provider, model_name, base_url,
                    temperature, max_tokens, is_default, status,
                    created_at, updated_at
             FROM model_configs"""
    rows = query_all(DB_DIR / "copilot.db", sql)
    for r in rows:
        mapping = [
            ("name", "名称"), ("provider", "提供商"),
            ("model_name", "模型名"), ("base_url", "API地址"),
            ("temperature", "温度参数"), ("max_tokens", "最大Token"),
            ("is_default", "默认模型"), ("status", "状态"),
            ("created_at", "创建时间"), ("updated_at", "更新时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                r[en] = r.pop(cn)
        r.pop("api_key", None)  # 安全起见不导出API Key
    return rows


def get_data_imports() -> list[dict]:
    sql = """SELECT id, file_name, data_type, total_rows, mapped_rows,
                    valid_rows, imported_rows, status, error_message,
                    created_at
             FROM data_imports
             ORDER BY created_at DESC"""
    rows = query_all(DB_DIR / "copilot.db", sql)
    for r in rows:
        mapping = [
            ("file_name", "文件名"), ("data_type", "数据类型"),
            ("total_rows", "总行数"), ("mapped_rows", "映射行数"),
            ("valid_rows", "有效行数"), ("imported_rows", "导入行数"),
            ("status", "状态"), ("error_message", "错误信息"),
            ("created_at", "创建时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                r[en] = r.pop(cn)
        r.pop("mapping_preview", None)
    return rows


def get_knowledge_bases() -> list[dict]:
    sql = """SELECT id, name, description, document_count, created_at
             FROM knowledge_bases"""
    rows = query_all(DB_DIR / "copilot.db", sql)
    for r in rows:
        mapping = [
            ("name", "名称"), ("description", "描述"),
            ("document_count", "文档数"), ("created_at", "创建时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                r[en] = r.pop(cn)
    return rows


def get_kb_documents_copilot() -> list[dict]:
    sql = """SELECT id, kb_id, file_name, file_type, chunk_count,
                    status, error_message, created_at
             FROM knowledge_documents
             ORDER BY created_at DESC"""
    rows = query_all(DB_DIR / "copilot.db", sql)
    for r in rows:
        mapping = [
            ("kb_id", "知识库ID"), ("file_name", "文件名"),
            ("file_type", "文件类型"), ("chunk_count", "分块数"),
            ("status", "状态"), ("error_message", "错误信息"),
            ("created_at", "创建时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                r[en] = r.pop(cn)
    return rows


def get_agent_traces() -> list[dict]:
    sql = """SELECT id, trace_id, agent_name, user_id, tenant_id,
                    input_text, output_text, tokens_input, tokens_output,
                    total_tokens, latency_ms, status, error_message,
                    tools_called, created_time
             FROM agent_traces
             ORDER BY created_time DESC"""
    rows = query_all(DB_DIR / "enterprise.db", sql)
    for r in rows:
        mapping = [
            ("trace_id", "TraceID"), ("agent_name", "Agent名称"),
            ("user_id", "用户ID"), ("tenant_id", "租户ID"),
            ("tokens_input", "输入Token"), ("tokens_output", "输出Token"),
            ("total_tokens", "总Token"), ("latency_ms", "延迟(ms)"),
            ("status", "状态"), ("error_message", "错误信息"),
            ("created_time", "创建时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                r[en] = r.pop(cn)
        # 处理 input_text/output_text
        for field, cn in [("input_text", "输入内容"), ("output_text", "输出内容")]:
            if field in r and r[field]:
                val = r.pop(field)
                if len(str(val)) > 300:
                    r[cn] = str(val)[:300] + "..."
                else:
                    r[cn] = val
        # 处理 tools_called
        if "tools_called" in r and r["tools_called"]:
            try:
                r["调用工具"] = ", ".join(json.loads(r["tools_called"]) if isinstance(r["tools_called"], str) else r["tools_called"])
            except Exception:
                r["调用工具"] = str(r["tools_called"])[:200]
            r.pop("tools_called")
    return rows


def get_llm_usage() -> list[dict]:
    sql = """SELECT id, trace_id, agent_name, model_name, input_tokens,
                    output_tokens, total_tokens, cost_usd, latency_ms,
                    status, user_id, created_time
             FROM llm_usage
             ORDER BY created_time DESC"""
    rows = query_all(DB_DIR / "enterprise.db", sql)
    for r in rows:
        mapping = [
            ("trace_id", "TraceID"), ("agent_name", "Agent名称"),
            ("model_name", "模型名称"), ("input_tokens", "输入Token"),
            ("output_tokens", "输出Token"), ("total_tokens", "总Token"),
            ("cost_usd", "费用(USD)"), ("latency_ms", "延迟(ms)"),
            ("status", "状态"), ("user_id", "用户ID"),
            ("created_time", "创建时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                r[en] = r.pop(cn)
    return rows


def get_prompts() -> list[dict]:
    sql = """SELECT id, agent_name, version, template, description,
                    variables, status, is_current, created_by,
                    created_time, updated_time
             FROM prompts
             ORDER BY created_time DESC"""
    rows = query_all(DB_DIR / "enterprise.db", sql)
    for r in rows:
        mapping = [
            ("agent_name", "Agent名称"), ("version", "版本"),
            ("description", "描述"), ("status", "状态"),
            ("is_current", "是否当前版本"), ("created_by", "创建人"),
            ("created_time", "创建时间"), ("updated_time", "更新时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                r[en] = r.pop(cn)
        # 处理 template 和 variables
        if "template" in r and r["template"]:
            val = r.pop("template")
            r["模板"] = str(val)[:500] + "..." if len(str(val)) > 500 else val
        if "variables" in r and r["variables"]:
            try:
                r["变量"] = ", ".join(json.loads(r["variables"]) if isinstance(r["variables"], str) else r["variables"])
            except Exception:
                r["变量"] = str(r["variables"])[:200]
            r.pop("variables", None)
    return rows


def get_evaluations() -> list[dict]:
    sql = """SELECT id, agent_name, trace_id, user_id, input_text,
                    output_text, score, scoring_type, feedback,
                    evaluated_by, created_time
             FROM evaluation_records
             ORDER BY created_time DESC"""
    rows = query_all(DB_DIR / "enterprise.db", sql)
    for r in rows:
        mapping = [
            ("agent_name", "Agent名称"), ("trace_id", "TraceID"),
            ("user_id", "用户ID"), ("score", "评分"),
            ("scoring_type", "评分类型"), ("feedback", "反馈"),
            ("evaluated_by", "评估人"), ("created_time", "创建时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                val = r.pop(cn)
                if cn == "feedback" and val and len(str(val)) > 300:
                    r[en] = str(val)[:300] + "..."
                else:
                    r[en] = val
        # 处理 input_text/output_text
        for field, cn in [("input_text", "输入内容"), ("output_text", "输出内容")]:
            if field in r and r[field]:
                val = r.pop(field)
                if len(str(val)) > 300:
                    r[cn] = str(val)[:300] + "..."
                else:
                    r[cn] = val
    return rows


def get_audit_logs() -> list[dict]:
    sql = """SELECT id, user_id, action, resource_type, resource_id,
                    old_value, new_value, ip_address, created_time
             FROM audit_logs
             ORDER BY created_time DESC"""
    rows = query_all(DB_DIR / "enterprise.db", sql)
    for r in rows:
        mapping = [
            ("user_id", "用户ID"), ("action", "操作"),
            ("resource_type", "资源类型"), ("resource_id", "资源ID"),
            ("old_value", "旧值"), ("new_value", "新值"),
            ("ip_address", "IP地址"), ("created_time", "创建时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                val = r.pop(cn)
                if val and len(str(val)) > 200:
                    r[en] = str(val)[:200] + "..."
                else:
                    r[en] = val
    return rows


def get_users() -> list[dict]:
    sql = """SELECT id, username, real_name, email, role, status,
                    last_login, created_time
             FROM users
             ORDER BY created_time DESC"""
    rows = query_all(DB_DIR / "enterprise.db", sql)
    for r in rows:
        mapping = [
            ("username", "用户名"), ("real_name", "真实姓名"),
            ("email", "邮箱"), ("role", "角色"),
            ("status", "状态"), ("last_login", "最后登录"),
            ("created_time", "创建时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                r[en] = r.pop(cn)
        r.pop("password_hash", None)
    return rows


def get_predictions() -> list[dict]:
    sql = """SELECT id, type, prediction, confidence, model_version,
                    actual_result, user_id, trace_id, created_time
             FROM predictions
             ORDER BY created_time DESC"""
    rows = query_all(DB_DIR / "prediction.db", sql)
    for r in rows:
        mapping = [
            ("type", "预测类型"), ("prediction", "预测结果"),
            ("confidence", "置信度"), ("model_version", "模型版本"),
            ("actual_result", "实际结果"), ("user_id", "用户ID"),
            ("trace_id", "TraceID"), ("created_time", "创建时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                val = r.pop(cn)
                if cn == "prediction" and val and len(str(val)) > 300:
                    r[en] = str(val)[:300] + "..."
                else:
                    r[en] = val
        r.pop("input_data", None)
    return rows


def get_recommendations() -> list[dict]:
    sql = """SELECT id, source_prediction_id, agent_name, strategy,
                    priority, status, action_items, user_id, created_time
             FROM recommendations
             ORDER BY created_time DESC"""
    rows = query_all(DB_DIR / "prediction.db", sql)
    for r in rows:
        mapping = [
            ("source_prediction_id", "来源预测ID"), ("agent_name", "Agent名称"),
            ("strategy", "策略"), ("priority", "优先级"),
            ("status", "状态"), ("user_id", "用户ID"),
            ("created_time", "创建时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                val = r.pop(cn)
                if cn == "strategy" and val and len(str(val)) > 300:
                    r[en] = str(val)[:300] + "..."
                else:
                    r[en] = val
        if "action_items" in r and r["action_items"]:
            try:
                r["行动项"] = json.dumps(json.loads(r["action_items"]) if isinstance(r["action_items"], str) else r["action_items"], ensure_ascii=False)[:500]
            except Exception:
                r["行动项"] = str(r["action_items"])[:500]
            r.pop("action_items")
    return rows


def get_experiment_results() -> list[dict]:
    sql = """SELECT id, experiment_id, variant, metric, sample_size,
                    value, p_value, lift_percent, confidence,
                    decision, created_time
             FROM experiment_results
             ORDER BY created_time DESC"""
    rows = query_all(DB_DIR / "prediction.db", sql)
    for r in rows:
        mapping = [
            ("experiment_id", "实验ID"), ("variant", "实验组"),
            ("metric", "指标"), ("sample_size", "样本量"),
            ("value", "值"), ("p_value", "P值"),
            ("lift_percent", "提升率(%)"), ("confidence", "置信度"),
            ("decision", "决策"), ("created_time", "创建时间"),
        ]
        for cn, en in mapping:
            if cn in r:
                r[en] = r.pop(cn)
        r.pop("id", None)
    return rows


# ==================== 主导出逻辑 ====================

EXPORT_TASKS = [
    ("商品数据", "products", get_products, "商品列表"),
    ("评论数据", "reviews", get_reviews, "评论列表"),
    ("竞品数据", "competitors", get_competitors, "竞品列表"),
    ("指标趋势", "metrics", get_metric_snapshots, "指标快照"),
    ("广告活动", "ad_campaigns", get_ad_campaigns, "广告活动列表"),
    ("广告素材", "ad_materials", get_ad_materials, "广告素材列表"),
    ("Agent执行日志", "agent_logs", get_agent_logs, "执行日志"),
    ("Agent任务", "agent_tasks", get_agent_tasks, "Agent任务"),
    ("告警规则", "alert_rules", get_alert_rules, "告警规则"),
    ("告警事件", "alert_events", get_alert_events, "告警事件"),
    ("策略任务", "strategy_tasks", get_strategy_tasks, "策略任务"),
    ("运营日报", "daily_reports", get_daily_reports, "运营日报"),
    ("增长计划", "growth_plans", get_growth_plans, "增长计划"),
    ("增长实验", "experiments", get_experiments, "增长实验"),
    ("策略记忆", "strategy_memory", get_strategy_memory, "策略记忆"),
    ("审批记录", "approvals", get_approvals, "审批记录"),
    ("知识库文档(运营)", "knowledge_docs", get_knowledge_docs_kb, "知识文档"),
    ("Copilot会话", "copilot_sessions", get_copilot_sessions, "会话列表"),
    ("Copilot消息", "copilot_messages", get_copilot_messages, "消息列表"),
    ("模型配置", "model_configs", get_model_configs, "模型配置"),
    ("数据导入", "data_imports", get_data_imports, "导入记录"),
    ("知识库(Agent)", "knowledge_bases", get_knowledge_bases, "知识库列表"),
    ("知识文档(Agent)", "kb_documents", get_kb_documents_copilot, "知识文档"),
    ("Agent Trace", "agent_traces", get_agent_traces, "执行轨迹"),
    ("LLM使用记录", "llm_usage", get_llm_usage, "LLM使用"),
    ("Prompt版本", "prompts", get_prompts, "Prompt版本"),
    ("评估记录", "evaluations", get_evaluations, "评估记录"),
    ("审计日志", "audit_logs", get_audit_logs, "审计日志"),
    ("用户信息", "users", get_users, "用户列表"),
    ("预测数据", "predictions", get_predictions, "预测记录"),
    ("推荐数据", "recommendations", get_recommendations, "推荐记录"),
    ("实验结果", "experiment_results", get_experiment_results, "实验结果"),
]


def export_all():
    """导出所有数据为 Excel 文件"""
    EXPORT_DIR.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = EXPORT_DIR / f"export_{timestamp}"
    output_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print("📊 AI Commerce Growth Agent - Excel 数据导出")
    print("=" * 70)
    print(f"\n📁 输出目录: {output_dir}")

    results = []

    for i, (label, filename, data_fn, sheet_name) in enumerate(EXPORT_TASKS, 1):
        print(f"[{i:2d}/{len(EXPORT_TASKS)}] {label}...", end=" ", flush=True)
        try:
            data = data_fn()
            df = pd.DataFrame(data)
            file_path = output_dir / f"{filename}.xlsx"
            export_df_to_excel(df, file_path, sheet_name=sheet_name)
            count = len(data)
            print(f"✅ {count} 条")
            results.append((label, count))
        except Exception as e:
            print(f"❌ 错误: {e}")
            results.append((label, -1))

    print("\n" + "=" * 70)
    print("✅ 导出完成！汇总：")
    print("=" * 70)
    total = 0
    for label, count in results:
        if count >= 0:
            print(f"  ✅ {count:6d} 条  | {label}")
            total += count
        else:
            print(f"  ❌ 失败       | {label}")
    print(f"\n  📊 总计: {total:,} 条记录")
    print(f"\n📁 文件目录: {output_dir}")

    return output_dir


if __name__ == "__main__":
    export_all()