"""
Conversation Memory 单元测试
"""

import pytest
from knowledge.memory import ConversationMemory, conversation_memory


class TestConversationMemory:
    """ConversationMemory 测试类"""
    
    def setup_method(self):
        """测试前准备"""
        self.memory = ConversationMemory()
        self.session_id = "test_session_001"
    
    def teardown_method(self):
        """测试后清理"""
        self.memory.clear_session_cache(self.session_id)
    
    def test_add_interaction(self):
        """测试添加交互"""
        mem_id = self.memory.add_interaction(
            session_id=self.session_id,
            user_query="如何提升销售额？",
            agent_response="建议从三个方面提升...",
            task_type="growth_strategy",
            agents_used=["supervisor", "strategy_agent"],
            knowledge_sources=["品牌知识", "营销知识"],
        )
        assert mem_id > 0
        print(f"添加成功，记忆ID: {mem_id}")
    
    def test_get_session_history(self):
        """测试获取会话历史"""
        # 先添加一条记录
        self.memory.add_interaction(
            session_id=self.session_id,
            user_query="如何提升销售额？",
            agent_response="建议从三个方面提升...",
            task_type="growth_strategy",
        )
        
        # 获取历史
        history = self.memory.get_session_history(self.session_id)
        
        assert "session_id" in history
        assert "interactions" in history
        assert "context_summary" in history
        assert len(history["interactions"]) > 0
        
        print(f"获取历史: {len(history['interactions'])} 条记录")
        print(f"上下文摘要: {history.get('context_summary', '')[:50]}...")
    
    def test_get_relevant_history(self):
        """测试搜索相关历史"""
        # 添加多条记录
        self.memory.add_interaction(
            session_id=self.session_id,
            user_query="如何提升销售额？",
            agent_response="建议优化渠道",
            task_type="sales_analysis",
        )
        self.memory.add_interaction(
            session_id="test_session_002",
            user_query="用户复购率低怎么办？",
            agent_response="建立会员体系",
            task_type="user_analysis",
        )
        
        # 搜索相关历史
        results = self.memory.get_relevant_history("销售额提升")
        
        assert isinstance(results, list)
        print(f"搜索到 {len(results)} 条相关历史")
    
    def test_build_context_from_history(self):
        """测试从历史构建上下文"""
        # 添加记录
        self.memory.add_interaction(
            session_id=self.session_id,
            user_query="如何提升销售额？",
            agent_response="建议优化渠道和达人合作",
            task_type="growth_strategy",
        )
        
        # 构建上下文
        context = self.memory.build_context_from_history(
            user_query="提升销售",
            session_id=self.session_id,
            task_type="growth_strategy",
        )
        
        assert isinstance(context, str)
        print(f"构建的上下文长度: {len(context)} 字符")
    
    def test_get_memory_stats(self):
        """测试获取统计信息"""
        stats = self.memory.get_memory_stats()
        
        assert "total_memories" in stats
        assert "total_sessions" in stats
        assert "cache_size" in stats
        
        print(f"统计: {stats}")
    
    def test_clear_session_cache(self):
        """测试清理缓存"""
        # 添加记录到缓存
        self.memory.add_interaction(
            session_id=self.session_id,
            user_query="测试问题",
            agent_response="测试回答",
        )
        
        # 清理缓存
        self.memory.clear_session_cache(self.session_id)
        
        stats = self.memory.get_memory_stats()
        print(f"清理后缓存大小: {stats['cache_size']}")


class TestConversationMemoryIntegration:
    """集成测试"""
    
    def test_full_workflow(self):
        """测试完整工作流"""
        memory = ConversationMemory()
        session_id = "integration_test_001"
        
        # 1. 添加交互
        mem_id = memory.add_interaction(
            session_id=session_id,
            user_query="我想提升电商销售额",
            agent_response="根据分析，建议从以下几个方面入手...",
            task_type="growth_strategy",
            agents_used=["supervisor", "strategy_agent"],
            knowledge_sources=["品牌知识", "营销知识"],
            analysis_result={
                "strategy_summary": "增长策略总结",
                "recommendations": ["优化达人投放", "提升私域流量"],
            },
        )
        assert mem_id > 0
        
        # 2. 获取历史
        history = memory.get_session_history(session_id)
        assert len(history["interactions"]) >= 1
        
        # 3. 构建上下文
        context = memory.build_context_from_history(
            user_query="提升销售",
            session_id=session_id,
        )
        assert isinstance(context, str)
        
        # 4. 搜索相关历史
        results = memory.get_relevant_history("电商销售")
        assert isinstance(results, list)
        
        print("集成测试通过！")
        print(f"  - 添加记忆ID: {mem_id}")
        print(f"  - 历史记录数: {len(history['interactions'])}")
        print(f"  - 上下文长度: {len(context)} 字符")
        print(f"  - 相关历史数: {len(results)}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
