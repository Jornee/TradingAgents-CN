#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票选择功能演示脚本

展示如何使用因子选股器进行自动选股
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from tradingagents.selection import FactorStockSelector, StockSelectionScheduler


def demo_basic_selection():
    """演示基本选股功能"""
    print("\n" + "="*60)
    print("演示1: 基本选股功能")
    print("="*60 + "\n")
    
    # 创建选股器
    selector = FactorStockSelector(output_dir="./data/stock_selection")
    
    # 查看可用策略
    print("📋 可用的预定义策略:")
    strategies = selector.get_available_strategies()
    for name, desc in strategies.items():
        print(f"  • {name}: {desc}")
    
    print("\n🔍 执行综合评分选股...")
    
    # 使用示例股票池（实际使用时可以省略，会自动获取全市场股票）
    sample_pool = [
        "600519",  # 贵州茅台
        "600036",  # 招商银行
        "000001",  # 平安银行
        "000858",  # 五粮液
        "300750",  # 宁德时代
    ]
    
    # 执行选股
    results = selector.select_stocks(
        stock_pool=sample_pool,
        strategy="综合评分",
        top_n=5,
        min_score=0.5  # 降低分数要求以便演示
    )
    
    # 显示结果
    print(f"\n✅ 选股完成，共选出 {len(results)} 只股票:\n")
    for i, stock in enumerate(results, 1):
        print(f"{i}. {stock['stock_name']} ({stock['stock_code']})")
        print(f"   总分: {stock['total_score']:.3f}")
        print(f"   因子得分: {stock['factor_scores']}")
        print()


def demo_custom_factors():
    """演示自定义因子选股"""
    print("\n" + "="*60)
    print("演示2: 自定义因子选股")
    print("="*60 + "\n")
    
    selector = FactorStockSelector(output_dir="./data/stock_selection")
    
    # 自定义因子和权重
    custom_factors = {
        "rsi": 0.3,           # RSI占30%
        "macd": 0.3,          # MACD占30%
        "momentum_20d": 0.4   # 20日动量占40%
    }
    
    print("🎯 使用自定义因子:")
    for factor, weight in custom_factors.items():
        print(f"  • {factor}: {weight*100}%")
    
    sample_pool = ["600519", "600036", "000001", "000858", "300750"]
    
    results = selector.select_stocks(
        stock_pool=sample_pool,
        custom_factors=custom_factors,
        top_n=3,
        min_score=0.5
    )
    
    print(f"\n✅ 选股完成，共选出 {len(results)} 只股票:\n")
    for i, stock in enumerate(results, 1):
        print(f"{i}. {stock['stock_name']} ({stock['stock_code']})")
        print(f"   总分: {stock['total_score']:.3f}")
        print()


def demo_all_strategies():
    """演示所有预定义策略"""
    print("\n" + "="*60)
    print("演示3: 测试所有预定义策略")
    print("="*60 + "\n")
    
    selector = FactorStockSelector(output_dir="./data/stock_selection")
    
    sample_pool = ["600519", "600036", "000001", "000858", "300750"]
    
    strategies = selector.get_available_strategies()
    
    for strategy_name in strategies.keys():
        print(f"\n📊 策略: {strategy_name}")
        print(f"   描述: {strategies[strategy_name]}")
        
        try:
            results = selector.select_stocks(
                stock_pool=sample_pool,
                strategy=strategy_name,
                top_n=3,
                min_score=0.4
            )
            
            if results:
                print(f"   前3名:")
                for i, stock in enumerate(results[:3], 1):
                    print(f"   {i}. {stock['stock_name']} - {stock['total_score']:.3f}")
            else:
                print("   未选出符合条件的股票")
                
        except Exception as e:
            print(f"   ❌ 执行失败: {e}")


def demo_scheduler_basic():
    """演示基本调度器功能"""
    print("\n" + "="*60)
    print("演示4: 定时任务调度器")
    print("="*60 + "\n")
    
    # 创建调度器（使用配置文件）
    config_file = "./config/stock_selection_config.json"
    scheduler = StockSelectionScheduler(config_file=config_file)
    
    print("📋 当前配置的任务:")
    for task in scheduler.config["tasks"]:
        status = "✅ 启用" if task.get("enabled") else "❌ 禁用"
        print(f"  • {task['name']} - {task['schedule_time']} [{status}]")
        print(f"    策略: {task['strategy']}, 数量: {task['top_n']}")
    
    print("\n💡 可以使用以下方法:")
    print("  • scheduler.start()         - 启动调度器")
    print("  • scheduler.run_once()      - 立即执行一次所有任务")
    print("  • scheduler.add_task()      - 添加新任务")
    print("  • scheduler.enable_task()   - 启用任务")
    print("  • scheduler.disable_task()  - 禁用任务")


def demo_run_once():
    """演示立即执行任务"""
    print("\n" + "="*60)
    print("演示5: 立即执行选股任务")
    print("="*60 + "\n")
    
    config_file = "./config/stock_selection_config.json"
    scheduler = StockSelectionScheduler(config_file=config_file)
    
    # 找到第一个启用的任务
    enabled_tasks = [t for t in scheduler.config["tasks"] if t.get("enabled")]
    
    if enabled_tasks:
        task_name = enabled_tasks[0]["name"]
        print(f"🚀 立即执行任务: {task_name}")
        scheduler.run_once(task_name)
        
        # 查看执行历史
        print("\n📊 执行历史:")
        history = scheduler.get_execution_history(limit=5)
        for record in history[-3:]:
            status = "✅" if record["success"] else "❌"
            print(f"  {status} {record['task_name']} - {record['timestamp']}")
            if record.get("top_stocks"):
                print(f"     前3名: {', '.join([s['name'] for s in record['top_stocks'][:3]])}")
    else:
        print("⚠️  没有启用的任务")


def demo_add_custom_task():
    """演示添加自定义任务"""
    print("\n" + "="*60)
    print("演示6: 添加自定义定时任务")
    print("="*60 + "\n")
    
    config_file = "./config/stock_selection_config_custom.json"
    scheduler = StockSelectionScheduler(config_file=config_file)
    
    # 添加自定义任务
    print("➕ 添加自定义任务...")
    
    def my_callback(results, task):
        """任务完成后的回调函数"""
        print(f"\n🎉 任务 '{task['name']}' 完成!")
        print(f"   选出 {len(results)} 只股票")
        if results:
            print(f"   第一名: {results[0]['stock_name']} ({results[0]['total_score']:.3f})")
    
    scheduler.add_task(
        name="我的动量策略",
        strategy="动量策略",
        schedule_time="14:30",
        top_n=5,
        min_score=0.65,
        callback=my_callback,
        enabled=True
    )
    
    print("\n📋 任务列表:")
    for task in scheduler.config["tasks"]:
        print(f"  • {task['name']} - {task['schedule_time']}")


def main():
    """主函数"""
    print("\n" + "🎯 "* 20)
    print("   TradingAgents-CN 股票选择功能演示")
    print("🎯 " * 20 + "\n")
    
    demos = {
        "1": ("基本选股功能", demo_basic_selection),
        "2": ("自定义因子选股", demo_custom_factors),
        "3": ("所有预定义策略", demo_all_strategies),
        "4": ("定时任务调度器", demo_scheduler_basic),
        "5": ("立即执行任务", demo_run_once),
        "6": ("添加自定义任务", demo_add_custom_task),
        "0": ("运行所有演示", None)
    }
    
    print("请选择演示项目:")
    for key, (name, _) in demos.items():
        print(f"  {key}. {name}")
    
    choice = input("\n请输入选项 (默认0): ").strip() or "0"
    
    if choice == "0":
        # 运行所有演示
        for key in ["1", "2", "3", "4", "5", "6"]:
            if key in demos and demos[key][1]:
                try:
                    demos[key][1]()
                    input("\n按回车继续下一个演示...")
                except Exception as e:
                    print(f"\n❌ 演示出错: {e}")
                    import traceback
                    traceback.print_exc()
    elif choice in demos and demos[choice][1]:
        try:
            demos[choice][1]()
        except Exception as e:
            print(f"\n❌ 演示出错: {e}")
            import traceback
            traceback.print_exc()
    else:
        print("❌ 无效选项")
    
    print("\n" + "="*60)
    print("演示结束！")
    print("="*60)
    print("\n💡 提示:")
    print("  • 选股结果保存在: ./data/stock_selection/")
    print("  • 配置文件位于: ./config/stock_selection_config.json")
    print("  • 查看文档了解更多功能")
    print()


if __name__ == "__main__":
    main()
