"""
LLM服务模块
封装大语言模型调用，用于生成智能分析报告、对话、洞察等
支持真实 LLM 调用 + 智能模板降级双模式
支持从模型中心动态加载模型配置
"""

import json
import random
from typing import Optional

from app.config import settings
from app.logger import logger
from database.copilot_models import copilot_db


class LLMService:
    """
    LLM服务

    功能：
    1. 初始化 LLM 连接
    2. 生成销售分析报告
    3. AI 对话
    4. 数据洞察生成
    5. 智能模板降级（无需 LLM 也能生成高质量分析）
    6. 从模型中心动态加载配置
    """

    SYSTEM_PROMPT = """你是一名资深的电商运营分析师，擅长从销售数据中挖掘洞察并提供可执行的运营建议。

请严格按照以下JSON格式输出报告，不要添加任何额外的文字说明：

{
    "summary": "报告摘要（100字以内）",
    "analysis": "详细分析（300-500字，包含关键发现和数据支撑）",
    "recommendations": "运营建议（200-300字，具体可执行）"
}

要求：
1. 使用专业但易懂的语言
2. 数据引用要准确
3. 建议要具体可执行
4. 中文输出"""

    CHAT_SYSTEM_PROMPT = """你是 AI Commerce Growth Agent，一个专业的电商增长助手。
你可以帮助用户分析销售数据、制定营销策略、优化广告投放、管理客户关系等。
回答要专业、简洁、实用，适当使用数据和案例支撑观点。"""

    def __init__(self):
        self.llm = None
        self._initialized = False
        self._llm_available = None
        self._model_config = None
        self._load_default_model_config()

    def _load_default_model_config(self):
        """从模型中心加载默认模型配置"""
        try:
            configs = copilot_db.list_model_configs()
            if configs:
                default_config = None
                for cfg in configs:
                    if cfg.get("is_default"):
                        default_config = cfg
                        break
                if not default_config:
                    default_config = configs[0]
                
                if default_config and default_config.get("api_key"):
                    self._model_config = {
                        "model_name": default_config.get("model_name", ""),
                        "api_key": default_config.get("api_key", ""),
                        "base_url": default_config.get("base_url", ""),
                        "temperature": default_config.get("temperature", 0.3),
                        "max_tokens": default_config.get("max_tokens", 4096),
                        "provider": default_config.get("provider", ""),
                    }
                    logger.info(f"[LLM] 加载模型配置: {default_config.get('model_name')}")
                else:
                    logger.info("[LLM] 模型中心无有效 API Key，使用环境变量配置")
        except Exception as e:
            logger.warning(f"[LLM] 加载模型配置失败: {e}")

    def reload_config(self) -> bool:
        """重新加载模型配置（用户在模型中心更新后调用）"""
        self._initialized = False
        self._llm_available = None
        self.llm = None
        self._load_default_model_config()
        logger.info("[LLM] 模型配置已重新加载")
        return True

    def _get_active_config(self) -> dict:
        """获取当前活跃的模型配置"""
        if self._model_config and self._model_config.get("api_key"):
            return self._model_config
        return {
            "model_name": settings.llm_model,
            "api_key": settings.llm_api_key,
            "base_url": settings.llm_base_url,
            "temperature": settings.llm_temperature,
            "max_tokens": settings.llm_max_tokens,
            "provider": "env",
        }

    @property
    def is_llm_available(self) -> bool:
        if self._llm_available is not None:
            return self._llm_available
        available = self._check_llm_available()
        self._llm_available = available
        return available

    def _check_llm_available(self) -> bool:
        """检测 LLM 是否可用（快速探测）"""
        config = self._get_active_config()
        api_key = config.get("api_key", "")
        
        if not api_key or api_key in ("your-api-key-here", ""):
            logger.info("[LLM] 未配置 API Key，使用智能模板模式")
            return False

        try:
            from langchain_openai import ChatOpenAI

            llm = ChatOpenAI(
                base_url=config.get("base_url", ""),
                api_key=api_key,
                model=config.get("model_name", ""),
                temperature=0.3,
                max_tokens=100,
            )
            response = llm.invoke("ping")
            if response:
                logger.info(
                    f"[LLM] 连接成功: {config.get('model_name')} @ {config.get('base_url')}"
                )
                self._initialized = True
                return True
        except Exception as e:
            logger.warning(f"[LLM] 连接探测失败: {str(e)}")

        logger.info("[LLM] 使用智能模板降级模式")
        return False

    def initialize(self) -> bool:
        """初始化 LLM 连接（延迟检测）"""
        if self._initialized and self.llm is not None:
            return True
        if self._llm_available is False:
            return False

        try:
            from langchain_openai import ChatOpenAI

            config = self._get_active_config()
            self.llm = ChatOpenAI(
                base_url=config.get("base_url", ""),
                api_key=config.get("api_key", ""),
                model=config.get("model_name", ""),
                temperature=config.get("temperature", 0.3),
                max_tokens=config.get("max_tokens", 4096),
            )
            self._initialized = True
            logger.info(
                f"[LLM] 初始化成功: {config.get('model_name')} @ {config.get('base_url')}"
            )
            return True
        except Exception as e:
            logger.warning(f"[LLM] 初始化失败: {str(e)}，使用模板模式")
            self._llm_available = False
            return False

    # ==================== 报告生成 ====================

    def generate_report(self, analysis_data: dict) -> Optional[dict]:
        """基于分析数据生成智能报告"""
        logger.info("开始生成报告...")

        if self.is_llm_available and self.initialize():
            try:
                result = self._generate_report_via_llm(analysis_data)
                if result:
                    return result
            except Exception as e:
                logger.error(f"[LLM] 报告生成失败: {e}，降级为模板")

        return self._generate_report_via_template(analysis_data)

    def _generate_report_via_llm(self, analysis_data: dict) -> Optional[dict]:
        """通过真实 LLM 生成报告"""
        from langchain_core.messages import SystemMessage, HumanMessage
        from langchain_core.prompts import ChatPromptTemplate
        from langchain_core.output_parsers import StrOutputParser

        data_summary = self._prepare_data_for_llm(analysis_data)

        prompt = ChatPromptTemplate.from_messages(
            [
                SystemMessage(content=self.SYSTEM_PROMPT),
                HumanMessage(content=f"请基于以下销售分析数据生成报告：\n\n{data_summary}"),
            ]
        )

        chain = prompt | self.llm | StrOutputParser()
        response = chain.invoke({})
        result = self._parse_llm_response(response)
        if result:
            logger.info("[LLM] 报告生成成功")
        return result

    def _generate_report_via_template(self, analysis_data: dict) -> Optional[dict]:
        """使用智能模板生成报告"""
        logger.info("[LLM] 使用模板模式生成报告")

        overview = analysis_data.get("overview", {})
        sales = overview.get("sales", {})
        ad = overview.get("advertising", {})
        user = overview.get("user", {})
        health = overview.get("overall_health", {})

        gmv = sales.get("gmv", 0)
        gmv_change = sales.get("gmv_change_pct", 0)
        orders = sales.get("orders", 0)
        avg_price = sales.get("avg_order_value", 0)
        roi = ad.get("roi", 0)
        ctr = ad.get("ctr", 0)
        positive_rate = user.get("positive_rate", 0)
        score = health.get("score", 0)

        # Summary
        trend_desc = "增长" if gmv_change >= 0 else "下降"
        summary = (
            f"今日 GMV {trend_desc} {abs(gmv_change):.1f}%，"
            f"达 ¥{gmv:,.0f}，订单 {orders:,} 笔，"
            f"客单价 ¥{avg_price:,.0f}。整体健康度 {score}/100。"
        )

        # Analysis
        analysis_parts = []
        analysis_parts.append(
            f"【销售表现】今日总 GMV 为 ¥{gmv:,.0f}，环比{trend_desc} {abs(gmv_change):.1f}%。"
            f"共成交 {orders:,} 笔订单，平均客单价 ¥{avg_price:,.0f}。"
        )

        if roi >= 1.5:
            analysis_parts.append(
                f"【广告表现】广告 ROI 为 {roi:.1f}%，处于健康区间，CTR {ctr:.2f}%，投放效率良好。"
            )
        elif roi >= 1.0:
            analysis_parts.append(
                f"【广告表现】广告 ROI 为 {roi:.1f}%，接近盈亏平衡线，需要持续优化投放策略。"
            )
        else:
            analysis_parts.append(
                f"【广告表现】广告 ROI 仅 {roi:.1f}%，低于盈亏线，存在投放浪费风险，需立即分析低效投放。"
            )

        if positive_rate >= 80:
            analysis_parts.append(
                f"【用户反馈】好评率 {positive_rate:.1f}%，用户满意度高，品牌口碑良好。"
            )
        elif positive_rate >= 60:
            analysis_parts.append(
                f"【用户反馈】好评率 {positive_rate:.1f}%，处于中等水平，建议关注差评反馈并针对性优化。"
            )
        else:
            analysis_parts.append(
                f"【用户反馈】好评率仅 {positive_rate:.1f}%，用户满意度偏低，存在口碑风险，需紧急介入。"
            )

        analysis = "\n\n".join(analysis_parts)

        # Recommendations
        recs = []
        if gmv_change < 0:
            recs.append(
                f"GMV 环比下滑 {abs(gmv_change):.1f}%，建议：1) 排查库存是否充足 2) 检查广告投放状态 3) 分析竞品动态 4) 考虑短期促销活动拉动"
            )
        else:
            recs.append(
                f"GMV 保持增长态势，建议：1) 分析增长来源（自然流量/付费流量/活动） 2) 加推热销品库存 3) 优化爆款商品详情页转化率"
            )

        if roi < 1.0:
            recs.append(
                "广告 ROI 低于盈亏线，建议：1) 暂停 ROI < 0.5 的低效投放 2) 优化创意素材，进行 A/B 测试 3) 精细化人群定向，排除低转化人群 4) 调整出价策略"
            )
        elif roi < 1.5:
            recs.append(
                "广告 ROI 有优化空间，建议：1) 分析高潜力素材，加大投放预算 2) 提升高转化时段的出价 3) 拓展优质流量渠道"
            )

        if positive_rate < 70:
            recs.append(
                "用户满意度需要提升，建议：1) 批量分析差评关键词 2) 针对性改进产品/服务短板 3) 建立差评快速响应机制 4) 推送关怀礼或补偿券"
            )

        if not recs:
            recs.append("当前各项指标健康，建议继续保持现有策略，关注行业动态和竞品变化。")

        return {
            "summary": summary,
            "analysis": analysis,
            "recommendations": "\n\n".join(recs),
            "mode": "template",
        }

    # ==================== AI 对话 ====================

    def chat(self, messages: list[dict]) -> str:
        """
        AI 对话

        Args:
            messages: 对话历史，格式 [{"role": "user", "content": "..."}, ...]

        Returns:
            AI 回复文本
        """
        if self.is_llm_available and self.initialize():
            try:
                return self._chat_via_llm(messages)
            except Exception as e:
                logger.error(f"[LLM] 对话失败: {e}，降级为模板")

        return self._chat_via_template(messages)

    def _chat_via_llm(self, messages: list[dict]) -> str:
        """通过真实 LLM 对话"""
        from langchain_core.messages import (
            SystemMessage,
            HumanMessage,
            AIMessage,
        )
        from langchain_core.output_parsers import StrOutputParser

        lc_messages = [SystemMessage(content=self.CHAT_SYSTEM_PROMPT)]
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            if role == "user":
                lc_messages.append(HumanMessage(content=content))
            elif role == "assistant":
                lc_messages.append(AIMessage(content=content))

        chain = self.llm | StrOutputParser()
        response = chain.invoke(lc_messages)
        return response

    def _chat_via_template(self, messages: list[dict]) -> str:
        """模板模式对话 - 基于关键词匹配生成回复"""
        if not messages:
            return "你好！我是 AI 电商增长助手，可以帮你分析销售数据、制定增长策略、优化广告投放。你想了解什么？"

        last_msg = messages[-1].get("content", "") if messages else ""
        last_lower = last_msg.lower()

        response_templates = [
            {
                "keywords": ["销售", "gmv", "业绩", "营收", "收入"],
                "response": "关于销售数据分析，我可以提供以下服务：\n\n1. **实时 GMV 监控** - 按日/周/月追踪销售额变化\n2. **趋势预测** - 基于历史数据预测未来 7-30 天销售走势\n3. **热销品分析** - 识别爆款商品和滞销商品\n4. **渠道归因** - 分析各流量渠道的销售贡献\n\n你可以在「经营概览」页面查看详细数据，或点击「AI 洞察」获取智能分析。",
            },
            {
                "keywords": ["广告", "投放", "roi", "ctr", "cpc", "推广"],
                "response": "广告投放优化是提升 ROI 的关键，我可以帮你：\n\n1. **诊断广告效果** - 分析 CTR/CVR/ROI 等核心指标\n2. **素材优化建议** - 基于高表现素材生成优化方向\n3. **出价策略调整** - 根据转化效率动态调整出价\n4. **人群定向优化** - 识别高价值人群画像\n\n建议先在「AI 洞察」页面查看广告相关的异常告警。",
            },
            {
                "keywords": ["用户", "客户", "留存", "复购", "流失"],
                "response": "用户增长与留存是长期价值的核心，我可以协助：\n\n1. **流失预警** - 识别高风险流失用户，提前干预\n2. **复购激励** - 基于 RFM 模型推荐复购策略\n3. **用户分层** - 按价值/活跃度进行用户分层运营\n4. **满意度监控** - 分析评论情感，发现体验痛点\n\n可在「经营概览 - 用户指标」查看相关数据。",
            },
            {
                "keywords": ["竞品", "对手", "市场", "竞争"],
                "response": "竞品分析帮助我们找准市场定位：\n\n1. **价格监控** - 实时追踪竞品价格变化\n2. **卖点对比** - 对比产品差异化优势\n3. **市场排名** - 监控关键品类的市场位置\n4. **营销策略洞察** - 分析竞品推广活动和效果\n\n竞品数据在「AI 洞察」模块的竞品威胁检测中体现。",
            },
            {
                "keywords": ["预测", "未来", "趋势", "增长"],
                "response": "预测功能可以帮助你提前布局：\n\n1. **销售预测** - 预测未来 7-30 天 GMV 和订单量\n2. **爆款预测** - 识别有潜力成为爆款的商品\n3. **风险预警** - 提前发现销售下滑和流失风险\n4. **实验设计** - 设计 A/B 实验验证策略效果\n\n所有预测均可在 Dashboard 的「预测中心」查看。",
            },
            {
                "keywords": ["报告", "日报", "总结", "分析"],
                "response": "日报功能提供每日经营全景总结：\n\n1. 每日自动生成，涵盖销售/广告/用户/内容四大维度\n2. 包含 AI 增长洞察和可执行的运营建议\n3. 支持历史日报查询和对比\n4. 可在「经营概览」页面点击「生成日报」手动触发\n\n当前系统支持 Markdown 格式输出。",
            },
            {
                "keywords": ["你好", "hi", "hello", "在吗", "hello"],
                "response": "你好！👋 我是 AI Commerce Growth Agent，你的智能电商增长助手。\n\n我可以帮你：\n- 📊 分析销售数据和经营指标\n- 🎯 优化广告投放和营销策略\n- 👥 管理用户增长和复购\n- 🔍 监控竞品和市场动态\n- 📈 预测趋势和识别增长机会\n\n请输入你的问题，我随时为你服务！",
            },
            {
                "keywords": ["功能", "能做什么", "能力", "介绍"],
                "response": "我的核心能力包括：\n\n**📊 数据分析**\n- 经营指标实时监控\n- 多维度数据钻取分析\n- AI 智能洞察生成\n\n**🎯 策略执行**\n- 销售预测与库存建议\n- 广告投放优化方案\n- 用户分层运营策略\n- 内容创作与种草\n\n**🤖 Agent 协作**\n- 销售分析 Agent\n- 广告优化 Agent\n- 竞品监控 Agent\n- 内容生成 Agent\n\n你可以在左侧菜单的各模块中体验完整功能。",
            },
        ]

        for template in response_templates:
            if any(kw in last_lower or kw in last_msg for kw in template["keywords"]):
                return template["response"]

        # Default response
        return (
            "我收到了你的问题。作为 AI 电商增长助手，我可以为你提供以下方面的帮助：\n\n"
            "1. **经营数据分析** - 销售、广告、用户等多维度指标分析\n"
            "2. **增长策略建议** - 基于数据的可执行运营建议\n"
            "3. **广告投放优化** - ROI 提升、素材优化、出价策略\n"
            "4. **用户运营** - 留存、复购、流失预警\n"
            "5. **竞品监控** - 市场动态和竞品分析\n\n"
            "请具体描述你的问题，比如「今天广告 ROI 低怎么办？」或「如何提升复购率？」，我会给出更有针对性的建议。"
        )

    # ==================== 洞察生成 ====================

    def generate_insights(self, data: dict) -> list[dict]:
        """
        基于数据生成 AI 洞察列表

        Args:
            data: 业务数据

        Returns:
            洞察列表 [{level, title, reason, suggestion}]
        """
        if self.is_llm_available and self.initialize():
            try:
                return self._generate_insights_via_llm(data)
            except Exception as e:
                logger.error(f"[LLM] 洞察生成失败: {e}")

        return self._generate_insights_via_template(data)

    def _generate_insights_via_llm(self, data: dict) -> list[dict]:
        """通过 LLM 生成洞察"""
        from langchain_core.messages import SystemMessage, HumanMessage
        from langchain_core.prompts import ChatPromptTemplate
        from langchain_core.output_parsers import StrOutputParser

        insight_prompt = """你是电商运营洞察专家。请分析以下数据，生成 3-5 条关键洞察。
洞察格式为 JSON 数组：
[{"level": "critical|warning|opportunity", "title": "洞察标题", "reason": "数据支撑", "suggestion": "行动建议"}]

要求：
- level: critical(紧急) / warning(警告) / opportunity(机会)
- 每条洞察必须有具体数据支撑
- 建议要具体可执行
- 中文输出，仅返回 JSON 数组"""

        data_text = json.dumps(data, ensure_ascii=False, indent=2)
        prompt = ChatPromptTemplate.from_messages(
            [
                SystemMessage(content=insight_prompt),
                HumanMessage(content=f"请分析以下运营数据：\n\n{data_text}"),
            ]
        )

        chain = prompt | self.llm | StrOutputParser()
        response = chain.invoke({})

        try:
            json_start = response.find("[")
            json_end = response.rfind("]") + 1
            if json_start >= 0 and json_end > 0:
                return json.loads(response[json_start:json_end])
        except json.JSONDecodeError:
            pass

        return []

    def _generate_insights_via_template(self, data: dict) -> list[dict]:
        """模板模式生成洞察"""
        insights = []

        sales = data.get("sales", {})
        gmv_change = sales.get("gmv_change_pct", 0)
        orders = sales.get("orders", 0)

        ad = data.get("advertising", {})
        roi = ad.get("roi", 0)
        ctr = ad.get("ctr", 0)
        spend = ad.get("spend", 0)

        if gmv_change <= -20:
            insights.append(
                {
                    "level": "critical",
                    "title": "GMV 严重下滑",
                    "reason": f"GMV 日环比下降 {abs(gmv_change):.1f}%，远低于安全线",
                    "suggestion": "立即排查库存/广告/竞品，启动应急促销方案",
                }
            )
        elif gmv_change <= -10:
            insights.append(
                {
                    "level": "warning",
                    "title": "GMV 明显下降",
                    "reason": f"GMV 日环比下降 {abs(gmv_change):.1f}%",
                    "suggestion": "检查广告投放状态，分析热销品排名变化",
                }
            )
        elif gmv_change >= 15:
            insights.append(
                {
                    "level": "opportunity",
                    "title": "GMV 显著增长",
                    "reason": f"GMV 日环比增长 {gmv_change:.1f}%",
                    "suggestion": "分析增长原因，加大优质商品库存，扩大投放",
                }
            )

        if roi < 0.8 and spend > 0:
            insights.append(
                {
                    "level": "critical",
                    "title": "广告 ROI 严重亏损",
                    "reason": f"ROI 仅 {roi:.2f}%，远低于盈亏线，当前花费 ¥{spend:,.0f}",
                    "suggestion": "立即暂停低效广告，重新规划投放策略和创意",
                }
            )
        elif roi < 1.0 and spend > 0:
            insights.append(
                {
                    "level": "warning",
                    "title": "广告 ROI 低于盈亏线",
                    "reason": f"ROI 为 {roi:.2f}%，低于 100% 盈亏平衡线",
                    "suggestion": "优化广告素材和人群定向，提升 CVR",
                }
            )

        if ctr < 1.0 and ad.get("impressions", 0) > 5000:
            insights.append(
                {
                    "level": "warning",
                    "title": "CTR 点击率偏低",
                    "reason": f"CTR 仅 {ctr:.2f}%，低于行业 2-5% 平均水平",
                    "suggestion": "优化主图和标题，进行 A/B 测试，提升首屏吸引力",
                }
            )

        if orders > 0 and orders < 100:
            insights.append(
                {
                    "level": "opportunity",
                    "title": "订单量有增长空间",
                    "reason": f"当前日订单 {orders} 笔，规模较小",
                    "suggestion": "加大推广力度，考虑直通车/引力魔方引流",
                }
            )

        if not insights:
            insights.append(
                {
                    "level": "opportunity",
                    "title": "整体表现平稳",
                    "reason": "各项指标处于正常区间",
                    "suggestion": "持续优化用户体验和内容质量，探索新增长机会",
                }
            )

        return insights

    # ==================== 数据准备和解析 ====================

    def _prepare_data_for_llm(self, analysis_data: dict) -> str:
        parts = []

        overview = analysis_data.get("overview", {})
        parts.append("【销售概览】")
        parts.append(f"- 总销售额: ¥{overview.get('total_revenue', 0):,.2f}")
        parts.append(f"- 订单数: {overview.get('total_orders', 0)}笔")
        parts.append(f"- 平均客单价: ¥{overview.get('avg_order_value', 0):,.2f}")
        parts.append(f"- 商品种类: {overview.get('unique_products', 0)}种")

        trend = analysis_data.get("time_trend", {})
        if trend.get("trend_insights"):
            parts.append("\n【趋势分析】")
            for insight in trend["trend_insights"][:5]:
                parts.append(f"- {insight}")

        product = analysis_data.get("product", {})
        if product.get("top_products"):
            parts.append("\n【热销商品TOP5】")
            for i, p in enumerate(product["top_products"], 1):
                parts.append(f"- {i}. {p.get('商品名称', '')}: ¥{p.get('销售额', 0):,.2f}")

        return "\n".join(parts)

    def _parse_llm_response(self, response: str) -> Optional[dict]:
        try:
            json_start = response.find("{")
            json_end = response.rfind("}") + 1
            if json_start == -1 or json_end == 0:
                return None

            json_str = response[json_start:json_end]
            result = json.loads(json_str)

            if "summary" in result or "analysis" in result:
                return {
                    "summary": result.get("summary", ""),
                    "analysis": result.get("analysis", ""),
                    "recommendations": result.get("recommendations", ""),
                }
            return None
        except json.JSONDecodeError as e:
            logger.error(f"JSON解析失败: {str(e)}")
            return None

    def get_service_status(self) -> dict:
        """获取 LLM 服务状态（快速返回，不触发慢速连接探测）"""
        config = self._get_active_config()
        api_key = config.get("api_key", "")
        
        has_valid_key = bool(api_key) and api_key not in ("your-api-key-here", "")
        
        return {
            "llm_available": self._llm_available if self._llm_available is not None else has_valid_key,
            "mode": "real_llm" if (self._llm_available or (self._llm_available is None and has_valid_key)) else "template",
            "model": config.get("model_name"),
            "base_url": config.get("base_url"),
            "provider": config.get("provider", "env"),
            "source": "model_center" if self._model_config else "env",
            "initialized": self._initialized,
            "has_api_key": has_valid_key,
        }


# 全局 LLM 服务实例
llm_service = LLMService()