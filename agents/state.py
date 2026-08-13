"""
销售数据分析Agent - 状态定义
定义Agent执行过程中的状态数据结构
"""

from typing import TypedDict, Optional, Any

import pandas as pd


class AgentState(TypedDict, total=False):
    """
    Agent状态定义
    
    字段说明：
    - file_name: 上传的文件名
    - file_content: 文件二进制内容
    - excel_data: 解析后的Excel数据
    - dataframe: 原始DataFrame
    - analysis_report: 结构化分析报告
    - summary: 报告摘要
    - analysis_text: 详细分析文本
    - recommendations: 运营建议
    - error: 错误信息
    """
    # 输入
    file_name: str
    file_content: bytes
    
    # 中间状态
    excel_data: Optional[Any]  # ExcelData对象
    dataframe: Optional[pd.DataFrame]
    
    # 分析结果
    analysis_report: Optional[dict]
    
    # 输出
    summary: str
    analysis_text: str
    recommendations: str
    
    # 错误
    error: Optional[str]
