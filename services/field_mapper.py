"""
Field Mapper Service - AI 字段映射服务
将 Excel 列名自动映射到系统标准字段
"""

import json
from typing import Optional

import pandas as pd

from app.logger import logger


# 系统标准字段定义
STANDARD_FIELDS = {
    "sales": {
        "date": {"aliases": ["日期", "时间", "date", "day", "transaction_date"], "type": "date"},
        "gmv": {"aliases": ["销售额", "成交金额", "gmv", "营业额", "total_revenue"], "type": "number"},
        "orders": {"aliases": ["订单", "订单量", "orders", "order_count", "quantity"], "type": "integer"},
        "avg_order_value": {"aliases": ["客单价", "avg_order_value", "aov", "avg_price"], "type": "number"},
        "product_id": {"aliases": ["商品ID", "商品编号", "product_id", "sku", "item_id"], "type": "string"},
        "category": {"aliases": ["品类", "分类", "category", "type", "product_category"], "type": "string"},
        "region": {"aliases": ["地区", "区域", "region", "area", "city", "province"], "type": "string"},
        "sales_channel": {"aliases": ["渠道", "channel", "platform", "source"], "type": "string"},
        "discount": {"aliases": ["折扣", "优惠", "discount", "promotion"], "type": "number"},
    },
    "advertising": {
        "date": {"aliases": ["日期", "时间", "date", "day"], "type": "date"},
        "platform": {"aliases": ["平台", "渠道", "platform", "channel", "ad_platform"], "type": "string"},
        "campaign": {"aliases": ["活动", "计划", "campaign", "ad_name"], "type": "string"},
        "spend": {"aliases": ["花费", "消耗", "spend", "cost", "budget_used"], "type": "number"},
        "impressions": {"aliases": ["曝光", "展示", "impressions", "views", "show_count"], "type": "integer"},
        "clicks": {"aliases": ["点击", "clicks", "click_count"], "type": "integer"},
        "conversions": {"aliases": ["转化", "conversions", "orders", "conversion_count"], "type": "integer"},
        "revenue": {"aliases": ["收入", "营收", "revenue", "income", "gmv"], "type": "number"},
        "roi": {"aliases": ["ROI", "roi", "投资回报率"], "type": "number"},
        "ctr": {"aliases": ["CTR", "ctr", "点击率", "click_rate"], "type": "number"},
        "cvr": {"aliases": ["CVR", "cvr", "转化率", "conversion_rate"], "type": "number"},
        "cpc": {"aliases": ["CPC", "cpc", "点击成本"], "type": "number"},
        "cpa": {"aliases": ["CPA", "cpa", "转化成本"], "type": "number"},
    },
    "user": {
        "user_id": {"aliases": ["用户ID", "用户编号", "user_id", "member_id", "customer_id"], "type": "string"},
        "age": {"aliases": ["年龄", "age"], "type": "integer"},
        "gender": {"aliases": ["性别", "gender", "sex"], "type": "string"},
        "city": {"aliases": ["城市", "city", "location"], "type": "string"},
        "first_purchase_date": {"aliases": ["首次购买", "注册日期", "first_purchase", "signup_date"], "type": "date"},
        "last_purchase_date": {"aliases": ["最后购买", "last_purchase", "last_order_date"], "type": "date"},
        "total_orders": {"aliases": ["总订单", "orders", "order_count", "total_orders"], "type": "integer"},
        "total_spend": {"aliases": ["总消费", "total_spend", "lifetime_value", "ltv"], "type": "number"},
        "member_level": {"aliases": ["会员等级", "member_level", "vip_level", "tier"], "type": "string"},
        "user_score": {"aliases": ["用户评分", "user_score", "rating"], "type": "number"},
    },
    "product": {
        "product_id": {"aliases": ["商品ID", "商品编号", "product_id", "sku", "item_id", "id"], "type": "string"},
        "product_name": {"aliases": ["商品名称", "产品名称", "product_name", "title", "name"], "type": "string"},
        "category": {"aliases": ["品类", "分类", "category", "type"], "type": "string"},
        "brand": {"aliases": ["品牌", "brand", "manufacturer"], "type": "string"},
        "price": {"aliases": ["价格", "单价", "price", "selling_price", "售价"], "type": "number"},
        "original_price": {"aliases": ["原价", "original_price", "list_price"], "type": "number"},
        "stock": {"aliases": ["库存", "stock", "inventory", "quantity"], "type": "integer"},
        "sales": {"aliases": ["销量", "sales", "units_sold"], "type": "integer"},
        "rating": {"aliases": ["评分", "rating", "score"], "type": "number"},
        "review_count": {"aliases": ["评论数", "review_count", "comments"], "type": "integer"},
        "highlights": {"aliases": ["卖点", "亮点", "highlights", "feature", "特色"], "type": "string"},
        "source": {"aliases": ["来源", "source", "origin"], "type": "string"},
    },
}


class FieldMapper:
    """AI 字段映射器"""

    def __init__(self):
        self.standard_fields = STANDARD_FIELDS

    def auto_map(self, columns: list, data_type: str = None) -> dict:
        """
        自动字段映射

        Args:
            columns: Excel 列名列表
            data_type: 数据类型（可选，提供时映射更精准）

        Returns:
            {
                "mappings": [{"excel_column": str, "standard_field": str, "confidence": float}],
                "unmapped": [str],
                "suggested_type": str,
            }
        """
        columns_lower = [str(col).lower() for col in columns]

        # 确定数据类型
        if not data_type:
            data_type = self._detect_best_type(columns_lower)

        standard_fields = self.standard_fields.get(data_type, {})
        mappings = []
        unmapped = []
        mapped_standard_fields = set()

        # 遍历 Excel 列进行匹配
        for column in columns:
            col_lower = str(column).lower()
            best_match = None
            best_score = 0

            for std_field, config in standard_fields.items():
                if std_field in mapped_standard_fields:
                    continue

                score = self._calculate_match_score(col_lower, config["aliases"])
                if score > best_score:
                    best_score = score
                    best_match = std_field

            if best_match and best_score >= 0.3:
                mappings.append({
                    "excel_column": column,
                    "standard_field": best_match,
                    "confidence": round(best_score, 2),
                    "data_type": standard_fields[best_match]["type"],
                })
                mapped_standard_fields.add(best_match)
            else:
                unmapped.append(column)

        # 检查缺失的必填字段
        missing_required = []
        if data_type in ("sales", "advertising"):
            required_map = {
                "sales": ["date", "gmv", "orders"],
                "advertising": ["date", "platform", "spend"],
            }
            for field in required_map.get(data_type, []):
                if field not in mapped_standard_fields:
                    missing_required.append(field)

        return {
            "mappings": mappings,
            "unmapped": unmapped,
            "missing_required": missing_required,
            "suggested_type": data_type,
            "total_columns": len(columns),
            "mapped_count": len(mappings),
            "coverage": round(len(mappings) / max(len(columns), 1) * 100, 1),
        }

    def _calculate_match_score(self, column: str, aliases: list) -> float:
        """计算字段匹配得分"""
        max_score = 0
        column_lower = column.lower()

        for alias in aliases:
            alias_lower = alias.lower()
            # 完全匹配
            if column_lower == alias_lower:
                return 1.0
            # 包含匹配
            if alias_lower in column_lower or column_lower in alias_lower:
                score = 0.6
                # 更长的 alias 得分更高
                score += min(len(alias) / 10, 0.3)
                max_score = max(max_score, min(score, 0.95))

        return max_score

    def _detect_best_type(self, columns_lower: list) -> str:
        """检测最可能的数据类型"""
        type_scores = {}
        for data_type, fields in self.standard_fields.items():
            score = 0
            for config in fields.values():
                for alias in config["aliases"]:
                    if alias.lower() in columns_lower:
                        score += 1
            type_scores[data_type] = score

        if type_scores:
            return max(type_scores, key=type_scores.get)
        return "sales"

    def apply_mapping(self, df: pd.DataFrame, mappings: list) -> pd.DataFrame:
        """
        应用字段映射，重命名列

        Args:
            df: 原始 DataFrame
            mappings: 映射列表

        Returns:
            映射后的 DataFrame
        """
        rename_map = {}
        for m in mappings:
            excel_col = m["excel_column"]
            std_field = m["standard_field"]
            if excel_col in df.columns:
                rename_map[excel_col] = std_field

        if rename_map:
            df = df.rename(columns=rename_map)

        return df

    def get_mapping_template(self, data_type: str) -> dict:
        """获取指定数据类型的字段模板"""
        fields = self.standard_fields.get(data_type, {})
        templates = []
        for field_name, config in fields.items():
            templates.append({
                "field": field_name,
                "aliases": config["aliases"],
                "type": config["type"],
                "is_required": field_name in self._get_required_fields(data_type),
            })
        return {
            "data_type": data_type,
            "fields": templates,
        }

    def _get_required_fields(self, data_type: str) -> list:
        """获取必填字段"""
        required_map = {
            "sales": ["date", "gmv", "orders"],
            "advertising": ["date", "platform", "spend"],
            "user": ["user_id"],
            "product": ["product_id", "product_name"],
        }
        return required_map.get(data_type, [])


# 全局实例
field_mapper = FieldMapper()
