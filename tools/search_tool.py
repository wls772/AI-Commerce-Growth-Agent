"""
Search Tool - 搜索工具

功能：调用搜索API获取竞品信息
支持：Tavily API + Mock降级

设计思路：
1. 多级降级：真实API → Mock数据
2. 结构化输出：统一的SearchResult结构
3. 可扩展：支持未来接入更多搜索引擎
4. 缓存优化：避免重复搜索相同关键词
"""

import os
import json
from typing import Optional
from datetime import datetime

from pydantic import BaseModel, Field

from app.logger import logger


# ==================== 数据结构 ====================

class SearchResult(BaseModel):
    """搜索结果条目"""
    title: str = Field(..., description="标题")
    url: str = Field(..., description="链接")
    snippet: str = Field(default="", description="摘要")
    source: str = Field(default="", description="来源")
    published_date: Optional[str] = Field(default=None, description="发布时间")
    score: float = Field(default=0.0, description="相关度分数")


class SearchResponse(BaseModel):
    """搜索响应"""
    query: str
    results: list[SearchResult]
    total_results: int
    search_time_ms: int
    is_mock: bool = False


# ==================== 搜索工具 ====================

class SearchTool:
    """
    搜索工具
    
    功能：
    1. 关键词搜索
    2. 竞品信息检索
    3. 价格对比数据获取
    
    降级策略：
    Tavily API → SerpAPI(预留) → Mock数据
    """
    
    def __init__(self):
        """初始化搜索工具"""
        self._tavily_api_key = os.getenv("TAVILY_API_KEY", "")
        self._is_available = bool(self._tavily_api_key)
        self._cache: dict[str, SearchResponse] = {}
        
        if self._is_available:
            logger.info("[SearchTool] Tavily API已配置，将使用真实搜索")
        else:
            logger.info("[SearchTool] 未配置搜索API，使用Mock降级模式")
    
    def search(
        self,
        query: str,
        max_results: int = 10,
        include_domains: Optional[list[str]] = None,
    ) -> SearchResponse:
        """
        执行搜索
        
        Args:
            query: 搜索关键词
            max_results: 最大结果数
            include_domains: 限定搜索域名
            
        Returns:
            SearchResponse 搜索响应
        """
        logger.info(f"[SearchTool] 执行搜索: query='{query[:50]}...', max={max_results}")
        
        # 1. 检查缓存
        cache_key = self._build_cache_key(query, max_results)
        if cache_key in self._cache:
            logger.info("[SearchTool] 使用缓存结果")
            return self._cache[cache_key]
        
        start_time = datetime.now()
        
        # 2. 选择搜索方式
        if self._is_available:
            response = self._search_via_tavily(query, max_results, include_domains)
        else:
            response = self._search_mock(query, max_results)
        
        # 3. 计算耗时
        elapsed = (datetime.now() - start_time).total_seconds() * 1000
        response.search_time_ms = int(elapsed)
        
        # 4. 缓存结果
        self._cache[cache_key] = response
        
        logger.info(
            f"[SearchTool] 搜索完成: {response.total_results}结果, "
            f"{response.search_time_ms}ms, mock={response.is_mock}"
        )
        
        return response
    
    def search_competitors(
        self,
        product: str,
        market: str = "中国",
        max_competitors: int = 5,
    ) -> SearchResponse:
        """
        专用竞品搜索
        
        Args:
            product: 目标商品
            market: 目标市场
            max_competitors: 最大竞品数
            
        Returns:
            SearchResponse
        """
        query = f"{product} 竞品 分析 {market}"
        logger.info(f"[SearchTool] 竞品搜索: product='{product}', market='{market}'")
        
        return self.search(query, max_results=max_competitors * 3)
    
    def clear_cache(self):
        """清空缓存"""
        self._cache.clear()
        logger.info("[SearchTool] 缓存已清理")
    
    # ==================== Tavily API ====================
    
    def _search_via_tavily(
        self,
        query: str,
        max_results: int,
        include_domains: Optional[list[str]] = None,
    ) -> SearchResponse:
        """通过Tavily API搜索"""
        try:
            import requests
            
            url = "https://api.tavily.com/search"
            payload = {
                "query": query,
                "max_results": max_results,
                "search_depth": "basic",
                "include_answer": False,
            }
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self._tavily_api_key}",
            }
            
            response = requests.post(
                url, json=payload, headers=headers, timeout=10
            )
            response.raise_for_status()
            
            data = response.json()
            results = []
            
            for item in data.get("results", []):
                results.append(SearchResult(
                    title=item.get("title", ""),
                    url=item.get("url", ""),
                    snippet=item.get("content", "")[:300],
                    source="tavily",
                    published_date=item.get("published_date"),
                    score=item.get("score", 0.0),
                ))
            
            return SearchResponse(
                query=query,
                results=results,
                total_results=len(results),
                search_time_ms=0,
                is_mock=False,
            )
            
        except ImportError:
            logger.warning("[SearchTool] requests库未安装，降级到Mock")
            return self._search_mock(query, max_results)
        except Exception as e:
            logger.error(f"[SearchTool] Tavily API调用失败: {str(e)}")
            logger.info("[SearchTool] 降级到Mock模式")
            return self._search_mock(query, max_results)
    
    # ==================== Mock数据 ====================
    
    def _search_mock(self, query: str, max_results: int) -> SearchResponse:
        """
        Mock搜索数据
        
        根据查询关键词生成模拟的搜索结果，
        覆盖主要竞品场景。
        """
        results = self._generate_mock_results(query, max_results)
        
        return SearchResponse(
            query=query,
            results=results,
            total_results=len(results),
            search_time_ms=0,
            is_mock=True,
        )
    
    def _generate_mock_results(
        self, query: str, max_results: int
    ) -> list[SearchResult]:
        """根据查询生成Mock结果"""
        
        # 竞品商品关键词匹配
        competitor_data = self._get_competitor_mock_data()
        
        results = []
        
        # 检测商品类别
        category = self._detect_category(query)
        
        if category == "sunscreen":
            # 防晒霜竞品
            results = competitor_data.get("sunscreen", [])
        elif category == "skincare":
            # 护肤品竞品
            results = competitor_data.get("skincare", [])
        elif category == "food":
            # 食品饮料竞品
            results = competitor_data.get("food", [])
        elif category == "electronics":
            # 3C数码竞品
            results = competitor_data.get("electronics", [])
        else:
            # 通用竞品
            results = competitor_data.get("general", [])
        
        # 限制结果数量
        results = results[:max_results]
        
        # 根据查询相关性调整分数
        for i, result in enumerate(results):
            result.score = max(0.9 - i * 0.1, 0.1)
        
        return results
    
    def _detect_category(self, query: str) -> str:
        """检测商品类别"""
        category_keywords = {
            "sunscreen": ["防晒", "防晒霜", "防晒乳", "SPF", "儿童防晒"],
            "skincare": ["护肤", "面霜", "乳液", "精华", "面膜", "化妆水"],
            "food": ["食品", "饮料", "零食", "咖啡", "茶叶", "巧克力"],
            "electronics": ["手机", "电脑", "耳机", "相机", "电器", "数码"],
        }
        
        for category, keywords in category_keywords.items():
            if any(kw in query for kw in keywords):
                return category
        
        return "general"
    
    def _get_competitor_mock_data(self) -> dict[str, list[SearchResult]]:
        """获取竞品Mock数据"""
        return {
            "sunscreen": [
                SearchResult(
                    title="安热沙 ANESSA 儿童防晒霜 SPF50+",
                    url="https://example.com/competitor/anessa-kids",
                    snippet="安热沙儿童防晒霜，温和无刺激，SPF50+ PA++++，适合敏感肌儿童使用，防水防汗，无需卸妆。",
                    source="天猫",
                    published_date="2024-01-15",
                    score=0.95,
                ),
                SearchResult(
                    title="薇诺娜 Winona 儿童舒敏防晒 SPF50+",
                    url="https://example.com/competitor/winona-kids",
                    snippet="薇诺娜儿童舒敏防晒霜，专为敏感肌研发，含马齿苋提取物，物理+化学防晒结合，安全温和。",
                    source="京东",
                    published_date="2024-02-01",
                    score=0.90,
                ),
                SearchResult(
                    title="怡思丁 ISDIN 儿童防晒乳 SPF50+",
                    url="https://example.com/competitor/isdin-kids",
                    snippet="怡思丁儿童防晒乳，水感轻薄不油腻，含维E修护配方，适合日常使用，通过皮肤科测试。",
                    source="小红书",
                    published_date="2024-01-20",
                    score=0.85,
                ),
                SearchResult(
                    title="Mistine 蜜丝婷儿童防晒霜 SPF50+",
                    url="https://example.com/competitor/mistine-kids",
                    snippet="蜜丝婷儿童防晒霜，小蓝帽同款，防水防汗，清爽不油腻，价格亲民，适合日常户外。",
                    source="抖音",
                    published_date="2024-02-10",
                    score=0.80,
                ),
                SearchResult(
                    title="Banana Boat 香蕉船儿童防晒 SPF50+",
                    url="https://example.com/competitor/banana-boat-kids",
                    snippet="香蕉船儿童防晒霜，美国品牌，经典配方，防水型，适合水上活动，性价比高。",
                    source="亚马逊",
                    published_date="2024-01-25",
                    score=0.75,
                ),
                SearchResult(
                    title="理肤泉 La Roche-Posay 儿童防晒 SPF50+",
                    url="https://example.com/competitor/laroche-kids",
                    snippet="理肤泉儿童防晒，药妆级别，适合特应性皮炎儿童，含神经酰胺修护屏障。",
                    source="屈臣氏",
                    published_date="2024-02-05",
                    score=0.70,
                ),
            ],
            "skincare": [
                SearchResult(
                    title="兰蔻小黑瓶精华肌底液 50ml",
                    url="https://example.com/competitor/lancome-serum",
                    snippet="兰蔻明星产品，二裂酵母发酵产物溶胞物，修复肌肤屏障，提升光泽感。",
                    source="丝芙兰",
                    published_date="2024-01-10",
                    score=0.92,
                ),
                SearchResult(
                    title="雅诗兰黛小棕瓶精华 50ml",
                    url="https://example.com/competitor/estee-lauder-serum",
                    snippet="雅诗兰黛第七代小棕瓶，修护屏障，紧致抗衰，适合30+女性。",
                    source="专柜",
                    published_date="2024-01-20",
                    score=0.88,
                ),
                SearchResult(
                    title="修丽可杜克色修精华 30ml",
                    url="https://example.com/competitor/skinCeuticals-serum",
                    snippet="修丽可经典产品，淡化痘印红血丝，适合敏感肌，皮肤科医生推荐。",
                    source="医美渠道",
                    published_date="2024-02-01",
                    score=0.83,
                ),
            ],
            "food": [
                SearchResult(
                    title="农夫山泉 茶π 蜜桃乌龙茶 500ml",
                    url="https://example.com/competitor/nongfu-tea",
                    snippet="农夫山泉旗下茶饮品牌，蜜桃乌龙茶口味，低糖健康，年轻消费者喜爱。",
                    source="天猫超市",
                    published_date="2024-01-15",
                    score=0.90,
                ),
                SearchResult(
                    title="元气森林 气泡水 白桃味 480ml",
                    url="https://example.com/competitor/genki-sparkling",
                    snippet="元气森林无糖气泡水，白桃口味，0卡0脂，主打年轻市场。",
                    source="便利店",
                    published_date="2024-01-25",
                    score=0.85,
                ),
            ],
            "electronics": [
                SearchResult(
                    title="Apple iPhone 15 Pro 256GB",
                    url="https://example.com/competitor/iphone-15-pro",
                    snippet="苹果最新旗舰，钛金属机身，A17 Pro芯片，专业级摄像系统。",
                    source="Apple官网",
                    published_date="2024-01-10",
                    score=0.95,
                ),
                SearchResult(
                    title="华为 Mate 60 Pro 512GB",
                    url="https://example.com/competitor/huawei-mate60",
                    snippet="华为旗舰手机，麒麟9000S芯片，卫星通信，超可靠玄武架构。",
                    source="华为商城",
                    published_date="2024-01-15",
                    score=0.90,
                ),
            ],
            "general": [
                SearchResult(
                    title="竞品A - 市场领导者",
                    url="https://example.com/competitor/a",
                    snippet="市场领导者，占据主要市场份额，品牌知名度高，产品系列完善。",
                    source="行业报告",
                    published_date="2024-01-01",
                    score=0.90,
                ),
                SearchResult(
                    title="竞品B - 挑战者",
                    url="https://example.com/competitor/b",
                    snippet="市场挑战者，创新能力强，价格策略灵活，增长迅速。",
                    source="行业分析",
                    published_date="2024-01-05",
                    score=0.80,
                ),
                SearchResult(
                    title="竞品C - 利基玩家",
                    url="https://example.com/competitor/c",
                    snippet="专注细分市场，差异化定位，用户口碑良好，规模较小。",
                    source="市场调研",
                    published_date="2024-01-10",
                    score=0.70,
                ),
            ],
        }
    
    def _build_cache_key(self, query: str, max_results: int) -> str:
        """构建缓存键"""
        return f"{query}_{max_results}"


# 全局工具实例
search_tool = SearchTool()
