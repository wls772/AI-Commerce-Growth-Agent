"""
Copilot Service - AI Copilot 核心服务
提供：流式对话、会话管理、历史记录、快捷问题
"""

import json
import time
import uuid
from typing import AsyncIterator, Optional

from agents.graph import multi_agent_graph
from states.agent_state import create_initial_state
from database.copilot_models import copilot_db
from knowledge.memory import conversation_memory
from services.llm_service import llm_service
from app.logger import logger


# 预设快捷问题
QUICK_QUESTIONS = [
    {"icon": "📊", "title": "销售分析", "question": "分析最近7天的销售数据，有哪些异常？"},
    {"icon": "📣", "title": "广告优化", "question": "广告ROI低怎么办？如何优化？"},
    {"icon": "👥", "title": "用户洞察", "question": "用户复购率下降的原因是什么？如何提升？"},
    {"icon": "🔥", "title": "爆款预测", "question": "哪些商品有爆款潜力？如何打造？"},
    {"icon": "🎯", "title": "竞品分析", "question": "分析主要竞品的价格策略和卖点"},
    {"icon": "📈", "title": "增长策略", "question": "如何提升整体GMV？给出可执行的增长方案"},
]


class CopilotService:
    """AI Copilot 服务"""

    def __init__(self):
        self.db = copilot_db

    # ==================== 会话管理 ====================

    def create_session(self, user_id: str = "anonymous", title: str = "") -> dict:
        """创建新会话"""
        session_id = str(uuid.uuid4())
        self.db.create_session(session_id, user_id, title)
        logger.info(f"[Copilot] 创建会话: {session_id}")
        return {
            "session_id": session_id,
            "title": title or "新会话",
            "status": "active",
        }

    def get_session(self, session_id: str) -> Optional[dict]:
        """获取会话详情"""
        session = self.db.get_session(session_id)
        if session:
            messages = self.db.get_messages(session_id)
            stats = self.db.get_session_stats(session_id)
            return {
                **session,
                "messages": messages,
                "stats": stats,
            }
        return None

    def list_sessions(self, user_id: str = "anonymous", limit: int = 20) -> list:
        """获取会话列表"""
        return self.db.list_sessions(user_id, limit)

    def delete_session(self, session_id: str) -> bool:
        """删除会话"""
        self.db.delete_session(session_id)
        conversation_memory.clear_session_cache(session_id)
        logger.info(f"[Copilot] 删除会话: {session_id}")
        return True

    # ==================== 流式对话 ====================

    async def chat_streaming(
        self,
        user_query: str,
        session_id: Optional[str] = None,
        user_id: str = "anonymous",
    ) -> AsyncIterator[dict]:
        """
        流式对话接口

        Yields:
            {type: "token"|"agent_start"|"agent_end"|"done"|"error", ...}
        """
        try:
            # 1. 创建或获取会话
            if not session_id:
                session_id = str(uuid.uuid4())
                self.db.create_session(session_id, user_id, user_query[:20])
            else:
                session_info = self.db.get_session(session_id)
                if not session_info:
                    self.db.create_session(session_id, user_id)

            # 2. 保存用户消息
            user_msg_id = str(uuid.uuid4())
            self.db.add_message(user_msg_id, session_id, "user", user_query)

            # 3. 更新会话标题
            session_messages = self.db.get_messages(session_id)
            msg_count = len(session_messages)
            if msg_count <= 1:
                self.db.update_session(session_id, title=user_query[:30])

            # 4. 获取历史上下文
            history = self._build_history_context(session_id)

            # 5. 构建初始状态
            initial_state = create_initial_state(
                user_query=user_query,
                session_id=session_id,
            )
            if history:
                initial_state["conversation_history"] = history

            # 6. 发送开始事件
            yield {
                "type": "session_start",
                "session_id": session_id,
                "message": "AI 正在思考...",
            }

            # 7. 执行流式 Agent 工作流
            full_response = ""
            agent_events = []

            async for event in self._stream_agent_workflow(initial_state):
                if event["type"] == "agent_start":
                    agent_name = event.get("agent", "")
                    agent_events.append({"agent": agent_name, "status": "started"})
                    yield {
                        "type": "agent_start",
                        "agent": agent_name,
                        "message": f"{agent_name} 正在分析...",
                    }

                elif event["type"] == "agent_end":
                    agent_name = event.get("agent", "")
                    duration = event.get("duration_ms", 0)
                    agent_events.append({"agent": agent_name, "status": "completed", "duration_ms": duration})
                    yield {
                        "type": "agent_end",
                        "agent": agent_name,
                        "duration_ms": duration,
                        "message": f"{agent_name} 完成 ({duration}ms)",
                    }

                elif event["type"] == "token":
                    content = event.get("content", "")
                    full_response += content
                    yield {
                        "type": "token",
                        "content": content,
                    }

                elif event["type"] == "partial":
                    content = event.get("content", "")
                    full_response += content
                    yield {
                        "type": "partial",
                        "content": content,
                    }

                elif event["type"] == "done":
                    final_state = event.get("state", {})
                    final_report = final_state.get("final_report", full_response)

                    # 8. 保存 AI 回复
                    ai_msg_id = str(uuid.uuid4())
                    self.db.add_message(
                        ai_msg_id, session_id, "assistant", final_report,
                        agent_name="multi_agent",
                    )

                    # 9. 保存到会话记忆
                    conversation_memory.add_interaction(
                        session_id=session_id,
                        user_query=user_query,
                        agent_response=final_report,
                        task_type=final_state.get("task_type", "combined"),
                        agents_used=final_state.get("agents_used", []),
                    )

                    # 10. 发送完成事件
                    yield {
                        "type": "done",
                        "session_id": session_id,
                        "full_response": final_report,
                        "task_type": final_state.get("task_type", "unknown"),
                        "agents_used": final_state.get("agents_used", []),
                        "agent_events": agent_events,
                    }

                elif event["type"] == "error":
                    error_msg = event.get("error", "Unknown error")
                    logger.error(f"[Copilot] 流式对话错误: {error_msg}")
                    yield {
                        "type": "error",
                        "error": error_msg,
                    }

        except Exception as e:
            logger.error(f"[Copilot] 流式对话异常: {str(e)}", exc_info=True)
            yield {
                "type": "error",
                "error": str(e),
            }

    async def _stream_agent_workflow(self, initial_state: dict) -> AsyncIterator[dict]:
        """
        执行流式 Agent 工作流

        利用 LangGraph 的 stream 能力，逐步输出事件
        """
        try:
            # 首先通过 Supervisor 识别意图
            yield {"type": "agent_start", "agent": "Supervisor"}

            from agents.supervisor_agent import identify_intent
            user_query = initial_state.get("user_query", "")
            task_type, agents_to_call = identify_intent(user_query)

            yield {
                "type": "agent_end",
                "agent": "Supervisor",
                "duration_ms": 100,
            }

            # 构建增强的初始状态
            enhanced_state = {
                **initial_state,
                "task_type": task_type,
                "agents_to_call": agents_to_call,
                "agents_used": ["supervisor"],
            }

            # 使用 LangGraph 的 stream 模式
            node_names = {
                "knowledge_agent": "KnowledgeAgent",
                "sales_agent": "SalesAgent",
                "user_agent": "UserAgent",
                "prediction_agent": "PredictionAgent",
                "competitive_agent": "CompetitiveAgent",
                "content_agent": "ContentAgent",
                "advertising_agent": "AdvertisingAgent",
                "recommendation_agent": "RecommendationAgent",
                "strategy_agent": "StrategyAgent",
                "report_generator": "ReportGenerator",
            }

            # 流式执行
            async for event in multi_agent_graph.astream_events(
                enhanced_state,
                version="v2",
            ):
                event_kind = event.get("event", "")
                metadata = event.get("metadata", {})

                if event_kind == "on_chain_start":
                    node_name = metadata.get("name", "")
                    readable_name = node_names.get(node_name, node_name)
                    yield {
                        "type": "agent_start",
                        "agent": readable_name,
                    }

                elif event_kind == "on_chain_end":
                    node_name = metadata.get("name", "")
                    readable_name = node_names.get(node_name, node_name)
                    duration = metadata.get("duration", 0)
                    yield {
                        "type": "agent_end",
                        "agent": readable_name,
                        "duration_ms": duration,
                    }

                elif event_kind == "on_llm_new_token":
                    token = event.get("data", {}).get("chunk", "")
                    if token:
                        yield {
                            "type": "token",
                            "content": token,
                        }

                elif event_kind == "on_chain_stream":
                    chunk = event.get("data", {}).get("chunk", "")
                    if chunk and isinstance(chunk, str):
                        yield {
                            "type": "partial",
                            "content": chunk,
                        }

            # 执行完成，获取最终状态
            result = multi_agent_graph.invoke(enhanced_state)
            yield {
                "type": "done",
                "state": result,
            }

        except Exception as e:
            yield {
                "type": "error",
                "error": str(e),
            }

    # ==================== 普通对话（非流式） ====================

    def chat(
        self,
        user_query: str,
        session_id: Optional[str] = None,
        user_id: str = "anonymous",
    ) -> dict:
        """普通对话（非流式）"""
        try:
            # 创建或获取会话
            if not session_id:
                session_id = str(uuid.uuid4())
                self.db.create_session(session_id, user_id, user_query[:20])

            # 保存用户消息
            user_msg_id = str(uuid.uuid4())
            self.db.add_message(user_msg_id, session_id, "user", user_query)

            # 执行 Agent 工作流
            initial_state = create_initial_state(
                user_query=user_query,
                session_id=session_id,
            )

            start_time = time.time()
            result = multi_agent_graph.invoke(initial_state)
            duration_ms = int((time.time() - start_time) * 1000)

            # 保存 AI 回复
            final_report = result.get("final_report", "报告生成失败")
            ai_msg_id = str(uuid.uuid4())
            self.db.add_message(
                ai_msg_id, session_id, "assistant", final_report,
                agent_name="multi_agent",
            )

            # 保存到会话记忆
            conversation_memory.add_interaction(
                session_id=session_id,
                user_query=user_query,
                agent_response=final_report,
                task_type=result.get("task_type", "combined"),
                agents_used=result.get("agents_used", []),
            )

            # 更新会话标题
            messages = self.db.get_messages(session_id)
            if len(messages) <= 1:
                self.db.update_session(session_id, title=user_query[:30])

            return {
                "session_id": session_id,
                "task_type": result.get("task_type", "unknown"),
                "agents_used": result.get("agents_used", []),
                "execution_time_ms": duration_ms,
                "final_report": final_report,
                "report_summary": result.get("report_summary", ""),
                "sales_result": result.get("sales_result"),
                "user_result": result.get("user_result"),
                "strategy_result": result.get("strategy_result"),
                "competitive_result": result.get("competitive_result"),
                "advertising_result": result.get("advertising_result"),
            }

        except Exception as e:
            logger.error(f"[Copilot] 对话失败: {str(e)}", exc_info=True)
            raise

    # ==================== 历史消息 ====================

    def get_messages(self, session_id: str) -> list:
        """获取会话消息"""
        return self.db.get_messages(session_id)

    def _build_history_context(self, session_id: str) -> list:
        """构建历史上下文"""
        messages = self.db.get_messages(session_id, limit=10)
        history = []
        for msg in messages[-6:]:  # 最近6条
            role = msg.get("role", "")
            content = msg.get("content", "")
            if role in ("user", "assistant"):
                history.append({
                    "role": role,
                    "content": content[:500],
                })
        return history

    # ==================== 快捷问题 ====================

    def get_quick_questions(self) -> list:
        """获取预设快捷问题"""
        return QUICK_QUESTIONS.copy()

    # ==================== 统计信息 ====================

    def get_stats(self, user_id: str = "anonymous") -> dict:
        """获取 Copilot 统计"""
        sessions = self.db.list_sessions(user_id, limit=100)
        total_messages = 0
        for s in sessions:
            msgs = self.db.get_messages(s["id"])
            total_messages += len(msgs)

        return {
            "total_sessions": len(sessions),
            "total_messages": total_messages,
            "active_sessions": len([s for s in sessions if s.get("status") == "active"]),
        }


# 全局实例
copilot_service = CopilotService()
