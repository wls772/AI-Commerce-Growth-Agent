"""
Data Validator Service - 数据质量校验服务
检查数据完整性、异常值、格式正确性
"""

from typing import Optional

import pandas as pd
import numpy as np

from app.logger import logger


class DataValidator:
    """数据校验器"""

    def __init__(self):
        self.validation_rules = {
            "date": self._validate_date,
            "number": self._validate_number,
            "integer": self._validate_integer,
            "string": self._validate_string,
        }

    def validate(
        self,
        df: pd.DataFrame,
        data_type: str,
        mappings: list = None,
    ) -> dict:
        """
        执行数据质量校验

        Returns:
            {
                "quality_score": float,
                "total_rows": int,
                "valid_rows": int,
                "issues": [{"type": str, "column": str, "message": str, "count": int}],
                "warnings": [{"type": str, "column": str, "message": str, "count": int}],
                "suggestions": [str],
            }
        """
        issues = []
        warnings = []
        suggestions = []

        total_rows = len(df)
        if total_rows == 0:
            return {
                "quality_score": 0,
                "total_rows": 0,
                "valid_rows": 0,
                "issues": [{"type": "error", "column": "", "message": "数据为空", "count": 0}],
                "warnings": [],
                "suggestions": ["请上传包含数据的文件"],
            }

        # 1. 检查必填字段
        required_fields = self._get_required_fields(data_type)
        for field in required_fields:
            if field not in df.columns:
                issues.append({
                    "type": "error",
                    "column": field,
                    "message": f"缺少必填字段: {field}",
                    "count": total_rows,
                })

        # 2. 检查空值
        for column in df.columns:
            null_count = df[column].isna().sum()
            if null_count > 0:
                null_pct = round(null_count / total_rows * 100, 2)
                if null_pct > 20:
                    issues.append({
                        "type": "error",
                        "column": column,
                        "message": f"空值过多: {null_count}行 ({null_pct}%)",
                        "count": int(null_count),
                    })
                elif null_pct > 5:
                    warnings.append({
                        "type": "warning",
                        "column": column,
                        "message": f"存在空值: {null_count}行 ({null_pct}%)",
                        "count": int(null_count),
                    })

        # 3. 检查数据类型
        if mappings:
            self._check_data_types(df, mappings, issues, warnings)

        # 4. 检查异常值
        self._check_outliers(df, data_type, warnings)

        # 5. 检查重复值
        duplicate_count = df.duplicated().sum()
        if duplicate_count > 0:
            dup_pct = round(duplicate_count / total_rows * 100, 2)
            warnings.append({
                "type": "warning",
                "column": "",
                "message": f"存在重复行: {duplicate_count}行 ({dup_pct}%)",
                "count": int(duplicate_count),
            })

        # 6. 计算质量分数
        error_weight = len(issues) * 15
        warning_weight = len(warnings) * 5
        quality_score = max(0, 100 - error_weight - warning_weight)

        # 7. 计算有效行数
        invalid_mask = pd.Series([False] * total_rows)
        for issue in issues:
            if issue["column"] and issue["column"] in df.columns:
                invalid_mask = invalid_mask | df[issue["column"]].isna()
        valid_rows = int(total_rows - invalid_mask.sum())

        # 8. 生成建议
        if issues:
            suggestions.append("请修复错误字段后重新导入")
        if warnings:
            suggestions.append("建议处理警告项以提升数据质量")
        if quality_score >= 80:
            suggestions.append("数据质量良好，可直接导入")
        elif quality_score >= 60:
            suggestions.append("数据质量合格，建议优化后导入")

        return {
            "quality_score": quality_score,
            "total_rows": total_rows,
            "valid_rows": valid_rows,
            "issues": issues,
            "warnings": warnings,
            "suggestions": suggestions,
            "is_valid": quality_score >= 60 and len(issues) == 0,
        }

    def _check_data_types(self, df: pd.DataFrame, mappings: list, issues: list, warnings: list):
        """检查数据类型正确性"""
        for mapping in mappings:
            std_field = mapping.get("standard_field", "")
            expected_type = mapping.get("data_type", "string")
            column = mapping.get("excel_column", "")

            if column not in df.columns:
                continue

            try:
                if expected_type == "number":
                    converted = pd.to_numeric(df[column], errors="coerce")
                    invalid_count = converted.isna().sum() - df[column].isna().sum()
                    if invalid_count > 0:
                        warnings.append({
                            "type": "warning",
                            "column": column,
                            "message": f"数值类型转换失败: {invalid_count}行",
                            "count": int(invalid_count),
                        })

                elif expected_type == "integer":
                    converted = pd.to_numeric(df[column], errors="coerce")
                    invalid_count = converted.isna().sum() - df[column].isna().sum()
                    if invalid_count > 0:
                        warnings.append({
                            "type": "warning",
                            "column": column,
                            "message": f"整数类型转换失败: {invalid_count}行",
                            "count": int(invalid_count),
                        })

                elif expected_type == "date":
                    converted = pd.to_datetime(df[column], errors="coerce")
                    invalid_count = converted.isna().sum() - df[column].isna().sum()
                    if invalid_count > 0:
                        warnings.append({
                            "type": "warning",
                            "column": column,
                            "message": f"日期格式无效: {invalid_count}行",
                            "count": int(invalid_count),
                        })

            except Exception as e:
                logger.warning(f"[Validator] 类型检查失败: {column}, {str(e)}")

    def _check_outliers(self, df: pd.DataFrame, data_type: str, warnings: list):
        """检查数值异常值"""
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        for col in numeric_cols:
            series = df[col].dropna()
            if len(series) < 10:
                continue

            try:
                # 使用 IQR 方法检测异常值
                q1 = series.quantile(0.25)
                q3 = series.quantile(0.75)
                iqr = q3 - q1
                lower_bound = q1 - 3 * iqr
                upper_bound = q3 + 3 * iqr

                outliers = series[(series < lower_bound) | (series > upper_bound)]
                if len(outliers) > 0:
                    outlier_pct = round(len(outliers) / len(series) * 100, 2)
                    if outlier_pct > 5:
                        warnings.append({
                            "type": "warning",
                            "column": col,
                            "message": f"存在异常值: {len(outliers)}行 ({outlier_pct}%)",
                            "count": len(outliers),
                        })

            except Exception:
                pass

    def _get_required_fields(self, data_type: str) -> list:
        """获取必填字段"""
        required_map = {
            "sales": ["date", "gmv", "orders"],
            "advertising": ["date", "platform", "spend"],
            "user": ["user_id"],
            "product": ["product_id", "product_name"],
        }
        return required_map.get(data_type, [])

    def _validate_date(self, series: pd.Series) -> dict:
        """验证日期字段"""
        try:
            converted = pd.to_datetime(series, errors="coerce")
            invalid_count = int(converted.isna().sum())
            return {
                "valid": invalid_count == 0,
                "invalid_count": invalid_count,
                "message": f"日期格式{'正确' if invalid_count == 0 else f'无效: {invalid_count}行'}",
            }
        except Exception as e:
            return {"valid": False, "invalid_count": len(series), "message": str(e)}

    def _validate_number(self, series: pd.Series) -> dict:
        """验证数值字段"""
        try:
            converted = pd.to_numeric(series, errors="coerce")
            invalid_count = int(converted.isna().sum() - series.isna().sum())
            return {
                "valid": invalid_count == 0,
                "invalid_count": invalid_count,
                "message": f"数值类型{'正确' if invalid_count == 0 else f'错误: {invalid_count}行'}",
            }
        except Exception as e:
            return {"valid": False, "invalid_count": len(series), "message": str(e)}

    def _validate_integer(self, series: pd.Series) -> dict:
        """验证整数字段"""
        try:
            converted = pd.to_numeric(series, errors="coerce")
            invalid_count = int(converted.isna().sum() - series.isna().sum())
            is_integer = converted.dropna().apply(lambda x: float(x) == int(x)).all()
            return {
                "valid": invalid_count == 0 and is_integer,
                "invalid_count": invalid_count,
                "message": f"整数类型{'正确' if invalid_count == 0 and is_integer else f'问题: {invalid_count}行'}",
            }
        except Exception as e:
            return {"valid": False, "invalid_count": len(series), "message": str(e)}

    def _validate_string(self, series: pd.Series) -> dict:
        """验证字符串字段"""
        empty_count = int(series.isna().sum() + (series.astype(str).str.strip() == "").sum())
        return {
            "valid": empty_count == 0,
            "invalid_count": empty_count,
            "message": f"字符串字段{'正确' if empty_count == 0 else f'为空: {empty_count}行'}",
        }


# 全局实例
data_validator = DataValidator()
