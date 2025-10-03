#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
定时任务调度器
支持每日定时执行选股任务
"""

import schedule
import time
import logging
from datetime import datetime, time as dt_time
from typing import Callable, Dict, Any, List, Optional
from pathlib import Path
import json
import threading

from .factor_stock_selector import FactorStockSelector

logger = logging.getLogger(__name__)


class StockSelectionScheduler:
    """
    股票选择定时调度器
    支持每日定时执行选股任务
    """
    
    def __init__(self, 
                 selector: FactorStockSelector = None,
                 config_file: str = None):
        """
        初始化调度器
        
        Args:
            selector: 股票选择器实例
            config_file: 配置文件路径
        """
        self.selector = selector or FactorStockSelector()
        self.config_file = config_file
        self.config = self._load_config()
        self.is_running = False
        self.scheduler_thread = None
        
    def _load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        if self.config_file and Path(self.config_file).exists():
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"加载配置文件失败: {e}")
        
        # 默认配置
        return {
            "tasks": [
                {
                    "name": "每日综合选股",
                    "strategy": "综合评分",
                    "schedule_time": "09:00",
                    "top_n": 10,
                    "min_score": 0.6,
                    "enabled": True
                }
            ],
            "timezone": "Asia/Shanghai",
            "max_retries": 3,
            "retry_interval": 300  # 5分钟
        }
    
    def _save_config(self):
        """保存配置文件"""
        if self.config_file:
            try:
                config_path = Path(self.config_file)
                config_path.parent.mkdir(parents=True, exist_ok=True)
                
                with open(config_path, 'w', encoding='utf-8') as f:
                    json.dump(self.config, f, ensure_ascii=False, indent=2)
                logger.info(f"配置已保存到: {config_path}")
            except Exception as e:
                logger.error(f"保存配置文件失败: {e}")
    
    def add_task(self,
                 name: str,
                 strategy: str,
                 schedule_time: str,
                 top_n: int = 10,
                 min_score: float = 0.6,
                 stock_pool: List[str] = None,
                 custom_factors: Dict[str, float] = None,
                 enabled: bool = True,
                 callback: Callable = None):
        """
        添加定时任务
        
        Args:
            name: 任务名称
            strategy: 选股策略
            schedule_time: 执行时间 (格式: "HH:MM")
            top_n: 选择股票数量
            min_score: 最低得分
            stock_pool: 股票池
            custom_factors: 自定义因子
            enabled: 是否启用
            callback: 任务完成后的回调函数
        """
        task = {
            "name": name,
            "strategy": strategy,
            "schedule_time": schedule_time,
            "top_n": top_n,
            "min_score": min_score,
            "enabled": enabled
        }
        
        if stock_pool:
            task["stock_pool"] = stock_pool
        if custom_factors:
            task["custom_factors"] = custom_factors
        if callback:
            task["callback"] = callback
        
        self.config["tasks"].append(task)
        self._save_config()
        
        logger.info(f"已添加任务: {name}")
        
        # 如果调度器正在运行，立即注册这个任务
        if self.is_running:
            self._schedule_task(task)
    
    def remove_task(self, task_name: str):
        """
        移除定时任务
        
        Args:
            task_name: 任务名称
        """
        self.config["tasks"] = [
            task for task in self.config["tasks"]
            if task["name"] != task_name
        ]
        self._save_config()
        logger.info(f"已移除任务: {task_name}")
    
    def enable_task(self, task_name: str):
        """启用任务"""
        for task in self.config["tasks"]:
            if task["name"] == task_name:
                task["enabled"] = True
                self._save_config()
                logger.info(f"已启用任务: {task_name}")
                return
        logger.warning(f"未找到任务: {task_name}")
    
    def disable_task(self, task_name: str):
        """禁用任务"""
        for task in self.config["tasks"]:
            if task["name"] == task_name:
                task["enabled"] = False
                self._save_config()
                logger.info(f"已禁用任务: {task_name}")
                return
        logger.warning(f"未找到任务: {task_name}")
    
    def _schedule_task(self, task: Dict[str, Any]):
        """注册单个任务到调度器"""
        if not task.get("enabled", True):
            logger.info(f"任务 {task['name']} 已禁用，跳过")
            return
        
        schedule_time = task["schedule_time"]
        
        def job():
            self._execute_task(task)
        
        schedule.every().day.at(schedule_time).do(job)
        logger.info(f"已注册任务: {task['name']} - 每天 {schedule_time} 执行")
    
    def _execute_task(self, task: Dict[str, Any]):
        """
        执行单个选股任务
        
        Args:
            task: 任务配置
        """
        task_name = task["name"]
        logger.info(f"开始执行任务: {task_name}")
        
        retry_count = 0
        max_retries = self.config.get("max_retries", 3)
        retry_interval = self.config.get("retry_interval", 300)
        
        while retry_count < max_retries:
            try:
                # 执行选股
                results = self.selector.select_stocks(
                    stock_pool=task.get("stock_pool"),
                    strategy=task["strategy"],
                    custom_factors=task.get("custom_factors"),
                    top_n=task.get("top_n", 10),
                    min_score=task.get("min_score", 0.6)
                )
                
                logger.info(f"任务 {task_name} 执行成功，选出 {len(results)} 只股票")
                
                # 执行回调
                callback = task.get("callback")
                if callback and callable(callback):
                    try:
                        callback(results, task)
                    except Exception as e:
                        logger.error(f"执行回调函数失败: {e}")
                
                # 记录执行历史
                self._save_execution_history(task_name, results, success=True)
                
                break  # 成功后退出重试循环
                
            except Exception as e:
                retry_count += 1
                logger.error(f"任务 {task_name} 执行失败 (第{retry_count}次): {e}")
                
                if retry_count < max_retries:
                    logger.info(f"将在 {retry_interval} 秒后重试...")
                    time.sleep(retry_interval)
                else:
                    logger.error(f"任务 {task_name} 达到最大重试次数，放弃执行")
                    self._save_execution_history(task_name, [], success=False, error=str(e))
    
    def _save_execution_history(self, 
                                task_name: str, 
                                results: List[Dict[str, Any]],
                                success: bool = True,
                                error: str = None):
        """保存执行历史"""
        history_file = self.selector.output_dir / "execution_history.json"
        
        # 读取现有历史
        history = []
        if history_file.exists():
            try:
                with open(history_file, 'r', encoding='utf-8') as f:
                    history = json.load(f)
            except:
                history = []
        
        # 添加新记录
        record = {
            "task_name": task_name,
            "timestamp": datetime.now().isoformat(),
            "success": success,
            "stock_count": len(results) if success else 0
        }
        
        if error:
            record["error"] = error
        
        if success and results:
            record["top_stocks"] = [
                {"code": r["stock_code"], "name": r["stock_name"], "score": r["total_score"]}
                for r in results[:5]  # 只保存前5只
            ]
        
        history.append(record)
        
        # 只保留最近100条记录
        history = history[-100:]
        
        # 保存
        try:
            with open(history_file, 'w', encoding='utf-8') as f:
                json.dump(history, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存执行历史失败: {e}")
    
    def run_once(self, task_name: str = None):
        """
        立即执行一次任务（不等待定时）
        
        Args:
            task_name: 任务名称，如果为None则执行所有启用的任务
        """
        if task_name:
            # 执行指定任务
            for task in self.config["tasks"]:
                if task["name"] == task_name:
                    if task.get("enabled", True):
                        self._execute_task(task)
                    else:
                        logger.warning(f"任务 {task_name} 已禁用")
                    return
            logger.error(f"未找到任务: {task_name}")
        else:
            # 执行所有启用的任务
            for task in self.config["tasks"]:
                if task.get("enabled", True):
                    self._execute_task(task)
    
    def start(self, blocking: bool = True):
        """
        启动调度器
        
        Args:
            blocking: 是否阻塞主线程
        """
        if self.is_running:
            logger.warning("调度器已在运行")
            return
        
        logger.info("启动股票选择调度器...")
        
        # 清空现有调度
        schedule.clear()
        
        # 注册所有任务
        for task in self.config["tasks"]:
            self._schedule_task(task)
        
        self.is_running = True
        
        if blocking:
            # 阻塞模式：在当前线程运行
            self._run_scheduler()
        else:
            # 非阻塞模式：在新线程运行
            self.scheduler_thread = threading.Thread(
                target=self._run_scheduler,
                daemon=True
            )
            self.scheduler_thread.start()
            logger.info("调度器已在后台线程启动")
    
    def _run_scheduler(self):
        """运行调度器主循环"""
        logger.info("调度器主循环启动")
        
        try:
            while self.is_running:
                schedule.run_pending()
                time.sleep(60)  # 每分钟检查一次
        except KeyboardInterrupt:
            logger.info("收到中断信号，停止调度器")
            self.is_running = False
        except Exception as e:
            logger.error(f"调度器运行异常: {e}")
            self.is_running = False
    
    def stop(self):
        """停止调度器"""
        logger.info("停止调度器...")
        self.is_running = False
        
        if self.scheduler_thread and self.scheduler_thread.is_alive():
            self.scheduler_thread.join(timeout=5)
        
        schedule.clear()
        logger.info("调度器已停止")
    
    def get_next_run_times(self) -> List[Dict[str, str]]:
        """
        获取所有任务的下次执行时间
        
        Returns:
            任务名称和下次执行时间的列表
        """
        result = []
        for job in schedule.jobs:
            # schedule库的job对象包含下次运行时间
            next_run = job.next_run
            if next_run:
                result.append({
                    "job": str(job),
                    "next_run": next_run.strftime("%Y-%m-%d %H:%M:%S")
                })
        return result
    
    def get_execution_history(self, task_name: str = None, limit: int = 10) -> List[Dict[str, Any]]:
        """
        获取执行历史
        
        Args:
            task_name: 任务名称，如果为None则返回所有任务的历史
            limit: 返回记录数量限制
            
        Returns:
            执行历史记录列表
        """
        history_file = self.selector.output_dir / "execution_history.json"
        
        if not history_file.exists():
            return []
        
        try:
            with open(history_file, 'r', encoding='utf-8') as f:
                history = json.load(f)
            
            if task_name:
                history = [h for h in history if h["task_name"] == task_name]
            
            return history[-limit:]
        except Exception as e:
            logger.error(f"读取执行历史失败: {e}")
            return []
