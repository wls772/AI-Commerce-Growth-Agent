"""
Data Center API - 数据中心接口
提供：Excel 上传、字段映射、数据校验、入库、触发分析
"""

import json
import tempfile
import time
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel

from services.excel_parser import excel_parser
from services.field_mapper import field_mapper
from services.data_validator import data_validator
from database.copilot_models import copilot_db
from app.logger import logger

router = APIRouter(prefix="/data-center", tags=["数据中心"])

UPLOAD_DIR = Path(__file__).parent.parent / "data" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


# ==================== 请求/响应模型 ====================

class FieldMappingItem(BaseModel):
    excel_column: str
    standard_field: str
    confidence: float = 1.0


class ApplyMappingRequest(BaseModel):
    import_id: str
    data_type: str
    mappings: list[FieldMappingItem]


class ImportDataRequest(BaseModel):
    import_id: str
    data_type: str
    auto_trigger_analysis: bool = True


# ==================== 文件上传与解析 ====================

@router.post(
    "/upload",
    summary="上传 Excel 文件",
    description="上传并解析 Excel/CSV 文件，返回数据预览和自动识别的字段映射",
)
async def upload_file(file: UploadFile = File(...)):
    """
    上传并解析文件

    返回：
    - 文件信息
    - Sheet 列表
    - 数据预览
    - 自动识别的数据类型和字段映射建议
    """
    if not file:
        raise HTTPException(status_code=400, detail="请上传文件")

    # 检查文件类型
    filename = file.filename or "unknown"
    ext = Path(filename).suffix.lower()
    if ext not in (".xlsx", ".xls", ".csv"):
        raise HTTPException(status_code=400, detail="仅支持 .xlsx, .xls, .csv 文件")

    # 保存文件
    import_id = str(uuid.uuid4())
    file_path = UPLOAD_DIR / f"{import_id}{ext}"

    with open(file_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)

    try:
        # 解析文件
        parse_result = excel_parser.parse_file(str(file_path))

        # 获取主 Sheet 数据
        main_sheet = parse_result["sheets"][0]["name"] if parse_result["sheets"] else None
        main_df = parse_result["sheets_data"].get(main_sheet) if main_sheet else None

        # 自动检测数据类型和字段映射
        detected_types = []
        auto_mapping = []
        if main_df is not None and len(main_df) > 0:
            detected_types = excel_parser.detect_data_type(main_df)
            auto_mapping = field_mapper.auto_map(list(main_df.columns))

        # 创建导入记录
        copilot_db.add_import_record(
            import_id=import_id,
            file_name=filename,
            data_type=detected_types[0]["data_type"] if detected_types else "unknown",
            mapping_preview=json.dumps(auto_mapping, ensure_ascii=False),
        )

        return {
            "code": 0,
            "data": {
                "import_id": import_id,
                "file_name": filename,
                "file_size": parse_result["file_size"],
                "sheets": parse_result["sheets"],
                "preview": parse_result["preview"],
                "detected_types": detected_types[:3],
                "auto_mapping": auto_mapping,
                "recommended_type": detected_types[0]["data_type"] if detected_types else "sales",
            },
        }

    except Exception as e:
        logger.error(f"[DataCenter] 文件解析失败: {str(e)}")
        # 清理文件
        if file_path.exists():
            file_path.unlink()
        raise HTTPException(status_code=500, detail=f"文件解析失败: {str(e)}")


# ==================== 字段映射 ====================

@router.post(
    "/map-fields",
    summary="字段映射",
    description="确认或调整字段映射关系",
)
async def map_fields(request: ApplyMappingRequest):
    """
    应用字段映射

    Returns:
        映射结果和校验预览
    """
    try:
        # 获取导入记录
        record = copilot_db.get_import_record(request.import_id)
        if not record:
            raise HTTPException(status_code=404, detail="导入记录不存在")

        # 获取文件路径
        file_name = record["file_name"]
        ext = Path(file_name).suffix.lower()
        file_path = UPLOAD_DIR / f"{request.import_id}{ext}"

        if not file_path.exists():
            raise HTTPException(status_code=404, detail="源文件不存在")

        # 重新解析文件
        parse_result = excel_parser.parse_file(str(file_path))
        main_sheet = parse_result["sheets"][0]["name"]
        main_df = parse_result["sheets_data"][main_sheet]

        # 应用映射
        mapping_list = [m.dict() for m in request.mappings]
        mapped_df = field_mapper.apply_mapping(main_df, mapping_list)

        # 执行数据校验
        validation = data_validator.validate(
            mapped_df,
            data_type=request.data_type,
            mappings=mapping_list,
        )

        # 更新导入记录
        copilot_db.update_import_record(
            request.import_id,
            data_type=request.data_type,
            mapped_rows=len(mapped_df),
            valid_rows=validation["valid_rows"],
            status="mapped",
        )

        return {
            "code": 0,
            "data": {
                "import_id": request.import_id,
                "data_type": request.data_type,
                "mapping_count": len(mapping_list),
                "validation": validation,
                "columns": list(mapped_df.columns),
                "row_count": len(mapped_df),
            },
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[DataCenter] 字段映射失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"字段映射失败: {str(e)}")


# ==================== 数据校验 ====================

@router.post(
    "/validate/{import_id}",
    summary="校验数据",
    description="重新校验数据质量",
)
async def validate_data(import_id: str, data_type: str = None):
    """校验数据质量"""
    try:
        record = copilot_db.get_import_record(import_id)
        if not record:
            raise HTTPException(status_code=404, detail="导入记录不存在")

        file_name = record["file_name"]
        ext = Path(file_name).suffix.lower()
        file_path = UPLOAD_DIR / f"{import_id}{ext}"

        if not file_path.exists():
            raise HTTPException(status_code=404, detail="源文件不存在")

        parse_result = excel_parser.parse_file(str(file_path))
        main_sheet = parse_result["sheets"][0]["name"]
        main_df = parse_result["sheets_data"][main_sheet]

        # 如果未指定 data_type，使用记录中的
        if not data_type:
            data_type = record.get("data_type", "sales")

        # 执行校验
        validation = data_validator.validate(main_df, data_type)

        return {
            "code": 0,
            "data": {
                "import_id": import_id,
                "data_type": data_type,
                "validation": validation,
            },
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[DataCenter] 校验失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"校验失败: {str(e)}")


# ==================== 数据入库 ====================

@router.post(
    "/import",
    summary="数据入库",
    description="将映射后的数据写入数据库",
)
async def import_data(request: ImportDataRequest):
    """
    数据入库

    根据数据类型写入对应的业务表
    """
    try:
        record = copilot_db.get_import_record(request.import_id)
        if not record:
            raise HTTPException(status_code=404, detail="导入记录不存在")

        file_name = record["file_name"]
        ext = Path(file_name).suffix.lower()
        file_path = UPLOAD_DIR / f"{request.import_id}{ext}"

        if not file_path.exists():
            raise HTTPException(status_code=404, detail="源文件不存在")

        # 解析并映射数据
        parse_result = excel_parser.parse_file(str(file_path))
        main_sheet = parse_result["sheets"][0]["name"]
        main_df = parse_result["sheets_data"][main_sheet]

        # 应用自动映射
        auto_mapping = field_mapper.auto_map(list(main_df.columns), request.data_type)
        mapped_df = field_mapper.apply_mapping(main_df, auto_mapping["mappings"])

        # 根据数据类型入库
        imported_count = _import_to_database(mapped_df, request.data_type)

        # 更新记录
        copilot_db.update_import_record(
            request.import_id,
            status="completed",
            imported_rows=imported_count,
        )

        result = {
            "import_id": request.import_id,
            "data_type": request.data_type,
            "imported_rows": imported_count,
            "status": "completed",
        }

        # 触发分析（规则分析同步 + LLM Agent 分析后台）
        if request.auto_trigger_analysis:
            logger.info(f"[DataCenter] 开始触发分析: {request.data_type}, {imported_count}行")

            # 1. 规则洞察分析（同步，立即生成可用的洞察）
            rule_insights = _generate_rule_insights(request.data_type)

            # 2. LLM Agent 分析（后台异步执行，不阻塞）
            import asyncio
            asyncio.create_task(
                _trigger_analysis_background(mapped_df, request.data_type, request.import_id)
            )

            result["analysis"] = {
                "triggered": True,
                "imported_rows": imported_count,
                "rule_insights_count": len(rule_insights),
                "rule_insights": rule_insights[:5],
                "llm_analysis": {"triggered": False, "status": "pending", "message": "LLM 分析后台进行中"},
                "message": f"已导入{imported_count}条{request.data_type}数据，生成{len(rule_insights)}条洞察",
            }

            logger.info(f"[DataCenter] 规则分析完成: {len(rule_insights)}条洞察, LLM分析后台启动")

        return {
            "code": 0,
            "data": result,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[DataCenter] 入库失败: {str(e)}")
        copilot_db.update_import_record(request.import_id, status="failed", error_message=str(e))
        raise HTTPException(status_code=500, detail=f"入库失败: {str(e)}")


def _import_to_database(df, data_type: str) -> int:
    """将数据写入数据库"""
    try:
        from database.dashboard_models import DashboardDatabase
        from mcp.database import MCPDatabase

        imported_count = 0
        skipped_count = 0

        if data_type == "sales":
            dashboard_db = DashboardDatabase()
            for idx, row in df.iterrows():
                date_val = str(row.get("date", ""))
                if not date_val or date_val == "nan":
                    skipped_count += 1
                    continue
                try:
                    gmv = float(row.get("gmv", 0))
                    orders = int(row.get("orders", 0))
                    dashboard_db.add_metric_snapshot(
                        snapshot_date=date_val[:10],
                        metric_type="sales",
                        metric_name="gmv",
                        metric_value=gmv,
                        previous_value=gmv * 0.95,
                        data_source="imported",
                    )
                    dashboard_db.add_metric_snapshot(
                        snapshot_date=date_val[:10],
                        metric_type="sales",
                        metric_name="orders",
                        metric_value=orders,
                        previous_value=orders * 0.95,
                        data_source="imported",
                    )
                    imported_count += 1
                except Exception as e:
                    logger.warning(f"[DataCenter] 销售数据第{idx}行入库失败: {str(e)}")
                    skipped_count += 1

        elif data_type == "advertising":
            dashboard_db = DashboardDatabase()
            for idx, row in df.iterrows():
                date_val = str(row.get("date", ""))
                platform = str(row.get("platform", "unknown"))
                if not date_val or date_val == "nan":
                    skipped_count += 1
                    continue
                try:
                    metrics = {
                        "spend": float(row.get("spend", 0)),
                        "impressions": float(row.get("impressions", 0)),
                        "clicks": float(row.get("clicks", 0)),
                        "conversions": float(row.get("conversions", 0)),
                        "roi": float(row.get("roi", 0)),
                        "ctr": float(row.get("ctr", 0)),
                    }
                    for name, value in metrics.items():
                        dashboard_db.add_metric_snapshot(
                            snapshot_date=date_val[:10],
                            metric_type=f"ad_{platform}",
                            metric_name=name,
                            metric_value=value,
                            previous_value=value * 0.95,
                        )
                    imported_count += 1
                except Exception as e:
                    logger.warning(f"[DataCenter] 广告数据第{idx}行入库失败: {str(e)}")
                    skipped_count += 1

        elif data_type == "user":
            mcp_db = MCPDatabase()
            for idx, row in df.iterrows():
                try:
                    user_id = str(row.get("user_id", f"U_{idx}"))
                    import sqlite3
                    from knowledge.config import DB_PATH
                    conn = sqlite3.connect(str(DB_PATH))
                    conn.execute("""
                        CREATE TABLE IF NOT EXISTS imported_users (
                            user_id TEXT PRIMARY KEY,
                            age INTEGER,
                            gender TEXT,
                            city TEXT,
                            first_purchase_date TEXT,
                            total_orders INTEGER,
                            total_spend REAL,
                            imported_at TEXT
                        )
                    """)
                    import datetime
                    conn.execute(
                        "INSERT OR REPLACE INTO imported_users VALUES (?,?,?,?,?,?,?,?)",
                        (
                            user_id,
                            int(row.get("age", 0) or 0),
                            str(row.get("gender", "")),
                            str(row.get("city", "")),
                            str(row.get("first_purchase_date", "")),
                            int(row.get("total_orders", 0) or 0),
                            float(row.get("total_spend", 0) or 0),
                            datetime.datetime.now().isoformat(),
                        ),
                    )
                    conn.commit()
                    conn.close()
                    imported_count += 1
                except Exception as e:
                    logger.warning(f"[DataCenter] 用户数据第{idx}行入库失败: {str(e)}")
                    skipped_count += 1

        elif data_type == "product":
            mcp_db = MCPDatabase()
            for idx, row in df.iterrows():
                try:
                    product = {
                        "id": str(row.get("product_id", row.get("id", f"IMP_{idx}"))),
                        "name": str(row.get("product_name", row.get("name", ""))),
                        "brand": str(row.get("brand", "")),
                        "category": str(row.get("category", "")),
                        "price": float(row.get("price", 0) or 0),
                        "original_price": float(row.get("original_price", 0) or 0),
                        "sales": int(row.get("sales", 0) or 0),
                        "rating": float(row.get("rating", 0) or 0),
                        "review_count": int(row.get("review_count", 0) or 0),
                        "highlights": str(row.get("highlights", row.get("卖点", ""))),
                        "source": "data_import",
                    }
                    mcp_db.add_product(product)
                    imported_count += 1
                except Exception as e:
                    logger.warning(f"[DataCenter] 商品数据第{idx}行入库失败: {str(e)}")
                    skipped_count += 1

        else:
            logger.warning(f"[DataCenter] 不支持的数据类型: {data_type}")
            return 0

        logger.info(f"[DataCenter] 入库完成: {data_type}, 成功{imported_count}行, 跳过{skipped_count}行")
        return imported_count

    except Exception as e:
        logger.error(f"[DataCenter] 入库异常: {str(e)}")
        return 0


def _generate_rule_insights(data_type: str) -> list[dict]:
    """基于规则生成洞察（无需 LLM）"""
    insights = []
    try:
        from dashboard.insight_service import InsightService
        from dashboard.alert_service import AlertService

        insight_service = InsightService()
        alert_service = AlertService()

        # 执行规则分析
        insights = insight_service.analyze_and_generate()

        # 触发告警检查
        alert_service.check_all_alerts()

        logger.info(f"[DataCenter] 规则分析生成 {len(insights)} 条洞察")
    except Exception as e:
        logger.warning(f"[DataCenter] 规则分析失败: {str(e)}")

    return insights


def _save_llm_insights(llm_result: dict, data_type: str) -> None:
    """将 LLM 分析结果保存为 Dashboard 洞察"""
    try:
        from database.dashboard_models import DashboardDatabase
        db = DashboardDatabase()

        summary = llm_result.get("summary", "")
        agents_used = llm_result.get("agents_used", [])
        task_type = llm_result.get("task_type", "llm_analysis")

        # 保存 LLM 分析摘要为告警事件（使用正确的参数名）
        if summary:
            db.add_alert_event(
                rule_id=f"llm_{task_type}",
                alert_level="high",
                metric_type="llm_analysis",
                metric_value=0,
                threshold=0,
                message=f"[AI 深度分析] {summary[:150]}",
            )

            # 创建策略任务
            db.add_strategy_task(
                title=f"AI 深度分析: {task_type}",
                description=summary[:300],
                priority="high",
                agent_name=agents_used[0] if agents_used else "llm_agent",
                source_insight="llm_analysis",
                action_steps=[summary[:200]],
            )

        # 为每个执行的 Agent 保存记录
        for agent_name in agents_used:
            db.add_alert_event(
                rule_id=f"agent_{agent_name}_{task_type}",
                alert_level="medium",
                metric_type="agent_execution",
                metric_value=0,
                threshold=0,
                message=f"Agent {agent_name} 已完成 {data_type} 数据分析",
            )

        logger.info(f"[DataCenter] LLM 洞察已保存: summary={'yes' if summary else 'no'}, agents={len(agents_used)}")
    except Exception as e:
        logger.warning(f"[DataCenter] 保存 LLM 洞察失败: {str(e)}")


async def _trigger_analysis_background(df, data_type: str, import_id: str) -> None:
    """后台触发 Agent 分析，并将结果保存为可展示的洞察"""
    try:
        logger.info(f"[DataCenter] 后台 LLM 分析开始: import_id={import_id}")
        result = await _trigger_analysis(df, data_type)

        # 更新导入记录
        try:
            copilot_db.update_import_record(
                import_id,
                llm_analysis_status="completed" if result.get("triggered") else "failed",
                llm_analysis_result=json.dumps(result, ensure_ascii=False),
            )
        except Exception:
            pass

        # 将 LLM 分析结果保存为洞察，让前端可见
        if result.get("triggered"):
            try:
                _save_llm_insights(result, data_type)
            except Exception as e:
                logger.warning(f"[DataCenter] 保存 LLM 洞察失败: {str(e)}")

        logger.info(f"[DataCenter] 后台 LLM 分析完成: success={result.get('triggered', False)}")
    except Exception as e:
        logger.error(f"[DataCenter] 后台 LLM 分析异常: {str(e)}")


async def _trigger_analysis(df, data_type: str) -> dict:
    """触发 Agent 分析"""
    try:
        from agents.graph import multi_agent_graph
        from states.agent_state import create_initial_state

        # 构建分析查询
        data_summary = f"已导入 {len(df)} 条{data_type}数据"
        user_query = f"分析新导入的{data_type}数据，生成洞察和建议"

        initial_state = create_initial_state(user_query=user_query)
        initial_state["imported_data_summary"] = data_summary

        result = multi_agent_graph.invoke(initial_state)

        return {
            "triggered": True,
            "task_type": result.get("task_type", "unknown"),
            "agents_used": result.get("agents_used", []),
            "summary": result.get("report_summary", ""),
        }

    except Exception as e:
        logger.warning(f"[DataCenter] 触发分析失败: {str(e)}")
        return {"triggered": False, "error": str(e)}


# ==================== 导入记录 ====================

@router.get(
    "/imports",
    summary="获取导入记录列表",
)
async def list_imports(
    status: str = None,
    limit: int = 20,
):
    """获取导入记录列表"""
    records = copilot_db.list_import_records(status, limit)
    return {"code": 0, "data": records}


@router.get(
    "/imports/{import_id}",
    summary="获取导入记录详情",
)
async def get_import(import_id: str):
    """获取导入记录详情"""
    record = copilot_db.get_import_record(import_id)
    if not record:
        raise HTTPException(status_code=404, detail="导入记录不存在")
    return {"code": 0, "data": record}


@router.post(
    "/analyze/{import_id}",
    summary="分析指定导入数据",
    description="对已导入的数据执行分析，生成洞察和建议",
)
async def analyze_import(import_id: str):
    """分析指定导入数据"""
    try:
        import asyncio
        record = copilot_db.get_import_record(import_id)
        if not record:
            raise HTTPException(status_code=404, detail="导入记录不存在")

        if record.get("status") != "completed":
            raise HTTPException(status_code=400, detail="只有已完成的数据才能进行分析")

        data_type = record.get("data_type", "")
        imported_rows = record.get("imported_rows", 0)

        if imported_rows == 0:
            raise HTTPException(status_code=400, detail="该记录没有有效数据，无法分析")

        # 更新状态为分析中
        copilot_db.update_import_record(
            import_id,
            llm_analysis_status="in_progress",
        )

        # 后台触发分析
        asyncio.create_task(_analyze_import_background(import_id, record))

        return {
            "code": 0,
            "data": {
                "import_id": import_id,
                "status": "analyzing",
                "message": f"已开始分析{data_type}数据，共{imported_rows}条记录",
            },
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[DataCenter] 分析失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@router.get(
    "/analyze/{import_id}/result",
    summary="获取分析结果",
)
async def get_analyze_result(import_id: str):
    """获取指定导入数据的分析结果"""
    record = copilot_db.get_import_record(import_id)
    if not record:
        raise HTTPException(status_code=404, detail="导入记录不存在")

    analysis_status = record.get("llm_analysis_status", "pending")
    analysis_result = record.get("llm_analysis_result", "")

    result_data = {
        "import_id": import_id,
        "analysis_status": analysis_status,
        "insights": [],
        "summary": "",
    }

    if analysis_result:
        try:
            parsed = json.loads(analysis_result)
            result_data["insights"] = parsed.get("insights", [])
            result_data["summary"] = parsed.get("summary", "")
            result_data["agents_used"] = parsed.get("agents_used", [])
            result_data["task_type"] = parsed.get("task_type", "")
        except Exception:
            result_data["summary"] = analysis_result

    return {"code": 0, "data": result_data}


async def _analyze_import_background(import_id: str, record: dict) -> None:
    """后台分析指定导入数据"""
    try:
        data_type = record.get("data_type", "")
        imported_rows = record.get("imported_rows", 0)

        logger.info(f"[DataCenter] 开始分析导入数据: {import_id}, 类型: {data_type}, 行数: {imported_rows}")

        # 构建分析上下文
        from dashboard.insight_service import InsightService
        insight_service = InsightService()

        # 根据数据类型生成特定的分析
        if data_type == "product":
            insights = insight_service._generate_product_insights()
        elif data_type == "sales":
            insights = insight_service._detect_sales_anomalies()
        elif data_type == "advertising":
            insights = insight_service._detect_advertising_anomalies()
        elif data_type == "user":
            insights = insight_service._detect_user_anomalies()
        else:
            insights = insight_service.analyze_and_generate()

        # 如果没有特定洞察，执行全面分析
        if not insights:
            insights = insight_service.analyze_and_generate()

        # 生成分析摘要
        summary = _generate_analysis_summary(insights, data_type, imported_rows)

        # 构建分析结果
        result = {
            "triggered": True,
            "task_type": f"{data_type}_analysis",
            "agents_used": ["insight_agent", "strategy_agent"],
            "summary": summary,
            "insights": insights,
            "data_type": data_type,
            "analyzed_rows": imported_rows,
        }

        # 保存分析结果
        copilot_db.update_import_record(
            import_id,
            llm_analysis_status="completed",
            llm_analysis_result=json.dumps(result, ensure_ascii=False),
        )

        # 保存洞察到dashboard
        _save_llm_insights(result, data_type)

        logger.info(f"[DataCenter] 分析完成: {import_id}, 生成{len(insights)}条洞察")

    except Exception as e:
        logger.error(f"[DataCenter] 后台分析异常: {import_id}, 错误: {str(e)}")
        try:
            copilot_db.update_import_record(
                import_id,
                llm_analysis_status="failed",
                llm_analysis_result=json.dumps({"error": str(e)}, ensure_ascii=False),
            )
        except Exception:
            pass


def _generate_analysis_summary(insights: list, data_type: str, row_count: int) -> str:
    """生成分析摘要"""
    if not insights:
        return f"分析了 {row_count} 条{data_type}数据，暂未发现显著异常。"

    critical_count = sum(1 for i in insights if i.get("level") == "critical")
    warning_count = sum(1 for i in insights if i.get("level") == "warning")
    opportunity_count = sum(1 for i in insights if i.get("level") == "opportunity")

    parts = [f"分析了 {row_count} 条{data_type}数据"]

    if critical_count > 0:
        parts.append(f"发现 {critical_count} 条严重问题需要立即处理")
    if warning_count > 0:
        parts.append(f"{warning_count} 条预警事项需关注")
    if opportunity_count > 0:
        parts.append(f"识别出 {opportunity_count} 个增长机会")

    if not any([critical_count, warning_count, opportunity_count]):
        parts.append("整体数据表现正常")

    return "，".join(parts) + "。"


# ==================== 数据类型支持 ====================

@router.get(
    "/supported-types",
    summary="获取支持的数据类型",
)
async def get_supported_types():
    """获取支持的数据类型和字段模板"""
    from services.field_mapper import STANDARD_FIELDS

    types = []
    for type_key, fields in STANDARD_FIELDS.items():
        types.append({
            "type": type_key,
            "name": {
                "sales": "销售数据",
                "advertising": "广告数据",
                "user": "用户数据",
                "product": "商品数据",
            }.get(type_key, type_key),
            "fields": list(fields.keys()),
        })

    return {"code": 0, "data": types}
