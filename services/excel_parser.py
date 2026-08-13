"""
Excel Parser Service - Excel 文件解析服务
支持：读取 Excel/CSV，自动识别表头，提取数据预览
"""

import os
import tempfile
from pathlib import Path
from typing import Optional

import pandas as pd

from app.logger import logger


# 支持的文件类型
SUPPORTED_EXTENSIONS = {".xlsx", ".xls", ".csv"}

# 数据类型定义
DATA_TYPES = {
    "sales": {
        "name": "销售数据",
        "required_fields": ["date", "gmv", "orders"],
        "optional_fields": ["avg_order_value", "product_id", "category", "region"],
    },
    "advertising": {
        "name": "广告数据",
        "required_fields": ["date", "platform", "spend"],
        "optional_fields": ["impressions", "clicks", "conversions", "roi", "ctr"],
    },
    "user": {
        "name": "用户数据",
        "required_fields": ["user_id"],
        "optional_fields": ["age", "gender", "city", "first_purchase_date", "total_orders", "total_spend"],
    },
    "product": {
        "name": "商品数据",
        "required_fields": ["product_id", "product_name"],
        "optional_fields": ["category", "brand", "price", "stock", "sales", "rating"],
    },
}


class ExcelParser:
    """Excel 文件解析器"""

    def __init__(self):
        self.supported_extensions = SUPPORTED_EXTENSIONS

    def parse_file(self, file_path: str) -> dict:
        """
        解析 Excel/CSV 文件

        Returns:
            {
                "file_name": str,
                "file_size": int,
                "sheets": [{"name": str, "rows": int, "columns": int}],
                "preview": [{"column": str, "samples": [str]}],
                "data": pandas.DataFrame,
            }
        """
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")

        ext = path.suffix.lower()
        if ext not in self.supported_extensions:
            raise ValueError(f"不支持的文件类型: {ext}")

        file_size = path.stat().st_size
        result = {
            "file_name": path.name,
            "file_size": file_size,
            "sheets": [],
            "preview": [],
            "sheets_data": {},
        }

        try:
            if ext == ".csv":
                # CSV 文件
                df = pd.read_csv(file_path, encoding="utf-8")
                result["sheets"].append({
                    "name": "Sheet1",
                    "rows": len(df),
                    "columns": len(df.columns),
                })
                result["sheets_data"]["Sheet1"] = df
                result["preview"] = self._generate_preview(df)
            else:
                # Excel 文件 - 读取所有 Sheet
                xls = pd.ExcelFile(file_path)
                for sheet_name in xls.sheet_names:
                    df = pd.read_excel(file_path, sheet_name=sheet_name)
                    result["sheets"].append({
                        "name": sheet_name,
                        "rows": len(df),
                        "columns": len(df.columns),
                    })
                    result["sheets_data"][sheet_name] = df

                    # 使用第一个非空 Sheet 生成预览
                    if not result["preview"] and len(df) > 0:
                        result["preview"] = self._generate_preview(df)

            logger.info(
                f"[ExcelParser] 解析完成: {result['file_name']}, "
                f"{len(result['sheets'])}个Sheet, "
                f"总{sum(s['rows'] for s in result['sheets'])}行"
            )

        except Exception as e:
            logger.error(f"[ExcelParser] 解析失败: {str(e)}")
            raise

        return result

    def _generate_preview(self, df: pd.DataFrame, max_rows: int = 5) -> list:
        """生成数据预览"""
        preview = []
        for column in df.columns:
            samples = df[column].dropna().head(max_rows).tolist()
            # 转换为字符串
            samples_str = [str(s)[:50] for s in samples]
            preview.append({
                "column": str(column),
                "samples": samples_str,
                "dtype": str(df[column].dtype),
                "null_count": int(df[column].isna().sum()),
                "null_pct": round(df[column].isna().sum() / len(df) * 100, 2) if len(df) > 0 else 0,
            })
        return preview

    def detect_data_type(self, df: pd.DataFrame) -> list:
        """
        检测数据类型

        Returns:
            可能的数据类型列表，按匹配度排序
        """
        columns = [str(col).lower() for col in df.columns]
        scores = []

        for data_type, config in DATA_TYPES.items():
            score = 0
            matched_fields = []

            # 检查必填字段
            for field in config["required_fields"]:
                if self._field_match(field, columns):
                    score += 10
                    matched_fields.append(field)

            # 检查可选字段
            for field in config["optional_fields"]:
                if self._field_match(field, columns):
                    score += 2
                    matched_fields.append(field)

            if score > 0:
                scores.append({
                    "data_type": data_type,
                    "name": config["name"],
                    "score": score,
                    "matched_fields": matched_fields,
                    "required_met": all(
                        self._field_match(f, columns)
                        for f in config["required_fields"]
                    ),
                })

        # 按分数排序
        scores.sort(key=lambda x: x["score"], reverse=True)
        return scores

    def _field_match(self, field_name: str, columns: list) -> bool:
        """检查字段是否在列中（支持模糊匹配）"""
        field_lower = field_name.lower()
        # 精确匹配
        if field_lower in columns:
            return True
        # 包含匹配
        for col in columns:
            if field_lower in col or col in field_lower:
                return True
        # 中文映射
        field_zh_map = {
            "date": ["日期", "时间", "date", "day"],
            "gmv": ["销售额", "成交金额", "gmv", "营业额"],
            "orders": ["订单", "订单量", "orders", "order count"],
            "sales": ["销售", "销量", "sales"],
            "revenue": ["收入", "营收", "revenue", "income"],
            "user_id": ["用户ID", "用户编号", "user_id", "member_id"],
            "product_id": ["商品ID", "商品编号", "product_id", "sku"],
            "product_name": ["商品名称", "产品名称", "product_name", "title"],
            "category": ["品类", "分类", "category", "type"],
            "brand": ["品牌", "brand"],
            "price": ["价格", "单价", "price"],
            "stock": ["库存", "stock", "inventory"],
            "spend": ["花费", "消耗", "spend", "cost"],
            "impressions": ["曝光", "展示", "impressions", "views"],
            "clicks": ["点击", "clicks"],
            "conversions": ["转化", "conversions", "orders"],
            "platform": ["平台", "渠道", "platform", "channel"],
            "roi": ["ROI", "roi", "投资回报率"],
            "ctr": ["CTR", "ctr", "点击率"],
            "region": ["地区", "区域", "region", "area"],
        }
        if field_lower in field_zh_map:
            keywords = field_zh_map[field_lower]
            for col in columns:
                col_lower = str(col).lower()
                for kw in keywords:
                    if kw.lower() in col_lower:
                        return True
        return False

    def get_sheet_data(self, parse_result: dict, sheet_name: str) -> Optional[pd.DataFrame]:
        """获取指定 Sheet 的数据"""
        return parse_result.get("sheets_data", {}).get(sheet_name)

    def cleanup_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        清理数据
        - 删除全空行
        - 删除全空列
        - 去除字符串空格
        """
        # 删除全空行
        df = df.dropna(how="all")
        # 删除全空列
        df = df.dropna(axis=1, how="all")
        # 去除字符串列的空格
        for col in df.select_dtypes(include=["object"]).columns:
            df[col] = df[col].str.strip()
        return df


# 全局实例
excel_parser = ExcelParser()
