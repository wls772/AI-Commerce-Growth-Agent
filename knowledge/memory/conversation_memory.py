"""
Conversation Memory 模块 - 会话记忆管理

功能：
1. 记录用户历史问题和Agent响应
2. 存储分析结果和策略建议
3. 支持会话历史检索
4. 将历史上下文注入到新的查询中
5. 支持跨会话知识迁移

核心设计：
- 会话级记忆：单个会话的完整历史
- 用户级记忆：跨会话的用户偏好和历史
- 知识级记忆：与知识库联动的历史案例
"""

import json
from datetime import datetime
from typing import Optional

from knowledge.database import knowledge_db
from app.logger import logger


class ConversationMemory:
    """
    会话记忆管理器
    
    三层记忆结构：
    1. Session Memory: 当前会话的完整交互历史
    2. User Memory: 用户跨会话的偏好和行为模式
    3. Knowledge Memory: 与知识库联动的历史成功案例
    """
    
    def __init__(self):
        self.db = knowledge_db
        self._session_cache = {}  # 内存缓存，提高读取速度
    
    def add_interaction(
        self,
        session_id: str,
        user_query: str,
        agent_response: Optional[str] = None,
        task_type: Optional[str] = None,
        agents_used: Optional[list[str]] = None,
        knowledge_sources: Optional[list[str]] = None,
        analysis_result: Optional[dict] = None,
    ) -> int:
        """
        添加一次交互记录
        
        Args:
            session_id: 会话ID
            user_query: 用户问题
            agent_response: Agent的最终响应
            task_type: 任务类型
            agents_used: 使用的Agent列表
            knowledge_sources: 知识来源
            analysis_result: 分析结果摘要
            
        Returns:
            记忆记录ID
        """
        try:
            # 构建响应摘要
            response_summary = self._build_response_summary(
                agent_response, analysis_result
            )
            
            # 存储到数据库
            memory_id = self.db.add_memory(
                session_id=session_id,
                user_query=user_query,
                agent_response=response_summary,
                task_type=task_type,
                agents_used=agents_used,
                knowledge_sources=knowledge_sources,
            )
            
            # 更新内存缓存
            self._update_cache(session_id, {
                "id": memory_id,
                "session_id": session_id,
                "user_query": user_query,
                "agent_response": response_summary,
                "task_type": task_type,
                "agents_used": agents_used or [],
                "knowledge_sources": knowledge_sources or [],
                "created_time": datetime.now().isoformat(),
            })
            
            logger.info(
                f"[ConversationMemory] 记录交互: session={session_id}, "
                f"query='{user_query[:30]}...', task={task_type}"
            )
            return memory_id
            
        except Exception as e:
            logger.error(f"[ConversationMemory] 记录交互失败: {str(e)}")
            return -1
    
    def get_session_history(
        self,
        session_id: str,
        limit: int = 10,
        include_context: bool = True,
    ) -> dict:
        """
        获取会话历史
        
        Args:
            session_id: 会话ID
            limit: 返回条数
            include_context: 是否包含上下文摘要
            
        Returns:
            会话历史，包含：
            - interactions: 交互记录列表
            - context_summary: 上下文摘要
            - extracted_preferences: 提取的用户偏好
        """
        try:
            # 优先从缓存读取
            if session_id in self._session_cache:
                cached = self._session_cache[session_id]
                if len(cached) >= limit:
                    history = cached[-limit:]
                    return self._format_session_history(
                        session_id, history, include_context
                    )
            
            # 从数据库读取
            history = self.db.get_session_memory(session_id, limit)
            
            # 确保agents_used和knowledge_sources是列表
            for record in history:
                record["agents_used"] = self._parse_json_list(
                    record.get("agents_used", "")
                )
                record["knowledge_sources"] = self._parse_json_list(
                    record.get("knowledge_sources", "")
                )
            
            logger.info(
                f"[ConversationMemory] 获取会话历史: session={session_id}, "
                f"records={len(history)}"
            )
            
            return self._format_session_history(
                session_id, history, include_context
            )
            
        except Exception as e:
            logger.error(f"[ConversationMemory] 获取会话历史失败: {str(e)}")
            return {
                "session_id": session_id,
                "interactions": [],
                "context_summary": "",
                "extracted_preferences": {},
            }
    
    def get_relevant_history(
        self,
        user_query: str,
        task_type: Optional[str] = None,
        limit: int = 5,
    ) -> list[dict]:
        """
        获取与当前查询相关的历史记录（跨会话）
        
        基于关键词匹配和任务类型筛选
        
        Args:
            user_query: 当前用户查询
            task_type: 任务类型
            limit: 返回条数
            
        Returns:
            相关历史记录列表
        """
        try:
            # 获取最近的记忆
            recent_memories = self.db.get_recent_memory(limit=50)
            
            # 基于关键词匹配
            query_keywords = self._extract_keywords(user_query)
            scored_memories = []
            
            for memory in recent_memories:
                score = self._calculate_relevance_score(
                    memory, query_keywords, task_type
                )
                if score > 0:
                    scored_memories.append({
                        **memory,
                        "relevance_score": score,
                    })
            
            # 按相关性排序
            scored_memories.sort(
                key=lambda x: x.get("relevance_score", 0),
                reverse=True,
            )
            
            # 取前N条
            results = scored_memories[:limit]
            
            logger.info(
                f"[ConversationMemory] 检索相关历史: "
                f"query='{user_query[:30]}...', found={len(results)}"
            )
            
            return results
            
        except Exception as e:
            logger.error(f"[ConversationMemory] 检索相关历史失败: {str(e)}")
            return []
    
    def build_context_from_history(
        self,
        user_query: str,
        session_id: Optional[str] = None,
        task_type: Optional[str] = None,
    ) -> str:
        """
        从历史构建上下文信息，注入到当前查询
        
        Args:
            user_query: 当前用户查询
            session_id: 当前会话ID
            task_type: 任务类型
            
        Returns:
            构建的上下文字符串
        """
        context_parts = []
        
        try:
            # 1. 添加当前会话历史
            if session_id:
                session_history = self.get_session_history(
                    session_id, limit=5, include_context=True
                )
                if session_history.get("context_summary"):
                    context_parts.append(
                        f"【当前会话上下文】\n{session_history['context_summary']}"
                    )
            
            # 2. 添加相关历史案例
            relevant_history = self.get_relevant_history(
                user_query, task_type, limit=3
            )
            if relevant_history:
                history_parts = ["【历史相关案例】"]
                for i, record in enumerate(relevant_history, 1):
                    query = record.get("user_query", "")
                    response = record.get("agent_response", "")
                    if query and response:
                        history_parts.append(
                            f"  {i}. 用户问: {query[:50]}...\n"
                            f"     Agent答: {response[:80]}..."
                        )
                context_parts.append("\n".join(history_parts))
            
            # 3. 添加提取的用户偏好
            if session_id:
                preferences = self._extract_user_preferences(session_id)
                if preferences:
                    pref_str = "、".join(preferences)
                    context_parts.append(f"【用户偏好】倾向于{pref_str}")
            
            result = "\n\n".join(context_parts)
            
            if result:
                logger.info(
                    f"[ConversationMemory] 构建历史上下文: "
                    f"长度={len(result)}字符"
                )
            
            return result
            
        except Exception as e:
            logger.error(f"[ConversationMemory] 构建上下文失败: {str(e)}")
            return ""
    
    def get_memory_stats(self) -> dict:
        """获取记忆统计信息"""
        try:
            stats = self.db.get_memory_stats()
            stats["cache_size"] = len(self._session_cache)
            return stats
        except Exception as e:
            logger.error(f"[ConversationMemory] 获取统计失败: {str(e)}")
            return {"total_memories": 0, "total_sessions": 0, "cache_size": 0}
    
    def clear_session_cache(self, session_id: Optional[str] = None):
        """
        清理会话缓存
        
        Args:
            session_id: 指定会话ID，None则清理全部
        """
        if session_id:
            self._session_cache.pop(session_id, None)
        else:
            self._session_cache.clear()
        
        logger.info(
            f"[ConversationMemory] 缓存已清理: "
            f"session={session_id or 'all'}"
        )
    
    # ==================== 内部方法 ====================
    
    def _build_response_summary(
        self,
        agent_response: Optional[str],
        analysis_result: Optional[dict],
    ) -> str:
        """构建响应摘要"""
        if agent_response:
            # 截取关键部分
            if len(agent_response) > 500:
                return agent_response[:500] + "..."
            return agent_response
        
        if analysis_result:
            parts = []
            if "strategy_summary" in analysis_result:
                parts.append(analysis_result["strategy_summary"])
            if "recommendations" in analysis_result:
                recs = analysis_result["recommendations"][:3]
                parts.append("建议: " + "; ".join(recs))
            return " | ".join(parts)
        
        return ""
    
    def _format_session_history(
        self,
        session_id: str,
        history: list[dict],
        include_context: bool,
    ) -> dict:
        """格式化会话历史"""
        result = {
            "session_id": session_id,
            "interactions": [],
            "context_summary": "",
            "extracted_preferences": {},
        }
        
        for record in reversed(history):  # 正序排列
            interaction = {
                "id": record.get("id"),
                "user_query": record.get("user_query", ""),
                "agent_response": record.get("agent_response", ""),
                "task_type": record.get("task_type", ""),
                "agents_used": record.get("agents_used", []),
                "knowledge_sources": record.get("knowledge_sources", []),
                "created_time": record.get("created_time", ""),
            }
            result["interactions"].append(interaction)
        
        # 生成上下文摘要
        if include_context and result["interactions"]:
            result["context_summary"] = self._generate_context_summary(
                result["interactions"]
            )
        
        # 提取用户偏好
        if include_context:
            result["extracted_preferences"] = self._extract_user_preferences(
                session_id
            )
        
        return result
    
    def _generate_context_summary(self, interactions: list[dict]) -> str:
        """生成会话上下文摘要"""
        if not interactions:
            return ""
        
        parts = []
        total = len(interactions)
        parts.append(f"本次会话共有 {total} 轮交互")
        
        # 最近的任务类型
        task_types = set()
        for inter in interactions:
            if inter.get("task_type"):
                task_types.add(inter["task_type"])
        if task_types:
            parts.append(f"涉及任务: {', '.join(task_types)}")
        
        # 最近的知识来源
        all_sources = set()
        for inter in interactions:
            for source in inter.get("knowledge_sources", []):
                all_sources.add(source)
        if all_sources:
            parts.append(f"已使用知识: {', '.join(all_sources)}")
        
        # 最近一次查询
        if interactions:
            last_query = interactions[-1].get("user_query", "")
            if last_query:
                parts.append(f"最后问题: {last_query[:50]}...")
        
        return " | ".join(parts)
    
    def _extract_keywords(self, text: str) -> set[str]:
        """提取关键词"""
        # 简单的关键词提取（可扩展为更复杂的NLP处理）
        keywords = set()
        
        # 中文关键词
        cn_keywords = [
            "销售", "增长", "用户", "策略", "分析", "优化",
            "品牌", "产品", "营销", "复购", "渠道", "达人",
            "转化", "留存", "私域", "会员", "活动", "大促",
        ]
        for kw in cn_keywords:
            if kw in text:
                keywords.add(kw)
        
        # 英文关键词
        en_keywords = [
            "sales", "growth", "user", "strategy", "analysis",
            "brand", "product", "marketing", "retention", "channel",
            "conversion", "engagement", "roi", "kpi",
        ]
        text_lower = text.lower()
        for kw in en_keywords:
            if kw in text_lower:
                keywords.add(kw)
        
        return keywords
    
    def _calculate_relevance_score(
        self,
        memory: dict,
        query_keywords: set[str],
        task_type: Optional[str] = None,
    ) -> float:
        """计算相关性分数"""
        score = 0.0
        
        # 关键词匹配
        memory_query = memory.get("user_query", "").lower()
        memory_response = (memory.get("agent_response", "") or "").lower()
        
        for keyword in query_keywords:
            if keyword.lower() in memory_query:
                score += 2.0  # 查询匹配权重更高
            if keyword.lower() in memory_response:
                score += 1.0
        
        # 任务类型匹配
        if task_type and memory.get("task_type") == task_type:
            score += 3.0
        
        # 时间衰减（最近的记录权重更高）
        created_time = memory.get("created_time", "")
        if created_time:
            try:
                # 简单的时间衰减
                days_old = (datetime.now() - datetime.fromisoformat(created_time.replace("Z", "+00:00"))).days
                if days_old < 1:
                    score += 2.0
                elif days_old < 7:
                    score += 1.0
                elif days_old < 30:
                    score += 0.5
            except (ValueError, TypeError):
                pass
        
        return score
    
    def _extract_user_preferences(self, session_id: str) -> dict:
        """提取用户偏好"""
        preferences = {}
        
        try:
            # 从历史交互中提取偏好
            history = self.db.get_session_memory(session_id, limit=20)
            
            if not history:
                return preferences
            
            # 统计任务类型偏好
            task_type_counts = {}
            for record in history:
                task_type = record.get("task_type", "")
                if task_type:
                    task_type_counts[task_type] = task_type_counts.get(task_type, 0) + 1
            
            if task_type_counts:
                most_common_task = max(
                    task_type_counts, key=task_type_counts.get
                )
                preferences["preferred_task_type"] = most_common_task
            
            # 统计Agent使用偏好
            agent_counts = {}
            for record in history:
                agents = self._parse_json_list(
                    record.get("agents_used", "")
                )
                for agent in agents:
                    agent_counts[agent] = agent_counts.get(agent, 0) + 1
            
            if agent_counts:
                most_used_agent = max(agent_counts, key=agent_counts.get)
                preferences["most_used_agent"] = most_used_agent
            
        except Exception as e:
            logger.error(f"[ConversationMemory] 提取用户偏好失败: {str(e)}")
        
        return preferences
    
    def _parse_json_list(self, value: str) -> list:
        """解析JSON列表"""
        if not value:
            return []
        try:
            result = json.loads(value)
            return result if isinstance(result, list) else []
        except (json.JSONDecodeError, TypeError):
            return []
    
    def _update_cache(self, session_id: str, record: dict):
        """更新内存缓存"""
        if session_id not in self._session_cache:
            self._session_cache[session_id] = []
        
        self._session_cache[session_id].append(record)
        
        # 限制缓存大小
        if len(self._session_cache[session_id]) > 100:
            self._session_cache[session_id] = self._session_cache[session_id][-50:]


# 全局会话记忆实例
conversation_memory = ConversationMemory()
