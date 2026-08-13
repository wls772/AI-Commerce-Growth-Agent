"""
Content Generator Tool - 内容生成工具

功能：调用LLM生成电商营销内容
支持：标题生成、详情页、小红书、短视频脚本、广告文案
降级：LLM不可用时自动使用模板生成

设计模式：
1. LLM + 模板降级（参考 llm_service.py）
2. 每种内容类型独立的 Prompt 模板
3. 结构化输出（Pydantic 数据模型）
"""

import json
from typing import Optional
from datetime import datetime

from pydantic import BaseModel, Field

from app.config import settings
from app.logger import logger


# ==================== 数据模型 ====================

class TitleVersion(BaseModel):
    """标题版本"""
    title: str
    version: str = "A"  # A/B/C版本
    keywords: list[str] = Field(default_factory=list)
    search_volume: str = "中"  # 高/中/低


class DetailPageSection(BaseModel):
    """详情页段落"""
    section_type: str  # 痛点/方案/优势/信任/行动
    title: str
    content: str


class DetailPage(BaseModel):
    """商品详情页"""
    product: str
    sections: list[DetailPageSection]
    structure: str = "痛点→方案→优势→信任→行动"


class XiaohongshuPost(BaseModel):
    """小红书笔记"""
    title: str
    content: str
    style: str = "宝妈分享"  # 宝妈分享/测评/经验分享/种草
    tags: list[str] = Field(default_factory=list)


class VideoScriptScene(BaseModel):
    """短视频场景"""
    time_mark: str  # 0-3s, 3-10s, 10-25s
    visual: str
    audio: str


class VideoScript(BaseModel):
    """短视频脚本"""
    duration: str  # 15s/30s/60s
    hook: str  # 开头钩子
    scenes: list[VideoScriptScene]
    cta: str  # 行动号召


class AdCopy(BaseModel):
    """广告文案"""
    platform: str  # 信息流/搜索/社交媒体
    headline: str
    description: str
    cta: str


class ContentGeneratorTool:
    """
    内容生成工具
    
    功能：
    1. 商品标题生成（多版本+关键词分析）
    2. 商品详情页生成（痛点-方案结构）
    3. 小红书内容生成（多风格）
    4. 短视频脚本生成（多时长）
    5. 广告文案生成（多平台）
    """
    
    # 标题生成 Prompt 模板
    TITLE_PROMPT = """你是一名资深电商文案策划。请为以下商品生成3个版本的电商标题（A/B/C版本）。

商品：{product}
平台：{platform}
品牌调性：{brand_tone}
核心卖点：{selling_points}
目标用户：{target_user}
营销目标：{goal}

要求：
1. 每个标题不超过30字
2. 包含3-5个高搜索量关键词
3. 突出1-2个核心卖点
4. 适合电商平台SEO
5. 直接返回JSON格式，不要额外说明

返回格式：
{{
    "titles": [
        {{"version": "A", "title": "标题A", "keywords": ["关键词1", "关键词2"], "search_volume": "高"}},
        {{"version": "B", "title": "标题B", "keywords": ["关键词1", "关键词2"], "search_volume": "中"}},
        {{"version": "C", "title": "标题C", "keywords": ["关键词1", "关键词2"], "search_volume": "高"}}
    ]
}}"""

    # 小红书内容 Prompt 模板
    XIAOHONGSHU_PROMPT = """你是一名资深小红书内容策划。请为以下商品生成小红书推广内容。

商品：{product}
品牌调性：{brand_tone}
核心卖点：{selling_points}
目标用户：{target_user}
营销目标：{goal}
竞品差异化：{differentiation}

要求：
1. 生成5个吸引人的标题（含emoji）
2. 生成3篇不同风格的笔记（宝妈分享/测评/种草）
3. 每篇300-500字
4. 包含5-8个热门标签
5. 直接返回JSON格式

返回格式：
{{
    "titles": ["标题1", "标题2", "标题3", "标题4", "标题5"],
    "posts": [
        {{"title": "笔记标题", "content": "笔记正文", "style": "宝妈分享", "tags": ["标签1", "标签2"]}}
    ]
}}"""

    # 详情页 Prompt 模板
    DETAIL_PAGE_PROMPT = """你是一名资深电商详情页策划。请为以下商品生成商品详情页内容。

商品：{product}
平台：{platform}
品牌调性：{brand_tone}
核心卖点：{selling_points}
目标用户：{target_user}
用户痛点：{pain_points}
竞品差异化：{differentiation}

要求：
1. 按照「痛点→解决方案→产品优势→信任背书→购买行动」结构
2. 每个部分2-3段，总计300-500字
3. 语言具有说服力，直击用户痛点
4. 直接返回JSON格式

返回格式：
{{
    "sections": [
        {{"section_type": "痛点", "title": "用户的困扰", "content": "痛点描述..."}},
        {{"section_type": "解决方案", "title": "我们的答案", "content": "解决方案..."}},
        {{"section_type": "产品优势", "title": "为什么选择我们", "content": "优势说明..."}},
        {{"section_type": "信任背书", "title": "品质保证", "content": "认证/口碑..."}},
        {{"section_type": "购买行动", "title": "立即行动", "content": "CTA..."}}
    ]
}}"""

    def __init__(self):
        """初始化内容生成工具"""
        self.llm = None
        self._initialized = False
        self._use_llm = bool(settings.llm_api_key)

    def _initialize_llm(self) -> bool:
        """初始化LLM连接"""
        if self._initialized and self.llm is not None:
            return True

        if not self._use_llm:
            logger.info("[ContentGenerator] 未配置LLM API Key，使用模板降级模式")
            return False

        try:
            from langchain_openai import ChatOpenAI

            self.llm = ChatOpenAI(
                base_url=settings.llm_base_url,
                api_key=settings.llm_api_key,
                model=settings.llm_model,
                temperature=0.7,
                max_tokens=2000,
            )
            self._initialized = True
            logger.info(f"[ContentGenerator] LLM初始化成功: {settings.llm_model}")
            return True

        except Exception as e:
            logger.warning(f"[ContentGenerator] LLM初始化失败: {str(e)}，使用模板降级")
            self._use_llm = False
            return False

    # ==================== 核心方法 ====================

    def generate_titles(
        self,
        product: str,
        platform: str = "淘宝",
        brand_tone: str = "",
        selling_points: str = "",
        target_user: str = "",
        goal: str = "",
        count: int = 3,
    ) -> dict:
        """
        生成商品标题

        Args:
            product: 商品名称
            platform: 目标平台
            brand_tone: 品牌调性
            selling_points: 核心卖点
            target_user: 目标用户
            goal: 营销目标
            count: 标题版本数

        Returns:
            {"titles": [{"title": str, "version": str, "keywords": [], "search_volume": str}]}
        """
        logger.info(f"[ContentGenerator] 生成标题: product='{product}', platform='{platform}'")

        context = {
            "product": product,
            "platform": platform,
            "brand_tone": brand_tone or "专业可靠、值得信赖",
            "selling_points": selling_points or "高品质、好体验",
            "target_user": target_user or "注重品质的消费者",
            "goal": goal or "提升销量",
        }

        # 尝试LLM生成
        if self._use_llm and self._initialize_llm():
            try:
                prompt = self.TITLE_PROMPT.format(**context)
                llm_result = self._call_llm(prompt)
                if llm_result:
                    parsed = self._parse_json_response(llm_result)
                    if parsed and "titles" in parsed:
                        titles = parsed["titles"][:count]
                        logger.info(f"[ContentGenerator] LLM标题生成成功: {len(titles)}个")
                        return {"titles": titles}
            except Exception as e:
                logger.warning(f"[ContentGenerator] LLM标题生成失败: {str(e)}")

        # 降级到模板生成
        logger.info("[ContentGenerator] 使用模板降级生成标题")
        return self._generate_titles_template(product, platform, context, count)

    def generate_detail_page(
        self,
        product: str,
        platform: str = "淘宝",
        brand_tone: str = "",
        selling_points: str = "",
        target_user: str = "",
        pain_points: str = "",
        differentiation: str = "",
    ) -> dict:
        """
        生成商品详情页

        Args:
            product: 商品名称
            platform: 目标平台
            brand_tone: 品牌调性
            selling_points: 核心卖点
            target_user: 目标用户
            pain_points: 用户痛点
            differentiation: 竞品差异化

        Returns:
            DetailPage 结构
        """
        logger.info(f"[ContentGenerator] 生成详情页: product='{product}'")

        context = {
            "product": product,
            "platform": platform,
            "brand_tone": brand_tone or "专业可靠、值得信赖",
            "selling_points": selling_points or "高品质、好体验",
            "target_user": target_user or "注重品质的消费者",
            "pain_points": pain_points or "担心效果不好、浪费钱",
            "differentiation": differentiation or "品质更优、体验更好",
        }

        # 尝试LLM生成
        if self._use_llm and self._initialize_llm():
            try:
                prompt = self.DETAIL_PAGE_PROMPT.format(**context)
                llm_result = self._call_llm(prompt)
                if llm_result:
                    parsed = self._parse_json_response(llm_result)
                    if parsed and "sections" in parsed:
                        logger.info("[ContentGenerator] LLM详情页生成成功")
                        return {
                            "product": product,
                            "sections": parsed["sections"],
                            "structure": "痛点→方案→优势→信任→行动",
                        }
            except Exception as e:
                logger.warning(f"[ContentGenerator] LLM详情页生成失败: {str(e)}")

        # 降级到模板生成
        logger.info("[ContentGenerator] 使用模板降级生成详情页")
        return self._generate_detail_page_template(product, context)

    def generate_xiaohongshu(
        self,
        product: str,
        brand_tone: str = "",
        selling_points: str = "",
        target_user: str = "",
        goal: str = "",
        differentiation: str = "",
    ) -> dict:
        """
        生成小红书内容

        Args:
            product: 商品名称
            brand_tone: 品牌调性
            selling_points: 核心卖点
            target_user: 目标用户
            goal: 营销目标
            differentiation: 竞品差异化

        Returns:
            {"titles": [], "posts": []}
        """
        logger.info(f"[ContentGenerator] 生成小红书内容: product='{product}'")

        context = {
            "product": product,
            "brand_tone": brand_tone or "真实分享、用心推荐",
            "selling_points": selling_points or "好用、值得回购",
            "target_user": target_user or "追求美好生活的女性用户",
            "goal": goal or "种草转化",
            "differentiation": differentiation or "效果更好、性价比更高",
        }

        # 尝试LLM生成
        if self._use_llm and self._initialize_llm():
            try:
                prompt = self.XIAOHONGSHU_PROMPT.format(**context)
                llm_result = self._call_llm(prompt)
                if llm_result:
                    parsed = self._parse_json_response(llm_result)
                    if parsed and "titles" in parsed:
                        logger.info("[ContentGenerator] LLM小红书生成成功")
                        return {
                            "titles": parsed["titles"][:10],
                            "posts": parsed.get("posts", [])[:5],
                        }
            except Exception as e:
                logger.warning(f"[ContentGenerator] LLM小红书生成失败: {str(e)}")

        # 降级到模板生成
        logger.info("[ContentGenerator] 使用模板降级生成小红书内容")
        return self._generate_xiaohongshu_template(product, context)

    # ==================== LLM 调用 ====================

    def _call_llm(self, prompt: str) -> Optional[str]:
        """调用LLM"""
        try:
            from langchain_core.messages import SystemMessage, HumanMessage
            from langchain_core.prompts import ChatPromptTemplate
            from langchain_core.output_parsers import StrOutputParser

            system_msg = SystemMessage(
                content="你是一名资深的电商内容策划专家，擅长撰写吸引消费者的营销文案。请严格按照JSON格式输出。"
            )
            human_msg = HumanMessage(content=prompt)

            chat_prompt = ChatPromptTemplate.from_messages([system_msg, human_msg])
            chain = chat_prompt | self.llm | StrOutputParser()
            response = chain.invoke({})
            return response

        except Exception as e:
            logger.error(f"[ContentGenerator] LLM调用失败: {str(e)}")
            return None

    def _parse_json_response(self, response: str) -> Optional[dict]:
        """解析LLM返回的JSON"""
        try:
            json_start = response.find("{")
            json_end = response.rfind("}") + 1
            if json_start == -1 or json_end == 0:
                return None
            json_str = response[json_start:json_end]
            return json.loads(json_str)
        except json.JSONDecodeError:
            logger.warning("[ContentGenerator] JSON解析失败")
            return None

    # ==================== 模板降级 ====================

    def _generate_titles_template(
        self, product: str, platform: str, context: dict, count: int
    ) -> dict:
        """模板降级 - 生成标题"""
        base_titles = [
            {
                "version": "A",
                "title": f"{product} | {context['selling_points']} | 专为{context['target_user']}打造",
                "keywords": [product, context["selling_points"].split("、")[0], "高品质", "推荐"],
                "search_volume": "高",
            },
            {
                "version": "B",
                "title": f"【新品】{product} {context['brand_tone']} {context['selling_points']}",
                "keywords": [product, "新品", context["brand_tone"].split("、")[0], "爆款"],
                "search_volume": "高",
            },
            {
                "version": "C",
                "title": f"{product} 怎么样？{context['target_user']}都在用的{context['selling_points']}产品",
                "keywords": [product, "怎么样", context["target_user"].split("、")[0], "测评"],
                "search_volume": "中",
            },
            {
                "version": "D",
                "title": f"限时特惠 | {product} {context['selling_points']} 今日下单享折扣",
                "keywords": [product, "特惠", context["selling_points"].split("、")[0], "折扣"],
                "search_volume": "高",
            },
            {
                "version": "E",
                "title": f"{product} {context['selling_points']} 深度测评 | 值不值得买？",
                "keywords": [product, "测评", "值得买", context["selling_points"].split("、")[0]],
                "search_volume": "中",
            },
        ]
        return {"titles": base_titles[:count]}

    def _generate_detail_page_template(self, product: str, context: dict) -> dict:
        """模板降级 - 生成详情页"""
        sections = [
            {
                "section_type": "痛点",
                "title": "您是否也遇到这些困扰？",
                "content": f"作为{context['target_user']}，选择{product}时是否面临{context['pain_points']}的问题？市面上产品琳琅满目，却难以找到真正适合自己的那一款。",
            },
            {
                "section_type": "解决方案",
                "title": "我们为您带来理想之选",
                "content": f"{product}专注于为{context['target_user']}提供优质体验，以{context['brand_tone']}的理念，解决您的核心需求。",
            },
            {
                "section_type": "产品优势",
                "title": "为什么选择我们",
                "content": f"✅ {context['selling_points']}\n✅ {context['differentiation']}\n✅ 严格品控，值得信赖\n✅ 贴心服务，售后无忧",
            },
            {
                "section_type": "信任背书",
                "title": "品质保证，值得信赖",
                "content": f"🏆 品牌认证：{context['brand_tone']}的专业保障\n📊 口碑见证：累计服务数万用户\n💯 品质承诺：不满意七天无理由退换",
            },
            {
                "section_type": "购买行动",
                "title": "立即行动，开启美好体验",
                "content": f"🔥 限时优惠，立即下单享受专属折扣\n📦 顺丰包邮，快速送达\n🎁 赠品丰富，惊喜不断\n👉 点击立即购买，让{product}陪伴您的每一天！",
            },
        ]
        return {
            "product": product,
            "sections": sections,
            "structure": "痛点→方案→优势→信任→行动",
        }

    def _generate_xiaohongshu_template(self, product: str, context: dict) -> dict:
        """模板降级 - 生成小红书内容"""
        titles = [
            f"✨{product}真的太好用了！{context['target_user']}必看",
            f"💕{product}测评 | {context['selling_points']}，值不值得买？",
            f"🔥{context['target_user']}的{product}分享 | {context['selling_points']}",
            f"📝{product}使用报告 | 用了一个月的真实感受",
            f"💡{product}选购指南 | {context['target_user']}怎么选不踩雷",
            f"🌟{product}好物推荐 | 闭眼入不亏！",
            f"📌{product}干货分享 | {context['selling_points']}实测",
            f"🎯{product}拔草or种草？看这篇就够了",
            f"💫{product}空瓶记 | 回购N次的真爱粉",
            f"🎁{product}618攻略 | 怎么买最划算",
        ]

        posts = [
            {
                "title": f"✨{product}真的太好用了！{context['target_user']}必看",
                "content": f"姐妹们！今天必须分享我的心头好——{product}！\n\n作为一个{context['target_user']}，我对{product}的要求一直很高。自从用了这款，真的再也回不去了！\n\n🌟核心体验：\n{context['selling_points']}\n\n🌟使用感受：\n质地轻盈，吸收很快，完全没有黏腻感。最惊喜的是效果真的肉眼可见！\n\n🌟为什么推荐：\n{context['differentiation']}，性价比超高！\n\n真心推荐给所有{context['target_user']}，相信我，你会爱上它的！",
                "style": "宝妈分享",
                "tags": [f"#{product}", "#好物分享", "#日常推荐", "#真实测评", "#种草"],
            },
            {
                "title": f"💕{product}测评 | {context['selling_points']}，值不值得买？",
                "content": f"📋测评对象：{product}\n👤适合人群：{context['target_user']}\n💰价格区间：性价比之选\n\n【优点】\n✅ {context['selling_points']}\n✅ 品质有保障\n✅ 使用体验好\n\n【不足】\n暂时没发现明显缺点\n\n【总结】\n如果你是{context['target_user']}，这款{product}绝对值得尝试。综合评分：⭐⭐⭐⭐⭐",
                "style": "测评",
                "tags": [f"#{product}", "#测评", "#产品测评", "#性价比", "#好物推荐"],
            },
            {
                "title": f"🔥{context['target_user']}的{product}分享 | {context['selling_points']}",
                "content": f"作为一名资深{context['target_user']}，今天来聊聊{product}的真实使用感受。\n\n🎯使用场景：日常护理\n⏰使用时长：持续4周\n💡核心感受：{context['selling_points']}\n\n最让我惊喜的是{context['differentiation']}，这是其他产品很难做到的。\n\n如果你也在纠结选哪款{product}，真心建议试试这款，不会让你失望的！\n\n#今日好物 #必买清单",
                "style": "种草",
                "tags": [f"#{product}", "#种草", "#必买", "#好物", "#分享"],
            },
        ]

        return {"titles": titles[:10], "posts": posts[:5]}


# 全局实例
content_generator_tool = ContentGeneratorTool()
