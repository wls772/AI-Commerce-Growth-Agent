"""
API接口模块 - 文件上传与多Agent分析
支持：文件上传 + 文本查询，调用多Agent工作流
"""

import time
from typing import Optional

from fastapi import APIRouter, UploadFile, File, HTTPException, Form
from pydantic import BaseModel

from agents.graph import multi_agent_graph
from states.agent_state import create_initial_state
from tools.excel_analysis_tool import excel_tool
from app.config import settings
from app.logger import logger


router = APIRouter()


class AnalysisResponse(BaseModel):
    """分析响应模型"""
    task_type: str
    agents_used: list[str]
    execution_time_ms: int
    final_report: str
    report_summary: str
    sales_result: Optional[dict] = None
    user_result: Optional[dict] = None
    strategy_result: Optional[dict] = None


class ErrorResponse(BaseModel):
    """错误响应模型"""
    detail: str
    error_code: str = "PROCESSING_ERROR"


@router.post(
    "/upload-analysis",
    response_model=AnalysisResponse,
    summary="上传数据分析",
    description="上传Excel数据文件并附加查询需求，多Agent自动分析生成报告",
    responses={
        400: {"model": ErrorResponse, "description": "文件验证失败"},
        500: {"model": ErrorResponse, "description": "服务器内部错误"},
    }
)
async def upload_and_analyze(
    file: UploadFile = File(..., description="Excel销售数据文件"),
    user_query: str = Form(default="分析这份数据", description="用户分析需求"),
) -> AnalysisResponse:
    """
    上传文件并执行多Agent分析

    功能：
    1. 接收Excel文件和分析需求
    2. 验证文件格式
    3. 调用多Agent工作流
    4. 返回完整分析报告

    请求格式：
    - multipart/form-data
    - file: Excel文件(.xlsx/.xls)
    - user_query: 分析需求（默认"分析这份数据"）

    响应格式：
    - task_type: 任务类型
    - agents_used: 使用的Agent列表
    - execution_time_ms: 执行耗时
    - final_report: 最终报告
    - report_summary: 报告摘要
    """
    logger.info(f"[UploadAPI] 接收到文件上传分析请求: {file.filename}")

    try:
        # 1. 读取文件内容
        file_content = await file.read()
        file_name = file.filename or "unknown.xlsx"
        file_size = len(file_content)

        # 2. 验证文件
        is_valid, msg = excel_tool.validate_file(file_name, file_size)
        if not is_valid:
            logger.warning(f"[UploadAPI] 文件验证失败: {msg}")
            raise HTTPException(
                status_code=400,
                detail=f"文件验证失败: {msg}"
            )

        logger.info(f"[UploadAPI] 文件验证通过: {file_name}, 大小: {file_size} bytes")

        # 3. 创建初始状态
        initial_state = create_initial_state(
            user_query=user_query.strip() or "分析这份数据",
            file_name=file_name,
            file_content=file_content,
        )

        # 4. 执行多Agent工作流
        logger.info("[UploadAPI] 启动多Agent工作流...")
        start_time = time.time()
        result_state = multi_agent_graph.invoke(initial_state)

        # 5. 检查执行结果
        if result_state.get("error"):
            logger.error(f"[UploadAPI] Agent执行失败: {result_state['error']}")
            raise HTTPException(
                status_code=500,
                detail=f"分析处理失败: {result_state['error']}"
            )

        # 6. 计算耗时并构建响应
        execution_time_ms = int((time.time() - start_time) * 1000)

        response = AnalysisResponse(
            task_type=result_state.get("task_type", "unknown"),
            agents_used=result_state.get("agents_used", []),
            execution_time_ms=execution_time_ms,
            final_report=result_state.get("final_report", "报告生成失败"),
            report_summary=result_state.get("report_summary", ""),
            sales_result=result_state.get("sales_result"),
            user_result=result_state.get("user_result"),
            strategy_result=result_state.get("strategy_result"),
        )

        logger.info(
            f"[UploadAPI] 文件分析完成: 耗时{execution_time_ms}ms, "
            f"任务类型={response.task_type}"
        )

        return response

    except HTTPException:
        raise

    except Exception as e:
        logger.error(f"[UploadAPI] 处理文件时发生异常: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"服务器内部错误: {str(e)}"
        )


@router.post(
    "/upload-sales",
    response_model=AnalysisResponse,
    summary="上传销售数据（兼容接口）",
    description="上传Excel销售数据文件，AI Agent自动分析并生成运营报告",
)
async def upload_sales_file(file: UploadFile = File(...)) -> AnalysisResponse:
    """
    上传Excel销售数据文件（兼容旧接口）

    使用默认查询需求，调用多Agent工作流进行销售分析
    """
    logger.info(f"[UploadAPI] 接收到兼容上传请求: {file.filename}")

    try:
        file_content = await file.read()
        file_name = file.filename or "unknown.xlsx"
        file_size = len(file_content)

        is_valid, msg = excel_tool.validate_file(file_name, file_size)
        if not is_valid:
            raise HTTPException(
                status_code=400,
                detail=f"文件验证失败: {msg}"
            )

        # 使用默认销售分析需求
        initial_state = create_initial_state(
            user_query="分析销售数据表现",
            file_name=file_name,
            file_content=file_content,
        )

        start_time = time.time()
        result_state = multi_agent_graph.invoke(initial_state)

        if result_state.get("error"):
            raise HTTPException(
                status_code=500,
                detail=f"分析处理失败: {result_state['error']}"
            )

        execution_time_ms = int((time.time() - start_time) * 1000)

        return AnalysisResponse(
            task_type=result_state.get("task_type", "sales_analysis"),
            agents_used=result_state.get("agents_used", []),
            execution_time_ms=execution_time_ms,
            final_report=result_state.get("final_report", ""),
            report_summary=result_state.get("report_summary", ""),
            sales_result=result_state.get("sales_result"),
            user_result=result_state.get("user_result"),
            strategy_result=result_state.get("strategy_result"),
        )

    except HTTPException:
        raise

    except Exception as e:
        logger.error(f"[UploadAPI] 处理文件时发生异常: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"服务器内部错误: {str(e)}"
        )


@router.get("/health-check", summary="健康检查")
async def health_check():
    """API健康检查接口"""
    return {
        "status": "ok",
        "service": "AI Commerce Growth Agent (Multi-Agent)",
        "version": settings.app_version,
        "agents": ["supervisor", "sales_agent", "user_agent", "strategy_agent"],
    }
