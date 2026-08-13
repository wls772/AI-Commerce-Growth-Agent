"""
Scraper Tool - 网页数据采集工具

功能：抓取竞品网页详细信息
支持：标题、价格、描述、评论

设计思路：
1. 多级降级：Playwright/requests + BeautifulSoup → Mock数据
2. 结构化输出：统一的PageContent结构
3. 可配置：支持不同网站的解析规则
4. 反爬处理：内置延迟和User-Agent轮转
"""

import re
import random
from typing import Optional
from datetime import datetime

from pydantic import BaseModel, Field

from app.logger import logger


# ==================== 数据结构 ====================

class ProductInfo(BaseModel):
    """产品信息"""
    title: str = ""
    brand: str = ""
    price: Optional[float] = None
    price_range: Optional[tuple[float, float]] = None
    description: str = ""
    url: str = ""
    image_url: str = ""
    category: str = ""
    availability: str = "unknown"


class ReviewItem(BaseModel):
    """评论条目"""
    author: str = ""
    rating: int = 0  # 1-5
    content: str = ""
    date: str = ""
    sentiment: str = "neutral"  # positive/neutral/negative


class PageContent(BaseModel):
    """页面内容"""
    url: str
    product: ProductInfo
    reviews: list[ReviewItem]
    scraped_at: str = ""
    is_mock: bool = False
    success: bool = True
    error: Optional[str] = None


# ==================== 网页抓取工具 ====================

class ScraperTool:
    """
    网页数据采集工具
    
    功能：
    1. 抓取竞品产品页面
    2. 提取价格、规格、描述
    3. 解析用户评论
    4. Mock降级保证可用性
    
    降级策略：
    requests+BeautifulSoup → Playwright(预留) → Mock数据
    """
    
    # 常用User-Agent列表
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
    ]
    
    def __init__(self):
        """初始化抓取工具"""
        self._session = None
        self._use_mock = True  # 默认使用Mock，避免反爬问题
        
        logger.info("[ScraperTool] 初始化完成（Mock模式）")
    
    def scrape_product(
        self,
        url: str,
        product_name: str = "",
        max_reviews: int = 10,
    ) -> PageContent:
        """
        抓取产品页面
        
        Args:
            url: 产品页面URL
            product_name: 产品名称（辅助Mock匹配）
            max_reviews: 最大评论数
            
        Returns:
            PageContent 页面内容
        """
        logger.info(
            f"[ScraperTool] 开始抓取: url='{url[:50]}...', "
            f"product='{product_name}'"
        )
        
        start_time = datetime.now()
        
        # 尝试真实抓取
        if not self._use_mock:
            try:
                content = self._scrape_via_requests(url, product_name, max_reviews)
                if content.success:
                    elapsed = (datetime.now() - start_time).total_seconds()
                    logger.info(f"[ScraperTool] 抓取成功: {elapsed:.2f}s")
                    return content
            except Exception as e:
                logger.warning(f"[ScraperTool] 真实抓取失败: {str(e)}")
                logger.info("[ScraperTool] 降级到Mock模式")
        
        # Mock降级
        content = self._generate_mock_content(url, product_name, max_reviews)
        elapsed = (datetime.now() - start_time).total_seconds()
        
        logger.info(
            f"[ScraperTool] Mock数据生成完成: "
            f"product={content.product.title}, "
            f"reviews={len(content.reviews)}, {elapsed:.2f}s"
        )
        
        return content
    
    def scrape_multiple(
        self,
        urls: list[str],
        product_name: str = "",
        max_reviews_per_site: int = 5,
    ) -> list[PageContent]:
        """
        批量抓取多个产品页面
        
        Args:
            urls: URL列表
            product_name: 产品名称
            max_reviews_per_site: 每个站点最大评论数
            
        Returns:
            PageContent列表
        """
        results = []
        for url in urls:
            try:
                content = self.scrape_product(
                    url=url,
                    product_name=product_name,
                    max_reviews=max_reviews_per_site,
                )
                results.append(content)
                # 模拟请求间隔
                import time
                time.sleep(random.uniform(0.1, 0.3))
            except Exception as e:
                logger.error(f"[ScraperTool] 抓取失败 {url}: {str(e)}")
                results.append(PageContent(
                    url=url,
                    product=ProductInfo(url=url),
                    reviews=[],
                    is_mock=True,
                    success=False,
                    error=str(e),
                ))
        
        return results
    
    # ==================== 真实抓取 ====================
    
    def _scrape_via_requests(
        self,
        url: str,
        product_name: str,
        max_reviews: int,
    ) -> PageContent:
        """通过requests+BeautifulSoup抓取"""
        try:
            import requests
            from bs4 import BeautifulSoup
        except ImportError:
            logger.warning("[ScraperTool] requests或bs4未安装")
            return self._generate_mock_content(url, product_name, max_reviews)
        
        try:
            headers = {
                "User-Agent": random.choice(self.USER_AGENTS),
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            }
            
            response = requests.get(
                url, headers=headers, timeout=15, allow_redirects=True
            )
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, "html.parser")
            
            # 提取产品信息
            product = self._extract_product_info(soup, url)
            
            # 提取评论
            reviews = self._extract_reviews(soup, max_reviews)
            
            return PageContent(
                url=url,
                product=product,
                reviews=reviews,
                scraped_at=datetime.now().isoformat(),
                is_mock=False,
                success=True,
            )
            
        except Exception as e:
            logger.error(f"[ScraperTool] requests抓取失败: {str(e)}")
            return PageContent(
                url=url,
                product=ProductInfo(url=url),
                reviews=[],
                scraped_at=datetime.now().isoformat(),
                is_mock=False,
                success=False,
                error=str(e),
            )
    
    def _extract_product_info(self, soup, url: str) -> ProductInfo:
        """从HTML中提取产品信息"""
        title = ""
        price = None
        description = ""
        brand = ""
        category = ""
        
        # 提取标题
        title_tag = soup.find("title")
        if title_tag:
            title = title_tag.get_text(strip=True)
        
        # 尝试从meta标签提取
        og_title = soup.find("meta", property="og:title")
        if og_title:
            title = og_title.get("content", title)
        
        # 提取价格
        price_patterns = [
            r'["\']price["\']\s*:\s*["\']?([\d.]+)',
            r'¥\s*([\d.]+)',
            r'￥\s*([\d.]+)',
            r'价格[：:]\s*([\d.]+)',
        ]
        text = soup.get_text()
        for pattern in price_patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    price = float(match.group(1))
                    break
                except ValueError:
                    continue
        
        # 提取描述
        meta_desc = soup.find("meta", attrs={"name": "description"})
        if meta_desc:
            description = meta_desc.get("content", "")
        
        og_desc = soup.find("meta", property="og:description")
        if og_desc and not description:
            description = og_desc.get("content", "")
        
        # 提取品牌
        meta_brand = soup.find("meta", attrs={"itemprop": "brand"})
        if meta_brand:
            brand = meta_brand.get("content", "")
        
        return ProductInfo(
            title=title,
            brand=brand,
            price=price,
            description=description[:500] if description else "",
            url=url,
            category=category,
        )
    
    def _extract_reviews(self, soup, max_reviews: int) -> list[ReviewItem]:
        """从HTML中提取评论"""
        reviews = []
        
        # 查找评论容器
        review_selectors = [
            {"class": re.compile(r"review|comment|评价", re.I)},
            {"itemprop": "review"},
        ]
        
        for selector in review_selectors:
            review_elements = soup.find_all(attrs=selector)
            for element in review_elements[:max_reviews]:
                content = element.get_text(strip=True)[:200]
                if content:
                    reviews.append(ReviewItem(
                        author="",
                        rating=0,
                        content=content,
                        sentiment="neutral",
                    ))
        
        return reviews
    
    # ==================== Mock数据生成 ====================
    
    def _generate_mock_content(
        self,
        url: str,
        product_name: str,
        max_reviews: int,
    ) -> PageContent:
        """生成Mock页面内容"""
        # 根据URL或产品名匹配Mock数据
        product_data = self._get_mock_product(url, product_name)
        reviews = self._get_mock_reviews(product_data["title"], max_reviews)
        
        product = ProductInfo(
            title=product_data["title"],
            brand=product_data["brand"],
            price=product_data["price"],
            price_range=product_data.get("price_range"),
            description=product_data["description"],
            url=url,
            image_url=product_data.get("image_url", ""),
            category=product_data.get("category", ""),
            availability=product_data.get("availability", "in_stock"),
        )
        
        return PageContent(
            url=url,
            product=product,
            reviews=reviews,
            scraped_at=datetime.now().isoformat(),
            is_mock=True,
            success=True,
        )
    
    def _get_mock_product(
        self, url: str, product_name: str
    ) -> dict:
        """获取Mock产品数据"""
        # 基于URL或产品名匹配
        url_lower = url.lower()
        name_lower = product_name.lower()
        
        mock_products = self._get_mock_products_db()
        
        # 尝试匹配
        for key, data in mock_products.items():
            if key in url_lower or key in name_lower:
                return data
        
        # 默认返回通用数据
        return mock_products.get("default", {
            "title": f"{product_name or '竞品'} 产品详情",
            "brand": "未知品牌",
            "price": 99.0,
            "price_range": (79.0, 199.0),
            "description": "这是一款市场上的竞品产品，具有以下特点：性价比高，用户口碑良好，适合目标用户群体使用。",
            "category": "未知品类",
            "availability": "in_stock",
        })
    
    def _get_mock_products_db(self) -> dict:
        """获取Mock产品数据库"""
        return {
            "anessa": {
                "title": "安热沙 ANESSA 儿童防晒霜 SPF50+ PA++++ 60ml",
                "brand": "安热沙 ANESSA",
                "price": 168.0,
                "price_range": (148.0, 198.0),
                "description": "安热沙儿童防晒霜，采用温和配方，不含酒精、香料、色素，专为儿童娇嫩肌肤设计。SPF50+ PA++++高倍防晒力，防水防汗，无需卸妆。通过皮肤刺激性测试，适合敏感肌使用。",
                "image_url": "https://example.com/images/anessa-kids-sunscreen.jpg",
                "category": "儿童防晒霜",
                "availability": "in_stock",
            },
            "winona": {
                "title": "薇诺娜 Winona 儿童舒敏防晒霜 SPF50+ 50ml",
                "brand": "薇诺娜 Winona",
                "price": 128.0,
                "price_range": (108.0, 148.0),
                "description": "薇诺娜儿童舒敏防晒霜，专为敏感肌儿童研发。含马齿苋提取物、红没药醇等舒缓成分，物理+化学防晒结合，温和不刺激。通过儿童皮肤安全性测试。",
                "image_url": "https://example.com/images/winona-kids-sunscreen.jpg",
                "category": "儿童防晒霜",
                "availability": "in_stock",
            },
            "isdin": {
                "title": "怡思丁 ISDIN 儿童水感防晒乳 SPF50+ 50ml",
                "brand": "怡思丁 ISDIN",
                "price": 98.0,
                "price_range": (85.0, 118.0),
                "description": "怡思丁儿童水感防晒乳，水感轻薄质地，不油腻不泛白。含维E修护配方，边晒边护。通过皮肤科医生测试，适合日常使用。",
                "image_url": "https://example.com/images/isdin-kids-sunscreen.jpg",
                "category": "儿童防晒霜",
                "availability": "in_stock",
            },
            "mistine": {
                "title": "Mistine 蜜丝婷儿童小蓝帽防晒霜 SPF50+ 50ml",
                "brand": "Mistine 蜜丝婷",
                "price": 78.0,
                "price_range": (65.0, 98.0),
                "description": "蜜丝婷儿童小蓝帽防晒霜，泰国热销产品。清爽不油腻，防水防汗，价格亲民。适合日常户外活动使用。",
                "image_url": "https://example.com/images/mistine-kids-sunscreen.jpg",
                "category": "儿童防晒霜",
                "availability": "in_stock",
            },
            "banana": {
                "title": "Banana Boat 香蕉船儿童防水防晒霜 SPF50+ 80ml",
                "brand": "Banana Boat 香蕉船",
                "price": 89.0,
                "price_range": (75.0, 109.0),
                "description": "香蕉船儿童防水防晒霜，美国经典品牌。防水型配方，适合水上活动。温和不刺激，通过美国FDA认证。",
                "image_url": "https://example.com/images/banana-boat-kids-sunscreen.jpg",
                "category": "儿童防晒霜",
                "availability": "in_stock",
            },
            "laroche": {
                "title": "理肤泉 La Roche-Posay 儿童防晒乳 SPF50+ 50ml",
                "brand": "理肤泉 La Roche-Posay",
                "price": 158.0,
                "price_range": (138.0, 178.0),
                "description": "理肤泉儿童防晒乳，药妆级别。含神经酰胺修护屏障，适合特应性皮炎儿童。通过欧洲皮肤科医生推荐。",
                "image_url": "https://example.com/images/laroche-kids-sunscreen.jpg",
                "category": "儿童防晒霜",
                "availability": "low_stock",
            },
            "default": {
                "title": "竞品产品",
                "brand": "未知品牌",
                "price": 99.0,
                "price_range": (79.0, 199.0),
                "description": "这是一款市场上的竞品产品，具有较高的市场知名度和用户基础。产品定位中高端，主打品质和体验。",
                "category": "通用品类",
                "availability": "in_stock",
            },
        }
    
    def _get_mock_reviews(
        self, product_title: str, max_reviews: int
    ) -> list[ReviewItem]:
        """获取Mock评论数据"""
        # 根据产品生成不同的评论
        if "儿童" in product_title or "kids" in product_title.lower():
            reviews = [
                ReviewItem(
                    author="宝妈小*",
                    rating=5,
                    content="孩子用了不过敏，质地很轻薄，不会搓泥。包装也很贴心，有小飞机携带装。已经回购第三次了！",
                    date="2024-01-15",
                    sentiment="positive",
                ),
                ReviewItem(
                    author="宝妈大*",
                    rating=4,
                    content="整体不错，但是喷头设计不太方便，容易挤多。防晒效果还可以，就是价格稍微贵了点。",
                    date="2024-01-12",
                    sentiment="neutral",
                ),
                ReviewItem(
                    author="新手妈妈",
                    rating=5,
                    content="刚学做妈妈，选了这款儿童防晒，主要看重温和无刺激。用了一个月了，宝宝皮肤没出问题，很放心。",
                    date="2024-01-10",
                    sentiment="positive",
                ),
                ReviewItem(
                    author="敏感肌妈妈",
                    rating=3,
                    content="我家孩子是特应性皮炎，用了这款还是有点小过敏。可能需要用药妆级别的产品。",
                    date="2024-01-08",
                    sentiment="negative",
                ),
                ReviewItem(
                    author="二胎妈妈",
                    rating=5,
                    content="老大老二都用这款，性价比高。一瓶能用一个月，孩子也不排斥这个味道。",
                    date="2024-01-05",
                    sentiment="positive",
                ),
                ReviewItem(
                    author="户外活动宝妈",
                    rating=4,
                    content="周末带孩子户外用，防晒效果不错，没晒伤。就是出汗后需要补涂，防水性一般。",
                    date="2024-01-03",
                    sentiment="neutral",
                ),
                ReviewItem(
                    author="精打细算妈妈",
                    rating=4,
                    content="对比了好几款儿童防晒，这款成分还可以，价格中等。活动期间入手更划算。",
                    date="2024-01-01",
                    sentiment="neutral",
                ),
                ReviewItem(
                    author="成分党妈妈",
                    rating=5,
                    content="看了成分表，确实不含酒精和香精。物理+化学结合的配方，防晒波段全面。",
                    date="2023-12-28",
                    sentiment="positive",
                ),
                ReviewItem(
                    author="急冻妈",
                    rating=2,
                    content="冬天买的，太油腻了，孩子不愿意用。可能夏天用会好一点。",
                    date="2023-12-25",
                    sentiment="negative",
                ),
                ReviewItem(
                    author="送礼妈妈",
                    rating=5,
                    content="买给朋友家小孩的生日礼物，包装很好看，品牌也有面子。",
                    date="2023-12-20",
                    sentiment="positive",
                ),
            ]
        else:
            reviews = [
                ReviewItem(
                    author="用户A",
                    rating=5,
                    content="产品质量很好，包装精美，值得推荐！",
                    date="2024-01-15",
                    sentiment="positive",
                ),
                ReviewItem(
                    author="用户B",
                    rating=4,
                    content="整体不错，但是价格偏高，希望有更多优惠活动。",
                    date="2024-01-10",
                    sentiment="neutral",
                ),
                ReviewItem(
                    author="用户C",
                    rating=3,
                    content="中规中矩，没有特别惊喜的地方，也没有明显缺点。",
                    date="2024-01-05",
                    sentiment="neutral",
                ),
                ReviewItem(
                    author="用户D",
                    rating=5,
                    content="用了三个月，效果很满意，会继续回购。",
                    date="2023-12-28",
                    sentiment="positive",
                ),
                ReviewItem(
                    author="用户E",
                    rating=2,
                    content="与描述略有差距，包装有破损，客服态度一般。",
                    date="2023-12-20",
                    sentiment="negative",
                ),
            ]
        
        return reviews[:max_reviews]
    
    def set_mock_mode(self, is_mock: bool):
        """设置Mock模式"""
        self._use_mock = is_mock
        mode = "Mock" if is_mock else "真实抓取"
        logger.info(f"[ScraperTool] 切换到{mode}模式")


# 全局工具实例
scraper_tool = ScraperTool()
