"""
销售数据分析服务模块
提供多维度的销售数据分析能力
"""

from typing import Optional

import pandas as pd
from pydantic import BaseModel, Field

from app.logger import logger


class SalesOverview(BaseModel):
    """销售概览数据"""
    total_revenue: float = 0.0
    total_orders: int = 0
    avg_order_value: float = 0.0
    total_quantity: int = 0
    unique_products: int = 0
    summary_text: str = ""


class TimeTrendAnalysis(BaseModel):
    """时间趋势分析"""
    daily_trend: list[dict] = Field(default_factory=list)
    weekly_trend: list[dict] = Field(default_factory=list)
    monthly_trend: list[dict] = Field(default_factory=list)
    trend_insights: list[str] = Field(default_factory=list)


class ProductAnalysis(BaseModel):
    """商品分析结果"""
    top_products: list[dict] = Field(default_factory=list)
    low_products: list[dict] = Field(default_factory=list)
    potential_products: list[dict] = Field(default_factory=list)
    category_analysis: list[dict] = Field(default_factory=list)
    product_insights: list[str] = Field(default_factory=list)


class UserAnalysis(BaseModel):
    """用户分析结果"""
    total_users: int = 0
    repeat_users: int = 0
    repeat_rate: float = 0.0
    user_segments: dict = Field(default_factory=dict)
    region_distribution: list[dict] = Field(default_factory=list)
    user_insights: list[str] = Field(default_factory=list)


class AnalysisReport(BaseModel):
    """完整分析报告"""
    overview: SalesOverview = Field(default_factory=SalesOverview)
    time_trend: TimeTrendAnalysis = Field(default_factory=TimeTrendAnalysis)
    product: ProductAnalysis = Field(default_factory=ProductAnalysis)
    user: UserAnalysis = Field(default_factory=UserAnalysis)
    raw_insights: list[str] = Field(default_factory=list)


class SalesAnalysisService:
    """
    销售数据分析服务
    
    提供多维度销售数据分析能力：
    1. 销售概览分析
    2. 时间趋势分析
    3. 商品分析
    4. 用户分析
    """

    def analyze(self, df: pd.DataFrame) -> AnalysisReport:
        """
        执行完整的销售数据分析
        
        Args:
            df: 销售数据DataFrame
            
        Returns:
            AnalysisReport: 完整的分析报告
        """
        logger.info("开始执行销售数据分析...")

        report = AnalysisReport()

        # 1. 销售概览
        logger.info("执行销售概览分析...")
        report.overview = self._analyze_overview(df)

        # 2. 时间趋势
        logger.info("执行时间趋势分析...")
        report.time_trend = self._analyze_time_trend(df)

        # 3. 商品分析
        logger.info("执行商品分析...")
        report.product = self._analyze_products(df)

        # 4. 用户分析
        logger.info("执行用户分析...")
        report.user = self._analyze_users(df)

        # 5. 汇总洞察
        report.raw_insights = self._generate_insights(report)

        logger.info("销售数据分析完成")
        return report

    def _analyze_overview(self, df: pd.DataFrame) -> SalesOverview:
        """
        销售概览分析
        
        计算：总销售额、订单数量、平均客单价、商品种类等
        """
        total_revenue = float(df["订单金额"].sum())
        total_orders = int(df["订单ID"].nunique())
        avg_order_value = total_revenue / total_orders if total_orders > 0 else 0
        total_quantity = int(df["购买数量"].sum())
        unique_products = int(df["商品名称"].nunique())

        # 生成摘要文本
        overview_text = (
            f"本次分析涵盖 {total_orders} 笔订单，"
            f"总销售额达 {total_revenue:,.2f} 元，"
            f"平均客单价 {avg_order_value:,.2f} 元，"
            f"共涉及 {unique_products} 种商品，"
            f"总销量 {total_quantity} 件。"
        )

        return SalesOverview(
            total_revenue=total_revenue,
            total_orders=total_orders,
            avg_order_value=avg_order_value,
            total_quantity=total_quantity,
            unique_products=unique_products,
            summary_text=overview_text,
        )

    def _analyze_time_trend(self, df: pd.DataFrame) -> TimeTrendAnalysis:
        """
        时间趋势分析
        
        分析：每日、每周、每月销售变化趋势
        """
        if "购买时间" not in df.columns:
            return TimeTrendAnalysis(trend_insights=["缺少购买时间数据，无法进行趋势分析"])

        df_copy = df.copy()
        df_copy["购买时间"] = pd.to_datetime(df_copy["购买时间"])
        df_copy = df_copy.dropna(subset=["购买时间"])

        # 每日趋势
        daily = (
            df_copy.groupby(df_copy["购买时间"].dt.date)
            .agg(
                订单数=("订单ID", "nunique"),
                销售额=("订单金额", "sum"),
                销量=("购买数量", "sum"),
            )
            .reset_index()
        )
        daily_trend = [
            {
                "日期": str(row["购买时间"]),
                "订单数": int(row["订单数"]),
                "销售额": float(row["销售额"]),
                "销量": int(row["销量"]),
            }
            for _, row in daily.iterrows()
        ]

        # 每周趋势
        df_copy["周"] = df_copy["购买时间"].dt.isocalendar().week
        df_copy["年"] = df_copy["购买时间"].dt.year
        weekly = (
            df_copy.groupby(["年", "周"])
            .agg(
                订单数=("订单ID", "nunique"),
                销售额=("订单金额", "sum"),
                销量=("购买数量", "sum"),
            )
            .reset_index()
        )
        weekly_trend = [
            {
                "年": int(row["年"]),
                "周": int(row["周"]),
                "订单数": int(row["订单数"]),
                "销售额": float(row["销售额"]),
                "销量": int(row["销量"]),
            }
            for _, row in weekly.iterrows()
        ]

        # 每月趋势
        df_copy["月份"] = df_copy["购买时间"].dt.to_period("M")
        monthly = (
            df_copy.groupby("月份")
            .agg(
                订单数=("订单ID", "nunique"),
                销售额=("订单金额", "sum"),
                销量=("购买数量", "sum"),
            )
            .reset_index()
        )
        monthly_trend = [
            {
                "月份": str(row["月份"]),
                "订单数": int(row["订单数"]),
                "销售额": float(row["销售额"]),
                "销量": int(row["销量"]),
            }
            for _, row in monthly.iterrows()
        ]

        # 趋势洞察
        insights = self._analyze_trend_insights(daily_trend, monthly_trend)

        return TimeTrendAnalysis(
            daily_trend=daily_trend,
            weekly_trend=weekly_trend,
            monthly_trend=monthly_trend,
            trend_insights=insights,
        )

    def _analyze_trend_insights(
        self, daily_trend: list, monthly_trend: list
    ) -> list[str]:
        """分析趋势洞察"""
        insights = []

        if len(monthly_trend) >= 2:
            # 月度环比分析
            for i in range(1, len(monthly_trend)):
                prev = monthly_trend[i - 1]
                curr = monthly_trend[i]
                prev_revenue = prev["销售额"]
                curr_revenue = curr["销售额"]

                if prev_revenue > 0:
                    change = (curr_revenue - prev_revenue) / prev_revenue * 100
                    direction = "增长" if change > 0 else "下降"
                    insights.append(
                        f"{curr['月份']}月销售额较{prev['月份']}月{direction} {abs(change):.1f}%"
                    )

        if daily_trend:
            # 找出销售高峰日
            sorted_days = sorted(daily_trend, key=lambda x: x["销售额"], reverse=True)
            top_day = sorted_days[0]
            insights.append(
                f"销售高峰：{top_day['日期']}，销售额 {top_day['销售额']:,.2f} 元"
            )

        return insights

    def _analyze_products(self, df: pd.DataFrame) -> ProductAnalysis:
        """
        商品分析
        
        分析：高销量商品、低销量商品、潜力商品、分类分析
        """
        # 商品维度聚合
        product_stats = (
            df.groupby("商品名称")
            .agg(
                销售额=("订单金额", "sum"),
                销量=("购买数量", "sum"),
                订单数=("订单ID", "nunique"),
                平均售价=("销售价格", "mean"),
            )
            .reset_index()
            .sort_values("销售额", ascending=False)
        )

        # TOP商品（按销售额）
        top_products = [
            {
                "商品名称": row["商品名称"],
                "销售额": float(row["销售额"]),
                "销量": int(row["销量"]),
                "订单数": int(row["订单数"]),
                "平均售价": float(row["平均售价"]),
            }
            for _, row in product_stats.head(5).iterrows()
        ]

        # 低销量商品
        low_products = [
            {
                "商品名称": row["商品名称"],
                "销售额": float(row["销售额"]),
                "销量": int(row["销量"]),
                "订单数": int(row["订单数"]),
            }
            for _, row in product_stats.tail(5).iterrows()
        ]

        # 潜力商品（销量增长但销售额中等，可能提价空间大）
        avg_revenue = product_stats["销售额"].mean()
        potential_mask = (
            (product_stats["销量"] > product_stats["销量"].median())
            & (product_stats["销售额"] < avg_revenue)
        )
        potential_products = [
            {
                "商品名称": row["商品名称"],
                "销售额": float(row["销售额"]),
                "销量": int(row["销量"]),
                "平均售价": float(row["平均售价"]),
            }
            for _, row in product_stats[potential_mask].head(5).iterrows()
        ]

        # 分类分析
        if "商品分类" in df.columns:
            category_stats = (
                df.groupby("商品分类")
                .agg(
                    销售额=("订单金额", "sum"),
                    销量=("购买数量", "sum"),
                    商品数=("商品名称", "nunique"),
                    订单数=("订单ID", "nunique"),
                )
                .reset_index()
                .sort_values("销售额", ascending=False)
            )
            category_analysis = [
                {
                    "分类": row["商品分类"],
                    "销售额": float(row["销售额"]),
                    "销量": int(row["销量"]),
                    "商品数": int(row["商品数"]),
                    "占比": float(row["销售额"] / category_stats["销售额"].sum() * 100),
                }
                for _, row in category_stats.iterrows()
            ]
        else:
            category_analysis = []

        # 商品洞察
        product_insights = []
        if top_products:
            top = top_products[0]
            product_insights.append(
                f"热销商品：{top['商品名称']}，销售额 {top['销售额']:,.2f} 元"
            )
        if category_analysis:
            top_cat = category_analysis[0]
            product_insights.append(
                f"核心品类：{top_cat['分类']}，贡献 {top_cat['占比']:.1f}% 销售额"
            )

        return ProductAnalysis(
            top_products=top_products,
            low_products=low_products,
            potential_products=potential_products,
            category_analysis=category_analysis,
            product_insights=product_insights,
        )

    def _analyze_users(self, df: pd.DataFrame) -> UserAnalysis:
        """
        用户分析
        
        分析：购买用户数量、复购情况、地区分布、用户分层
        """
        total_users = int(df["用户ID"].nunique())

        # 复购分析
        user_orders = df.groupby("用户ID")["订单ID"].nunique()
        repeat_users = int((user_orders > 1).sum())
        repeat_rate = repeat_users / total_users * 100 if total_users > 0 else 0

        # 用户分层
        if len(user_orders) > 0:
            quantiles = user_orders.quantile([0.25, 0.5, 0.75])
            user_segments = {
                "高价值用户": int((user_orders > quantiles[0.75]).sum()),
                "中价值用户": int(
                    ((user_orders > quantiles[0.25]) & (user_orders <= quantiles[0.75])).sum()
                ),
                "低价值用户": int((user_orders <= quantiles[0.25]).sum()),
                "新用户(仅1单)": int((user_orders == 1).sum()),
            }
        else:
            user_segments = {}

        # 地区分布
        if "地区" in df.columns:
            region_stats = (
                df.groupby("地区")
                .agg(
                    销售额=("订单金额", "sum"),
                    用户数=("用户ID", "nunique"),
                    订单数=("订单ID", "nunique"),
                )
                .reset_index()
                .sort_values("销售额", ascending=False)
            )
            total_revenue = region_stats["销售额"].sum()
            region_distribution = [
                {
                    "地区": row["地区"],
                    "销售额": float(row["销售额"]),
                    "用户数": int(row["用户数"]),
                    "订单数": int(row["订单数"]),
                    "占比": float(row["销售额"] / total_revenue * 100) if total_revenue > 0 else 0,
                }
                for _, row in region_stats.iterrows()
            ]
        else:
            region_distribution = []

        # 用户洞察
        user_insights = []
        user_insights.append(f"总用户数：{total_users} 人")
        user_insights.append(f"复购用户：{repeat_users} 人，复购率 {repeat_rate:.1f}%")

        if region_distribution:
            top_region = region_distribution[0]
            user_insights.append(
                f"核心区域：{top_region['地区']}，销售额占比 {top_region['占比']:.1f}%"
            )

        return UserAnalysis(
            total_users=total_users,
            repeat_users=repeat_users,
            repeat_rate=repeat_rate,
            user_segments=user_segments,
            region_distribution=region_distribution,
            user_insights=user_insights,
        )

    def _generate_insights(self, report: AnalysisReport) -> list[str]:
        """
        汇总所有分析洞察
        
        Args:
            report: 已完成的分析报告
            
        Returns:
            洞察列表
        """
        insights = []

        # 概览洞察
        if report.overview.summary_text:
            insights.append(report.overview.summary_text)

        # 趋势洞察
        insights.extend(report.time_trend.trend_insights)

        # 商品洞察
        insights.extend(report.product.product_insights)

        # 用户洞察
        insights.extend(report.user.user_insights)

        return insights


# 全局服务实例
sales_analysis_service = SalesAnalysisService()
