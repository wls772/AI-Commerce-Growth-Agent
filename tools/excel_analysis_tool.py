"""
Excel解析工具模块
负责读取、验证和解析Excel销售数据文件
"""

import io
from pathlib import Path
from typing import Optional, BinaryIO

import pandas as pd
from pydantic import BaseModel, Field

from app.config import settings
from app.logger import logger


class ExcelData(BaseModel):
    """解析后的Excel数据模型"""
    total_rows: int = Field(..., description="总行数")
    columns: list[str] = Field(..., description="列名列表")
    data_preview: list[dict] = Field(default_factory=list, description="数据预览（前5行）")
    dataframe: Optional[pd.DataFrame] = Field(default=None, description="完整DataFrame")

    class Config:
        arbitrary_types_allowed = True


class ExcelAnalysisTool:
    """
    Excel数据分析工具
    
    功能：
    1. 验证Excel文件格式
    2. 解析Excel文件为DataFrame
    3. 数据预览和基本信息统计
    """

    # 必需的列字段
    REQUIRED_COLUMNS = [
        "订单ID", "用户ID", "商品名称", "商品分类",
        "销售价格", "购买数量", "订单金额", "购买时间", "地区"
    ]

    # 可选的列字段（兼容英文列名）
    COLUMN_MAPPING = {
        "order_id": "订单ID",
        "user_id": "用户ID",
        "product_name": "商品名称",
        "category": "商品分类",
        "price": "销售价格",
        "quantity": "购买数量",
        "amount": "订单金额",
        "purchase_time": "购买时间",
        "region": "地区",
    }

    def __init__(self):
        """初始化工具"""
        self.upload_dir = Path(settings.upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def validate_file(self, file_name: str, file_size: int) -> tuple[bool, str]:
        """
        验证上传的文件是否符合要求
        
        Args:
            file_name: 文件名
            file_size: 文件大小（字节）
            
        Returns:
            (是否通过验证, 错误信息)
        """
        # 检查文件扩展名
        allowed_ext = settings.allowed_extensions.split(",")
        file_ext = Path(file_name).suffix.lower()
        
        if file_ext not in allowed_ext:
            return False, f"不支持的文件格式: {file_ext}，仅支持 {allowed_ext}"

        # 检查文件大小
        if file_size > settings.max_upload_size:
            max_size_mb = settings.max_upload_size / (1024 * 1024)
            return False, f"文件过大: {file_size / (1024 * 1024):.2f}MB，最大支持 {max_size_mb}MB"

        return True, "验证通过"

    def parse_excel(self, file_content: bytes, file_name: str = "upload.xlsx") -> ExcelData:
        """
        解析Excel文件内容
        
        Args:
            file_content: 文件二进制内容
            file_name: 文件名
            
        Returns:
            ExcelData: 解析后的数据对象
            
        Raises:
            ValueError: 解析失败时抛出
        """
        logger.info(f"开始解析Excel文件: {file_name}")

        try:
            # 读取Excel文件
            df = pd.read_excel(
                io.BytesIO(file_content),
                engine="openpyxl" if file_name.endswith(".xlsx") else None
            )

            logger.info(f"Excel读取成功: {len(df)}行, {len(df.columns)}列")

            # 标准化列名
            df = self._standardize_columns(df)

            # 验证必需列
            self._validate_columns(df)

            # 数据预处理
            df = self._preprocess_data(df)

            # 生成数据预览
            preview = df.head(5).to_dict(orient="records")

            result = ExcelData(
                total_rows=len(df),
                columns=list(df.columns),
                data_preview=preview,
                dataframe=df
            )

            logger.info(f"Excel解析完成: {result.total_rows}行数据")
            return result

        except Exception as e:
            logger.error(f"Excel解析失败: {str(e)}")
            raise ValueError(f"Excel解析失败: {str(e)}")

    def _standardize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        标准化列名：支持中英文列名映射
        
        Args:
            df: 原始DataFrame
            
        Returns:
            标准化后的DataFrame
        """
        # 尝试英文列名映射
        rename_map = {}
        for col in df.columns:
            col_lower = str(col).lower().strip()
            if col_lower in self.COLUMN_MAPPING:
                rename_map[col] = self.COLUMN_MAPPING[col_lower]

        if rename_map:
            df = df.rename(columns=rename_map)
            logger.info(f"列名映射完成: {rename_map}")

        return df

    def _validate_columns(self, df: pd.DataFrame) -> None:
        """
        验证必需列是否存在
        
        Args:
            df: DataFrame
            
        Raises:
            ValueError: 缺少必需列时抛出
        """
        missing_columns = [col for col in self.REQUIRED_COLUMNS if col not in df.columns]
        
        if missing_columns:
            raise ValueError(
                f"缺少必需的列: {missing_columns}。"
                f"Excel应包含以下字段: {self.REQUIRED_COLUMNS}"
            )

    def _preprocess_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        数据预处理：类型转换、缺失值处理等
        
        Args:
            df: 原始DataFrame
            
        Returns:
            预处理后的DataFrame
        """
        # 数值列转换
        numeric_columns = ["销售价格", "购买数量", "订单金额"]
        for col in numeric_columns:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        # 日期列转换
        if "购买时间" in df.columns:
            df["购买时间"] = pd.to_datetime(df["购买时间"], errors="coerce")

        # 填充缺失值
        df = df.fillna({
            "销售价格": 0,
            "购买数量": 0,
            "订单金额": 0,
        })

        # 删除关键字段为空的行
        df = df.dropna(subset=["订单ID", "用户ID"])

        logger.info(f"数据预处理完成: {len(df)}行有效数据")
        return df

    def get_data_summary(self, excel_data: ExcelData) -> dict:
        """
        获取数据基本统计信息
        
        Args:
            excel_data: 解析后的数据
            
        Returns:
            统计信息字典
        """
        df = excel_data.dataframe
        if df is None:
            return {}

        summary = {
            "总记录数": len(df),
            "时间范围": f"{df['购买时间'].min()} 至 {df['购买时间'].max()}" if "购买时间" in df.columns else "未知",
            "总销售额": float(df["订单金额"].sum()) if "订单金额" in df.columns else 0,
            "订单数": int(df["订单ID"].nunique()) if "订单ID" in df.columns else 0,
            "商品种类": int(df["商品名称"].nunique()) if "商品名称" in df.columns else 0,
            "用户数量": int(df["用户ID"].nunique()) if "用户ID" in df.columns else 0,
        }

        return summary


# 全局工具实例
excel_tool = ExcelAnalysisTool()
