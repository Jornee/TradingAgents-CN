#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票选择功能测试

测试选股器和调度器的基本功能
"""

import unittest
import sys
import os
from pathlib import Path
import tempfile
import shutil

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from tradingagents.selection import FactorStockSelector, StockSelectionScheduler


class TestFactorStockSelector(unittest.TestCase):
    """测试因子选股器"""
    
    def setUp(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        self.selector = FactorStockSelector(output_dir=self.temp_dir)
    
    def tearDown(self):
        """测试后清理"""
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_initialization(self):
        """测试初始化"""
        self.assertIsNotNone(self.selector)
        self.assertTrue(Path(self.temp_dir).exists())
    
    def test_get_available_strategies(self):
        """测试获取可用策略"""
        strategies = self.selector.get_available_strategies()
        self.assertIsInstance(strategies, dict)
        self.assertIn("综合评分", strategies)
        self.assertIn("技术强势", strategies)
        self.assertGreater(len(strategies), 0)
    
    def test_calculate_rsi_score(self):
        """测试RSI得分计算"""
        import pandas as pd
        
        # 创建测试数据
        df = pd.DataFrame({
            'rsi': [50, 55, 60, 58, 52]
        })
        
        score = self.selector.calculate_rsi_score(df)
        self.assertIsInstance(score, float)
        self.assertGreaterEqual(score, 0.0)
        self.assertLessEqual(score, 1.0)
    
    def test_calculate_macd_score(self):
        """测试MACD得分计算"""
        import pandas as pd
        
        df = pd.DataFrame({
            'macd': [0.5, 0.6, 0.7, 0.8, 0.9],
            'macds': [0.4, 0.5, 0.6, 0.7, 0.8]
        })
        
        score = self.selector.calculate_macd_score(df)
        self.assertIsInstance(score, float)
        self.assertGreaterEqual(score, 0.0)
        self.assertLessEqual(score, 1.0)
    
    def test_select_stocks_with_small_pool(self):
        """测试小股票池选股"""
        # 使用少量股票测试
        small_pool = ["600519", "600036"]
        
        try:
            results = self.selector.select_stocks(
                stock_pool=small_pool,
                strategy="综合评分",
                top_n=2,
                min_score=0.0  # 降低要求以确保有结果
            )
            
            self.assertIsInstance(results, list)
            # 结果可能为空（如果数据获取失败），但不应该报错
            
        except Exception as e:
            # 如果数据源不可用，测试应该优雅地失败
            self.skipTest(f"数据源不可用: {e}")


class TestStockSelectionScheduler(unittest.TestCase):
    """测试调度器"""
    
    def setUp(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        self.config_file = os.path.join(self.temp_dir, "test_config.json")
        self.scheduler = StockSelectionScheduler(config_file=self.config_file)
    
    def tearDown(self):
        """测试后清理"""
        if hasattr(self, 'scheduler') and self.scheduler.is_running:
            self.scheduler.stop()
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_initialization(self):
        """测试初始化"""
        self.assertIsNotNone(self.scheduler)
        self.assertIsNotNone(self.scheduler.config)
        self.assertIn("tasks", self.scheduler.config)
    
    def test_config_save_and_load(self):
        """测试配置保存和加载"""
        # 确保配置文件已创建
        self.assertTrue(Path(self.config_file).exists())
        
        # 重新加载
        scheduler2 = StockSelectionScheduler(config_file=self.config_file)
        self.assertEqual(
            self.scheduler.config["timezone"],
            scheduler2.config["timezone"]
        )
    
    def test_add_task(self):
        """测试添加任务"""
        initial_count = len(self.scheduler.config["tasks"])
        
        self.scheduler.add_task(
            name="测试任务",
            strategy="综合评分",
            schedule_time="10:00",
            top_n=5
        )
        
        self.assertEqual(
            len(self.scheduler.config["tasks"]),
            initial_count + 1
        )
        
        # 验证任务内容
        new_task = self.scheduler.config["tasks"][-1]
        self.assertEqual(new_task["name"], "测试任务")
        self.assertEqual(new_task["strategy"], "综合评分")
        self.assertEqual(new_task["schedule_time"], "10:00")
    
    def test_enable_disable_task(self):
        """测试启用/禁用任务"""
        task_name = "测试任务"
        
        self.scheduler.add_task(
            name=task_name,
            strategy="综合评分",
            schedule_time="10:00",
            enabled=True
        )
        
        # 禁用
        self.scheduler.disable_task(task_name)
        task = next(t for t in self.scheduler.config["tasks"] if t["name"] == task_name)
        self.assertFalse(task["enabled"])
        
        # 启用
        self.scheduler.enable_task(task_name)
        task = next(t for t in self.scheduler.config["tasks"] if t["name"] == task_name)
        self.assertTrue(task["enabled"])
    
    def test_remove_task(self):
        """测试移除任务"""
        task_name = "临时任务"
        
        self.scheduler.add_task(
            name=task_name,
            strategy="综合评分",
            schedule_time="10:00"
        )
        
        initial_count = len(self.scheduler.config["tasks"])
        
        self.scheduler.remove_task(task_name)
        
        self.assertEqual(
            len(self.scheduler.config["tasks"]),
            initial_count - 1
        )
        
        # 确认任务已移除
        task_exists = any(t["name"] == task_name for t in self.scheduler.config["tasks"])
        self.assertFalse(task_exists)


class TestIntegration(unittest.TestCase):
    """集成测试"""
    
    def setUp(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
    
    def tearDown(self):
        """测试后清理"""
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_end_to_end_selection(self):
        """端到端测试：从创建到执行"""
        selector = FactorStockSelector(output_dir=self.temp_dir)
        
        # 使用示例股票池
        test_pool = ["600519"]  # 只测试一只股票
        
        try:
            results = selector.select_stocks(
                stock_pool=test_pool,
                strategy="综合评分",
                top_n=1,
                min_score=0.0
            )
            
            # 验证结果结构
            if results:
                self.assertIsInstance(results, list)
                self.assertIn("stock_code", results[0])
                self.assertIn("total_score", results[0])
                self.assertIn("factor_scores", results[0])
            
            # 验证文件已创建
            json_files = list(Path(self.temp_dir).glob("*.json"))
            # 至少应该有latest文件
            
        except Exception as e:
            self.skipTest(f"数据源不可用: {e}")


def run_tests():
    """运行所有测试"""
    # 创建测试套件
    suite = unittest.TestLoader().loadTestsFromModule(sys.modules[__name__])
    
    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # 返回结果
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
