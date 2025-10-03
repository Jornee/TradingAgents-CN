#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
每日自动选股运行脚本

用法:
1. 立即执行一次: python scripts/run_daily_selection.py --once
2. 启动调度器: python scripts/run_daily_selection.py --start
3. 指定配置文件: python scripts/run_daily_selection.py --config config/my_config.json
"""

import sys
import os
import argparse
import logging
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from tradingagents.selection import FactorStockSelector, StockSelectionScheduler

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('./data/stock_selection/selection.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


def run_once(config_file: str, task_name: str = None):
    """
    立即执行一次选股任务
    
    Args:
        config_file: 配置文件路径
        task_name: 任务名称，如果为None则执行所有任务
    """
    logger.info("=" * 60)
    logger.info("立即执行选股任务")
    logger.info("=" * 60)
    
    scheduler = StockSelectionScheduler(config_file=config_file)
    
    if task_name:
        logger.info(f"执行指定任务: {task_name}")
        scheduler.run_once(task_name)
    else:
        logger.info("执行所有启用的任务")
        scheduler.run_once()
    
    # 显示执行历史
    logger.info("\n最近执行历史:")
    history = scheduler.get_execution_history(limit=5)
    for record in history[-5:]:
        status = "✅" if record["success"] else "❌"
        logger.info(f"  {status} {record['task_name']} - {record['timestamp']}")
        if record.get("top_stocks"):
            stocks_info = ', '.join([f"{s['name']}({s['score']:.3f})" 
                                    for s in record['top_stocks'][:3]])
            logger.info(f"     前3名: {stocks_info}")


def start_scheduler(config_file: str, background: bool = False):
    """
    启动调度器
    
    Args:
        config_file: 配置文件路径
        background: 是否在后台运行
    """
    logger.info("=" * 60)
    logger.info("启动定时选股调度器")
    logger.info("=" * 60)
    
    scheduler = StockSelectionScheduler(config_file=config_file)
    
    # 显示配置的任务
    logger.info("\n配置的任务:")
    for task in scheduler.config["tasks"]:
        status = "✅ 启用" if task.get("enabled") else "❌ 禁用"
        logger.info(f"  {task['name']} - 每天 {task['schedule_time']} [{status}]")
        logger.info(f"    策略: {task['strategy']}, 数量: {task['top_n']}, 最低分: {task['min_score']}")
    
    logger.info("\n" + "=" * 60)
    logger.info("调度器启动中...")
    logger.info("按 Ctrl+C 停止")
    logger.info("=" * 60 + "\n")
    
    try:
        scheduler.start(blocking=not background)
        
        if background:
            logger.info("调度器已在后台运行")
            logger.info("使用 Ctrl+C 停止程序")
            # 保持主线程运行
            import time
            while True:
                time.sleep(60)
    except KeyboardInterrupt:
        logger.info("\n收到停止信号")
        scheduler.stop()
        logger.info("调度器已停止")


def show_tasks(config_file: str):
    """显示所有配置的任务"""
    scheduler = StockSelectionScheduler(config_file=config_file)
    
    logger.info("=" * 60)
    logger.info("配置的选股任务")
    logger.info("=" * 60 + "\n")
    
    for i, task in enumerate(scheduler.config["tasks"], 1):
        status = "✅ 启用" if task.get("enabled") else "❌ 禁用"
        logger.info(f"{i}. {task['name']} [{status}]")
        logger.info(f"   时间: 每天 {task['schedule_time']}")
        logger.info(f"   策略: {task['strategy']}")
        logger.info(f"   数量: 前{task['top_n']}只股票")
        logger.info(f"   最低分: {task['min_score']}")
        if task.get("description"):
            logger.info(f"   说明: {task['description']}")
        logger.info()


def show_history(config_file: str, limit: int = 10):
    """显示执行历史"""
    scheduler = StockSelectionScheduler(config_file=config_file)
    
    logger.info("=" * 60)
    logger.info(f"最近 {limit} 次执行历史")
    logger.info("=" * 60 + "\n")
    
    history = scheduler.get_execution_history(limit=limit)
    
    if not history:
        logger.info("暂无执行历史")
        return
    
    for i, record in enumerate(history, 1):
        status = "✅ 成功" if record["success"] else "❌ 失败"
        logger.info(f"{i}. {record['task_name']} - {record['timestamp']} [{status}]")
        
        if record["success"]:
            logger.info(f"   选出股票: {record['stock_count']}只")
            if record.get("top_stocks"):
                stocks = ', '.join([f"{s['name']}({s['score']:.3f})" 
                                   for s in record['top_stocks']])
                logger.info(f"   前几名: {stocks}")
        else:
            if record.get("error"):
                logger.info(f"   错误: {record['error']}")
        logger.info()


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='TradingAgents-CN 每日自动选股工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 立即执行所有任务
  python scripts/run_daily_selection.py --once
  
  # 立即执行指定任务
  python scripts/run_daily_selection.py --once --task "每日综合选股"
  
  # 启动定时调度器（前台运行）
  python scripts/run_daily_selection.py --start
  
  # 启动定时调度器（后台运行）
  python scripts/run_daily_selection.py --start --background
  
  # 查看配置的任务
  python scripts/run_daily_selection.py --show-tasks
  
  # 查看执行历史
  python scripts/run_daily_selection.py --show-history
  
  # 使用自定义配置文件
  python scripts/run_daily_selection.py --config my_config.json --once
        """
    )
    
    parser.add_argument(
        '--config', '-c',
        default='./config/stock_selection_config.json',
        help='配置文件路径 (默认: ./config/stock_selection_config.json)'
    )
    
    parser.add_argument(
        '--once', '-o',
        action='store_true',
        help='立即执行一次任务（不启动调度器）'
    )
    
    parser.add_argument(
        '--start', '-s',
        action='store_true',
        help='启动定时调度器'
    )
    
    parser.add_argument(
        '--task', '-t',
        help='指定要执行的任务名称（配合 --once 使用）'
    )
    
    parser.add_argument(
        '--background', '-b',
        action='store_true',
        help='在后台运行调度器'
    )
    
    parser.add_argument(
        '--show-tasks',
        action='store_true',
        help='显示所有配置的任务'
    )
    
    parser.add_argument(
        '--show-history',
        action='store_true',
        help='显示执行历史'
    )
    
    parser.add_argument(
        '--history-limit',
        type=int,
        default=10,
        help='显示历史记录的数量限制 (默认: 10)'
    )
    
    args = parser.parse_args()
    
    # 确保配置文件存在
    config_path = Path(args.config)
    if not config_path.exists():
        logger.error(f"配置文件不存在: {config_path}")
        logger.info("使用默认配置创建新文件...")
        config_path.parent.mkdir(parents=True, exist_ok=True)
        # 创建默认调度器会生成配置文件
        StockSelectionScheduler(config_file=str(config_path))
    
    # 根据参数执行相应操作
    if args.show_tasks:
        show_tasks(args.config)
    elif args.show_history:
        show_history(args.config, args.history_limit)
    elif args.once:
        run_once(args.config, args.task)
    elif args.start:
        start_scheduler(args.config, args.background)
    else:
        parser.print_help()
        logger.info("\n💡 提示: 使用 --once 或 --start 开始选股")


if __name__ == "__main__":
    main()
