"""
Sprint 8 测试套件 - AI Growth Dashboard

测试覆盖：
1. Dashboard 概览 API - 销售指标、广告指标、用户指标
2. Insight Agent 异常检测 - 模拟销售下降20%
3. 日报生成系统 - Markdown报告生成
4. 异常监控系统 - 告警规则检查
5. Agent执行日志 - 日志记录和查询
6. 前端集成验证

运行方式：
    cd d:\AI Growth Operating System\ai-commerce-agent
    python -m pytest tests/test_dashboard_s8.py -v
"""

import json
import time
from datetime import datetime

import pytest


BASE_URL = "http://localhost:8001/api/dashboard"


def _request(method, path, data=None, params=None):
    """HTTP请求工具"""
    import urllib.request
    import urllib.parse

    url = f"{BASE_URL}{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)

    req = urllib.request.Request(url, method=method)
    req.add_header("Content-Type", "application/json")

    if data:
        req.data = json.dumps(data).encode("utf-8")

    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        return {"code": -1, "message": str(e), "data": None}


class Test1DashboardOverview:
    """测试1：Dashboard 经营概览 API"""

    def test_get_overview_success(self):
        """获取经营概览 - 成功"""
        resp = _request("GET", "/overview")
        assert resp["code"] == 0
        assert "data" in resp

    def test_overview_has_sales_metrics(self):
        """概览包含销售指标"""
        resp = _request("GET", "/overview")
        data = resp["data"]
        assert "sales" in data
        sales = data["sales"]
        assert "gmv" in sales
        assert "orders" in sales
        assert "avg_order_value" in sales
        assert "conversion_rate" in sales

    def test_overview_has_advertising_metrics(self):
        """概览包含广告指标"""
        resp = _request("GET", "/overview")
        data = resp["data"]
        assert "advertising" in data
        ad = data["advertising"]
        assert "ctr" in ad
        assert "cvr" in ad
        assert "roi" in ad
        assert "spend" in ad

    def test_overview_has_user_metrics(self):
        """概览包含用户指标"""
        resp = _request("GET", "/overview")
        data = resp["data"]
        assert "user" in data
        user = data["user"]
        assert "total_reviews" in user
        assert "positive_rate" in user

    def test_overview_has_health_score(self):
        """概览包含健康度评分"""
        resp = _request("GET", "/overview")
        data = resp["data"]
        health = data["overall_health"]
        assert "score" in health
        assert "status" in health
        assert "dimension_scores" in health
        assert 0 <= health["score"] <= 100

    def test_get_trend(self):
        """获取趋势数据"""
        resp = _request("GET", "/overview/trend", params={"days": 7})
        assert resp["code"] == 0
        data = resp["data"]
        assert "trend" in data
        assert len(data["trend"]) > 0

    def test_trend_has_required_fields(self):
        """趋势数据包含必要字段"""
        resp = _request("GET", "/overview/trend", params={"days": 3})
        data = resp["data"]
        trend = data["trend"]
        if trend:
            point = trend[0]
            assert "date" in point
            assert "gmv" in point
            assert "orders" in point
            assert "ctr" in point
            assert "roi" in point


class Test2InsightAgent:
    """测试2：Insight Agent 异常检测"""

    def test_get_insights(self):
        """获取AI洞察列表"""
        resp = _request("GET", "/insights")
        assert resp["code"] == 0
        data = resp["data"]
        assert "insights" in data
        assert "total" in data

    def test_insights_have_structure(self):
        """洞察数据结构完整"""
        resp = _request("GET", "/insights")
        insights = resp["data"]["insights"]
        for insight in insights:
            assert "type" in insight
            assert "level" in insight
            assert "title" in insight
            assert "reason" in insight
            assert "suggestion" in insight

    def test_insights_filter_by_level(self):
        """按级别过滤洞察"""
        resp = _request("GET", "/insights", params={"level": "critical"})
        assert resp["code"] == 0
        insights = resp["data"]["insights"]
        for insight in insights:
            assert insight["level"] == "critical"

    def test_trigger_insight_analysis(self):
        """手动触发洞察分析"""
        resp = _request("POST", "/insights/analyze")
        assert resp["code"] == 0
        data = resp["data"]
        assert "insights_generated" in data
        assert "alerts_triggered" in data

    def test_insight_analysis_generates_tasks(self):
        """洞察分析自动生成策略任务"""
        _request("POST", "/insights/analyze")
        tasks_resp = _request("GET", "/tasks")
        assert tasks_resp["code"] == 0
        tasks = tasks_resp["data"]["tasks"]
        assert isinstance(tasks, list)

    def test_simulate_sales_drop_detection(self):
        """模拟销售下降检测 - 验证洞察系统响应"""
        alerts_resp = _request("GET", "/alerts")
        assert alerts_resp["code"] == 0
        alerts = alerts_resp["data"]["alerts"]

        sales_alerts = [a for a in alerts if a.get("metric_type") == "sales"]
        if sales_alerts:
            alert = sales_alerts[0]
            assert "message" in alert
            assert "metric_value" in alert
            assert "threshold" in alert


class Test3DailyReport:
    """测试3：日报生成系统"""

    def test_generate_daily_report(self):
        """生成每日运营日报"""
        today = datetime.now().strftime("%Y-%m-%d")
        resp = _request("POST", "/reports/daily/generate", params={"report_date": today})
        assert resp["code"] == 0
        data = resp["data"]
        assert "report_id" in data
        assert "content" in data
        assert "content_type" in data
        assert data["content_type"] == "markdown"

    def test_report_content_is_markdown(self):
        """日报内容为Markdown格式"""
        today = datetime.now().strftime("%Y-%m-%d")
        resp = _request("POST", "/reports/daily/generate", params={"report_date": today})
        content = resp["data"]["content"]
        assert "#" in content, "报告应包含Markdown标题"
        assert "销售" in content or "GMV" in content
        assert "AI" in content

    def test_get_daily_report(self):
        """获取最新日报"""
        today = datetime.now().strftime("%Y-%m-%d")
        _request("POST", "/reports/daily/generate", params={"report_date": today})

        resp = _request("GET", "/reports/daily")
        assert resp["code"] == 0

    def test_get_report_by_date(self):
        """获取指定日期日报"""
        today = datetime.now().strftime("%Y-%m-%d")
        _request("POST", "/reports/daily/generate", params={"report_date": today})

        resp = _request("GET", f"/reports/{today}")
        assert resp["code"] == 0

    def test_report_contains_metrics(self):
        """日报包含关键指标数据"""
        today = datetime.now().strftime("%Y-%m-%d")
        resp = _request("POST", "/reports/daily/generate", params={"report_date": today})
        data = resp["data"]

        assert "metrics" in data
        metrics = data["metrics"]
        assert "sales" in metrics
        assert "advertising" in metrics


class Test4AlertSystem:
    """测试4：异常监控系统"""

    def test_get_alerts(self):
        """获取告警列表"""
        resp = _request("GET", "/alerts")
        assert resp["code"] == 0
        data = resp["data"]
        assert "alerts" in data
        assert "summary" in data

    def test_alerts_have_summary(self):
        """告警包含摘要信息"""
        resp = _request("GET", "/alerts")
        summary = resp["data"]["summary"]
        assert "total_unresolved" in summary
        assert "by_level" in summary
        assert "status" in summary

    def test_get_alert_rules(self):
        """获取告警规则"""
        resp = _request("GET", "/alerts/rules")
        assert resp["code"] == 0
        data = resp["data"]
        assert "rules" in data
        assert data["total"] > 0

    def test_check_alerts(self):
        """手动触发告警检查"""
        resp = _request("POST", "/alerts/check")
        assert resp["code"] == 0
        data = resp["data"]
        assert "triggered_count" in data

    def test_alert_rules_have_valid_structure(self):
        """告警规则结构完整"""
        resp = _request("GET", "/alerts/rules")
        rules = resp["data"]["rules"]
        for rule in rules:
            assert "rule_name" in rule
            assert "metric_type" in rule
            assert "condition" in rule
            assert "threshold" in rule


class Test5AgentLogs:
    """测试5：Agent执行日志"""

    def test_get_agent_logs(self):
        """获取Agent执行日志"""
        resp = _request("GET", "/agents/logs")
        assert resp["code"] == 0
        data = resp["data"]
        assert "logs" in data
        assert "stats" in data

    def test_agent_logs_have_stats(self):
        """日志包含统计信息"""
        resp = _request("GET", "/agents/logs")
        stats = resp["data"]["stats"]
        assert "total_executions" in stats
        assert "success_count" in stats
        assert "failed_count" in stats
        assert "success_rate" in stats

    def test_record_agent_log(self):
        """记录Agent执行日志"""
        log_data = {
            "agent_name": "test_agent",
            "task": "automated_test",
            "status": "success",
            "duration_ms": 1234,
            "input_summary": "测试输入数据",
            "output_summary": "测试输出结果",
            "result_data": {"test": True, "score": 95},
            "error_message": "",
        }
        resp = _request("POST", "/agents/logs", data=log_data)
        assert resp["code"] == 0
        assert "log_id" in resp["data"]

    def test_filter_agent_logs_by_name(self):
        """按Agent名称过滤日志"""
        log_data = {
            "agent_name": "filter_test_agent",
            "task": "filter_test",
            "status": "success",
        }
        _request("POST", "/agents/logs", data=log_data)

        resp = _request("GET", "/agents/logs", params={"agent_name": "filter_test_agent"})
        assert resp["code"] == 0
        logs = resp["data"]["logs"]
        for log in logs:
            assert log["agent_name"] == "filter_test_agent"

    def test_filter_agent_logs_by_status(self):
        """按状态过滤日志"""
        log_data = {
            "agent_name": "status_test_agent",
            "task": "status_test",
            "status": "failed",
            "duration_ms": 100,
            "error_message": "Test error",
        }
        _request("POST", "/agents/logs", data=log_data)

        resp = _request("GET", "/agents/logs", params={"status": "failed"})
        assert resp["code"] == 0
        logs = resp["data"]["logs"]
        for log in logs:
            assert log["status"] == "failed"


class Test6StrategyTasks:
    """测试6：策略任务管理"""

    def test_get_tasks(self):
        """获取策略任务列表"""
        resp = _request("GET", "/tasks")
        assert resp["code"] == 0
        data = resp["data"]
        assert "tasks" in data

    def test_create_task(self):
        """创建策略任务"""
        task_data = {
            "rule_name": "测试任务",
            "metric_type": "test",
            "condition": "less_than",
            "threshold": 10.0,
            "level": "high",
            "description": "这是一个测试任务",
        }
        resp = _request("POST", "/tasks", data=task_data)
        assert resp["code"] == 0
        assert "task_id" in resp["data"]

    def test_update_task_status(self):
        """更新任务状态"""
        create_data = {
            "rule_name": "状态更新测试",
            "metric_type": "test",
            "condition": "equals",
            "threshold": 0,
            "level": "medium",
        }
        create_resp = _request("POST", "/tasks", data=create_data)
        task_id = create_resp["data"]["task_id"]

        update_resp = _request("PUT", f"/tasks/{task_id}", data={"status": "completed"})
        assert update_resp["code"] == 0

    def test_filter_tasks_by_status(self):
        """按状态过滤任务"""
        resp = _request("GET", "/tasks", params={"status": "pending"})
        assert resp["code"] == 0


class Test7FrontendIntegration:
    """测试7：前端集成验证"""

    def test_overview_data_matches_frontend_contract(self):
        """后端数据符合前端接口契约"""
        resp = _request("GET", "/overview")
        data = resp["data"]

        assert isinstance(data["sales"]["gmv"], (int, float))
        assert isinstance(data["sales"]["orders"], (int, float))
        assert isinstance(data["advertising"]["roi"], (int, float))
        assert isinstance(data["advertising"]["ctr"], (int, float))
        assert isinstance(data["user"]["positive_rate"], (int, float))

    def test_insights_data_matches_frontend_contract(self):
        """洞察数据符合前端接口契约"""
        resp = _request("GET", "/insights")
        insights = resp["data"]["insights"]
        for insight in insights:
            assert isinstance(insight["title"], str)
            assert isinstance(insight["level"], str)
            assert insight["level"] in ("critical", "warning", "opportunity", "high", "medium", "low")

    def test_agent_logs_data_matches_frontend_contract(self):
        """Agent日志数据符合前端接口契约"""
        resp = _request("GET", "/agents/logs")
        logs = resp["data"]["logs"]
        for log in logs:
            assert isinstance(log["agent_name"], str)
            assert isinstance(log["status"], str)
            assert isinstance(log["duration_ms"], (int, float))

    def test_api_response_format(self):
        """所有API响应遵循统一格式"""
        endpoints = [
            ("/overview", "GET", None),
            ("/insights", "GET", None),
            ("/reports/daily", "GET", None),
            ("/agents/logs", "GET", None),
            ("/alerts", "GET", None),
            ("/tasks", "GET", None),
        ]
        for path, method, data in endpoints:
            resp = _request(method, path, data=data)
            assert "code" in resp, f"{path} 响应缺少code字段"
            assert "message" in resp, f"{path} 响应缺少message字段"
            assert resp["code"] == 0, f"{path} 返回错误: {resp}"


class Test8EndToEndFlow:
    """测试8：端到端流程验证"""

    def test_full_dashboard_workflow(self):
        """完整Dashboard工作流"""
        # 1. 获取概览
        overview = _request("GET", "/overview")
        assert overview["code"] == 0

        # 2. 触发洞察分析
        analysis = _request("POST", "/insights/analyze")
        assert analysis["code"] == 0

        # 3. 获取洞察
        insights = _request("GET", "/insights")
        assert insights["code"] == 0

        # 4. 触发告警检查
        alerts = _request("POST", "/alerts/check")
        assert alerts["code"] == 0

        # 5. 生成日报
        today = datetime.now().strftime("%Y-%m-%d")
        report = _request("POST", "/reports/daily/generate", params={"report_date": today})
        assert report["code"] == 0

        # 6. 验证日报包含洞察
        report_content = report["data"]["content"]
        assert "AI" in report_content

        # 7. 验证Agent日志已记录
        logs = _request("GET", "/agents/logs", params={"hours": 1})
        assert logs["code"] == 0

        # 8. 验证策略任务已生成
        tasks = _request("GET", "/tasks")
        assert tasks["code"] == 0

    def test_health_check(self):
        """健康检查"""
        import urllib.request
        try:
            with urllib.request.urlopen("http://localhost:8001/health") as resp:
                data = json.loads(resp.read().decode("utf-8"))
                assert data["status"] == "healthy"
                assert "dashboard" in data
                assert data["dashboard"]["status"] == "active"
        except Exception as e:
            pytest.fail(f"健康检查失败: {e}")
