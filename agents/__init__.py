"""
Agents 模块 - 多Agent协作

包含：
- Supervisor Agent: 意图识别与任务调度
- Sales Agent: 销售分析
- User Agent: 用户分析
- Strategy Agent: 增长策略
- Competitive Agent: 竞品分析
- Knowledge Agent: 知识检索
"""

from agents.competitive_agent import competitive_agent_node

__all__ = [
    "competitive_agent_node",
]
