#!/usr/bin/env python3
"""
验证数据同步调度器
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scheduler.sync_job import (
    DataSyncScheduler,
    sync_scheduler,
    trigger_source_sync,
    trigger_all_sync,
    get_scheduler_status,
)
from datetime import datetime


def test_scheduler_init():
    """测试调度器初始化"""
    print("\n" + "=" * 60)
    print("1. 测试调度器初始化")
    print("=" * 60)
    
    scheduler = DataSyncScheduler()
    status = scheduler.get_status()
    
    print(f"✅ 调度器初始化成功")
    print(f"   运行状态: {status['running']}")
    print(f"   定时任务数: {len(status['jobs'])}")
    
    for job in status['jobs']:
        print(f"   - {job['name']}: {job['trigger']}")


def test_manual_sync():
    """测试手动触发同步"""
    print("\n" + "=" * 60)
    print("2. 测试手动触发同步")
    print("=" * 60)
    
    # 触发商品同步
    result = trigger_source_sync("ecommerce")
    print(f"✅ 商品数据同步: {result['success']}")
    print(f"   {result.get('message', '')}")
    
    # 触发竞品同步
    result = trigger_source_sync("competitor")
    print(f"✅ 竞品数据同步: {result['success']}")
    print(f"   {result.get('message', '')}")
    
    # 触发评论同步
    result = trigger_source_sync("reviews")
    print(f"✅ 评论数据同步: {result['success']}")
    print(f"   {result.get('message', '')}")
    
    # 触发广告同步
    result = trigger_source_sync("ads")
    print(f"✅ 广告数据同步: {result['success']}")
    print(f"   {result.get('message', '')}")


def test_full_sync():
    """测试全量同步"""
    print("\n" + "=" * 60)
    print("3. 测试全量同步")
    print("=" * 60)
    
    result = trigger_all_sync()
    
    print(f"✅ 全量同步结果: {result['success']}")
    
    for source, source_result in result.get("results", {}).items():
        status = "✅" if source_result.get("success") else "❌"
        print(f"   {status} {source}: {source_result.get('message', '')}")


def test_scheduler_start_stop():
    """测试调度器启动/停止"""
    print("\n" + "=" * 60)
    print("4. 测试调度器启动/停止")
    print("=" * 60)
    
    scheduler = DataSyncScheduler()
    
    # 启动
    scheduler.start()
    status = scheduler.get_status()
    print(f"✅ 调度器启动: running={status['running']}")
    
    # 停止
    scheduler.stop()
    status = scheduler.get_status()
    print(f"✅ 调度器停止: running={status['running']}")


def test_sync_logs():
    """测试同步日志"""
    print("\n" + "=" * 60)
    print("5. 测试同步日志")
    print("=" * 60)
    
    scheduler = DataSyncScheduler()
    
    # 触发一次同步生成日志
    scheduler.trigger_sync("ecommerce")
    
    # 检查日志
    history = scheduler.get_sync_history(limit=5)
    print(f"✅ 同步历史记录: {len(history)} 条")
    
    for record in history[-3:]:
        print(f"   - [{record['timestamp'][:19]}] {record['source']}: {record['message']}")


def test_data_summary():
    """测试数据汇总"""
    print("\n" + "=" * 60)
    print("6. 测试数据汇总")
    print("=" * 60)
    
    from mcp.database import MCPDatabase
    db = MCPDatabase()
    
    summary = db.get_data_summary()
    
    print(f"✅ 数据汇总:")
    print(f"   商品数: {summary['products']}")
    print(f"   评论数: {summary['reviews']}")
    print(f"   竞品数: {summary['competitors']}")
    print(f"   最后同步: {summary['last_sync']}")


def main():
    """运行所有测试"""
    print("\n" + "#" * 60)
    print("# 数据同步调度器验证")
    print("#" * 60)
    
    tests = [
        ("调度器初始化", test_scheduler_init),
        ("手动同步", test_manual_sync),
        ("全量同步", test_full_sync),
        ("启动停止", test_scheduler_start_stop),
        ("同步日志", test_sync_logs),
        ("数据汇总", test_data_summary),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            test_func()
            results.append((name, "✅", "通过"))
        except Exception as e:
            import traceback
            traceback.print_exc()
            results.append((name, "❌", str(e)[:50]))
    
    # 汇总
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    for name, status, detail in results:
        print(f"{status} {name}: {detail}")
    
    passed = sum(1 for _, status, _ in results if status == "✅")
    total = len(results)
    print(f"\n通过率: {passed}/{total} ({passed/total*100:.0f}%)")


if __name__ == "__main__":
    main()
