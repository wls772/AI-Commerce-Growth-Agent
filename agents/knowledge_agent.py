"""
Knowledge Retrieval Agent - 知识检索节点
在Supervisor之后、业务Agent之前执行，为下游Agent提供企业知识

工作流程：
1. 从state获取user_query、task_type和session_id
2. 调用Retriever检索相关企业知识
3. 调用ConversationMemory获取会话历史上下文
4. 合并知识和历史上下文
5. 将合并后的上下文写入state.knowledge_context
6. 记录知识来源到state.knowledge_sources
"""

from typing import Any

from states.agent_state import AgentState, AgentName
from knowledge import retriever
from knowledge.memory import conversation_memory
from app.logger import logger


def knowledge_retrieval_node(state: AgentState) -> dict[str, Any]:
    """
    知识检索节点（升级版 - 集成会话记忆）
    
    在业务Agent执行前，先检索：
    1. 企业知识库（RAG检索）
    2. 会话历史记忆（Conversation Memory）
    
    将两者合并注入状态，供下游Agent使用。
    
    Args:
        state: 当前Agent状态
        
    Returns:
        更新的状态字段
    """
    user_query = state.get("user_query", "")
    task_type = state.get("task_type", "")
    session_id = state.get("session_id", "")
    agents_used = state.get("agents_used", [])
    
    logger.info(
        f"[KnowledgeRetrieval] 执行知识检索: "
        f"query='{user_query[:30]}...', task_type={task_type}, "
        f"session={session_id}"
    )
    
    # 1. 检索企业知识库
    knowledge_context = ""
    knowledge_sources = []
    
    store_stats = retriever._store.get_stats()
    total_vectors = store_stats.get("total_vectors", 0)
    
    if total_vectors > 0:
        knowledge_context = retriever.retrieve_for_agent(
            query=user_query,
            task_type=task_type,
        )
        knowledge_sources = _extract_sources(knowledge_context)
        logger.info(
            f"[KnowledgeRetrieval] 企业知识检索完成: "
            f"{len(knowledge_context)}字符, {len(knowledge_sources)}类来源"
        )
    else:
        logger.info("[KnowledgeRetrieval] 企业知识库为空")
    
    # 2. 检索会话历史记忆
    history_context = ""
    if session_id:
        history_context = conversation_memory.build_context_from_history(
            user_query=user_query,
            session_id=session_id,
            task_type=task_type,
        )
        if history_context:
            logger.info(
                f"[KnowledgeRetrieval] 会话记忆检索完成: "
                f"{len(history_context)}字符"
            )
    
    # 3. 合并上下文
    merged_context = _merge_contexts(knowledge_context, history_context)
    
    # 4. 添加记忆来源
    if history_context:
        knowledge_sources.append("会话历史")
    
    context_length = len(merged_context) if merged_context else 0
    logger.info(
        f"[KnowledgeRetrieval] 最终检索完成: "
        f"合并后长度={context_length}字符, 总来源数={len(knowledge_sources)}"
    )
    
    return {
        "knowledge_context": merged_context,
        "knowledge_sources": knowledge_sources,
        "agents_used": agents_used + [AgentName.KNOWLEDGE_AGENT],
    }


def _merge_contexts(knowledge_context: str, history_context: str) -> str:
    """
    合并企业知识和会话历史
    
    Args:
        knowledge_context: 企业知识上下文
        history_context: 会话历史上下文
        
    Returns:
        合并后的上下文
    """
    if not knowledge_context:
        return history_context
    if not history_context:
        return knowledge_context
    
    # 企业知识在前，会话历史在后
    return f"{knowledge_context}\n\n{history_context}"


def _extract_sources(context: str) -> list[str]:
    """
    从知识上下文中提取来源列表
    
    Args:
        context: 格式化的知识上下文
        
    Returns:
        来源类型列表
    """
    if not context:
        return []
    
    sources = set()
    source_prefixes = ["品牌知识", "商品知识", "营销知识", "运营案例"]
    
    for prefix in source_prefixes:
        if f"[{prefix}]" in context:
            sources.add(prefix)
    
    return list(sources)


def route_after_knowledge(state: AgentState) -> str:
    """
    知识检索后的路由决策
    
    根据Supervisor的判断，路由到对应的业务Agent
    
    Args:
        state: 当前Agent状态
        
    Returns:
        下一个节点名称
    """
    agents_to_call = state.get("agents_to_call", [])
    
    if not agents_to_call:
        return AgentName.REPORT_GENERATOR
    
    return agents_to_call[0]


def get_next_agent_after_knowledge(state: AgentState, current_agent: str) -> str:
    """
    知识检索后获取下一个Agent
    
    Args:
        state: 当前Agent状态
        current_agent: 当前正在执行的Agent
        
    Returns:
        下一个节点名称
    """
    agents_to_call = state.get("agents_to_call", [])
    
    try:
        current_idx = agents_to_call.index(current_agent)
        if current_idx + 1 < len(agents_to_call):
            return agents_to_call[current_idx + 1]
    except ValueError:
        pass
    
    return AgentName.REPORT_GENERATOR
