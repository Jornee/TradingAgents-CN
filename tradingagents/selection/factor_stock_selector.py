#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
基于因子的股票选择器
支持多种技术指标和基本面因子进行股票筛选
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional, Callable
from datetime import datetime, timedelta
import logging
from pathlib import Path
import json

try:
    from tradingagents.dataflows.stock_data_service import get_stock_data_service
    from tradingagents.dataflows.tdx_utils import get_china_stock_data
    from tradingagents.dataflows.stockstats_utils import calculate_technical_indicators
except ImportError:
    get_stock_data_service = None
    get_china_stock_data = None
    calculate_technical_indicators = None

logger = logging.getLogger(__name__)


class FactorStockSelector:
    """
    基于因子的股票选择器
    支持技术指标、基本面、量价等多种因子
    """
    
    # 预定义因子策略
    PREDEFINED_STRATEGIES = {
        "技术强势": {
            "description": "选择技术指标强势的股票",
            "factors": ["rsi", "macd", "ma_trend"],
            "weights": {"rsi": 0.3, "macd": 0.4, "ma_trend": 0.3}
        },
        "价值投资": {
            "description": "选择低估值的股票",
            "factors": ["pe_ratio", "pb_ratio", "roe"],
            "weights": {"pe_ratio": 0.4, "pb_ratio": 0.3, "roe": 0.3}
        },
        "量价配合": {
            "description": "选择量价配合良好的股票",
            "factors": ["volume_ratio", "price_volume_correlation"],
            "weights": {"volume_ratio": 0.5, "price_volume_correlation": 0.5}
        },
        "动量策略": {
            "description": "选择近期动量强劲的股票",
            "factors": ["momentum_20d", "momentum_60d", "volatility"],
            "weights": {"momentum_20d": 0.4, "momentum_60d": 0.4, "volatility": 0.2}
        },
        "综合评分": {
            "description": "综合多个维度评分",
            "factors": ["rsi", "macd", "volume_ratio", "momentum_20d"],
            "weights": {"rsi": 0.25, "macd": 0.25, "volume_ratio": 0.25, "momentum_20d": 0.25}
        }
    }
    
    def __init__(self, output_dir: str = "./data/stock_selection"):
        """
        初始化选股器
        
        Args:
            output_dir: 选股结果输出目录
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.stock_service = get_stock_data_service() if get_stock_data_service else None
        
    def calculate_rsi_score(self, df: pd.DataFrame, period: int = 14) -> float:
        """
        计算RSI得分 (0-1之间，越高越好)
        RSI在30-70之间较理想，过高过低都不好
        """
        if 'rsi' not in df.columns or df.empty:
            return 0.5
        
        latest_rsi = df['rsi'].iloc[-1] if not pd.isna(df['rsi'].iloc[-1]) else 50
        
        # RSI在45-65之间得分最高
        if 45 <= latest_rsi <= 65:
            return 1.0
        elif 30 <= latest_rsi < 45:
            return 0.5 + (latest_rsi - 30) / 30
        elif 65 < latest_rsi <= 70:
            return 0.5 + (70 - latest_rsi) / 10
        elif latest_rsi < 30:
            return 0.3  # 超卖
        else:  # > 70
            return 0.3  # 超买
    
    def calculate_macd_score(self, df: pd.DataFrame) -> float:
        """
        计算MACD得分 (0-1之间，越高越好)
        MACD金叉且柱状图为正得分高
        """
        if 'macd' not in df.columns or 'macds' not in df.columns or df.empty:
            return 0.5
        
        macd = df['macd'].iloc[-1]
        signal = df['macds'].iloc[-1]
        
        if pd.isna(macd) or pd.isna(signal):
            return 0.5
        
        # MACD在信号线上方
        if macd > signal:
            diff = macd - signal
            # 差值越大，得分越高（但设置上限）
            score = min(1.0, 0.7 + diff * 10)
            return score
        else:
            return 0.3
    
    def calculate_ma_trend_score(self, df: pd.DataFrame) -> float:
        """
        计算均线趋势得分 (0-1之间，越高越好)
        多头排列得分高
        """
        required_cols = ['close', 'close_5_sma', 'close_10_sma', 'close_20_sma']
        if not all(col in df.columns for col in required_cols) or df.empty:
            return 0.5
        
        close = df['close'].iloc[-1]
        ma5 = df['close_5_sma'].iloc[-1]
        ma10 = df['close_10_sma'].iloc[-1]
        ma20 = df['close_20_sma'].iloc[-1]
        
        if any(pd.isna(x) for x in [close, ma5, ma10, ma20]):
            return 0.5
        
        # 检查多头排列：close > ma5 > ma10 > ma20
        if close > ma5 > ma10 > ma20:
            return 1.0
        elif close > ma5 > ma10:
            return 0.8
        elif close > ma5:
            return 0.6
        else:
            return 0.3
    
    def calculate_volume_ratio_score(self, df: pd.DataFrame) -> float:
        """
        计算量比得分 (0-1之间，越高越好)
        量比适中为佳
        """
        if 'volume' not in df.columns or len(df) < 5:
            return 0.5
        
        current_volume = df['volume'].iloc[-1]
        avg_volume_5d = df['volume'].iloc[-5:].mean()
        
        if avg_volume_5d == 0 or pd.isna(current_volume) or pd.isna(avg_volume_5d):
            return 0.5
        
        volume_ratio = current_volume / avg_volume_5d
        
        # 量比在1.5-3之间为理想
        if 1.5 <= volume_ratio <= 3:
            return 1.0
        elif 1 <= volume_ratio < 1.5:
            return 0.7
        elif 3 < volume_ratio <= 5:
            return 0.6
        else:
            return 0.4
    
    def calculate_momentum_score(self, df: pd.DataFrame, period: int = 20) -> float:
        """
        计算动量得分 (0-1之间，越高越好)
        近期涨幅适中为佳
        """
        if 'close' not in df.columns or len(df) < period:
            return 0.5
        
        current_price = df['close'].iloc[-1]
        past_price = df['close'].iloc[-period]
        
        if past_price == 0 or pd.isna(current_price) or pd.isna(past_price):
            return 0.5
        
        momentum = (current_price - past_price) / past_price * 100
        
        # 涨幅在5%-20%之间为理想
        if 5 <= momentum <= 20:
            return 1.0
        elif 0 <= momentum < 5:
            return 0.6
        elif 20 < momentum <= 30:
            return 0.7
        else:
            return 0.3
    
    def calculate_volatility_score(self, df: pd.DataFrame, period: int = 20) -> float:
        """
        计算波动率得分 (0-1之间，波动适中为佳)
        """
        if 'close' not in df.columns or len(df) < period:
            return 0.5
        
        returns = df['close'].pct_change().iloc[-period:]
        volatility = returns.std() * np.sqrt(252) * 100  # 年化波动率
        
        if pd.isna(volatility):
            return 0.5
        
        # 年化波动率在20%-40%之间较理想
        if 20 <= volatility <= 40:
            return 1.0
        elif 15 <= volatility < 20:
            return 0.8
        elif 40 < volatility <= 60:
            return 0.6
        else:
            return 0.4
    
    def calculate_factor_score(self, stock_code: str, factor_name: str, 
                              days: int = 60) -> float:
        """
        计算单个因子得分
        
        Args:
            stock_code: 股票代码
            factor_name: 因子名称
            days: 分析天数
            
        Returns:
            因子得分 (0-1之间)
        """
        try:
            # 获取股票数据
            end_date = datetime.now().strftime("%Y-%m-%d")
            start_date = (datetime.now() - timedelta(days=days+30)).strftime("%Y-%m-%d")
            
            # 使用现有的数据获取工具
            if get_china_stock_data:
                data_str = get_china_stock_data(stock_code, start_date, end_date)
                if "Error" in data_str or "错误" in data_str:
                    logger.warning(f"获取{stock_code}数据失败: {data_str[:100]}")
                    return 0.0
                
                # 解析数据为DataFrame
                lines = data_str.strip().split('\n')
                if len(lines) < 2:
                    return 0.0
                
                # 简单解析（实际应该更健壮）
                df = pd.DataFrame([line.split(',') for line in lines[1:]], 
                                columns=lines[0].split(','))
                
                # 计算技术指标
                if calculate_technical_indicators:
                    df = calculate_technical_indicators(df)
            else:
                logger.warning("数据获取工具不可用")
                return 0.0
            
            # 根据因子名称计算得分
            if factor_name == "rsi":
                return self.calculate_rsi_score(df)
            elif factor_name == "macd":
                return self.calculate_macd_score(df)
            elif factor_name == "ma_trend":
                return self.calculate_ma_trend_score(df)
            elif factor_name == "volume_ratio":
                return self.calculate_volume_ratio_score(df)
            elif factor_name == "momentum_20d":
                return self.calculate_momentum_score(df, 20)
            elif factor_name == "momentum_60d":
                return self.calculate_momentum_score(df, 60)
            elif factor_name == "volatility":
                return self.calculate_volatility_score(df)
            else:
                logger.warning(f"未知因子: {factor_name}")
                return 0.0
                
        except Exception as e:
            logger.error(f"计算{stock_code}的{factor_name}因子得分失败: {e}")
            return 0.0
    
    def select_stocks(self, 
                     stock_pool: List[str] = None,
                     strategy: str = "综合评分",
                     custom_factors: Dict[str, float] = None,
                     top_n: int = 10,
                     min_score: float = 0.6) -> List[Dict[str, Any]]:
        """
        根据因子策略选择股票
        
        Args:
            stock_pool: 股票池（股票代码列表），如果为None则使用所有A股
            strategy: 预定义策略名称
            custom_factors: 自定义因子及权重，格式：{"factor_name": weight}
            top_n: 返回前N只股票
            min_score: 最低得分要求
            
        Returns:
            选中的股票列表，每个元素包含股票代码、得分、各因子得分等信息
        """
        logger.info(f"开始选股，策略: {strategy}, 目标数量: {top_n}")
        
        # 确定使用的因子和权重
        if custom_factors:
            factors = custom_factors
            strategy_desc = "自定义策略"
        elif strategy in self.PREDEFINED_STRATEGIES:
            strategy_config = self.PREDEFINED_STRATEGIES[strategy]
            factors = strategy_config["weights"]
            strategy_desc = strategy_config["description"]
        else:
            logger.error(f"未知策略: {strategy}")
            return []
        
        # 获取股票池
        if stock_pool is None:
            stock_pool = self._get_default_stock_pool()
        
        logger.info(f"股票池大小: {len(stock_pool)}")
        
        # 计算每只股票的得分
        results = []
        for i, stock_code in enumerate(stock_pool):
            if i % 10 == 0:
                logger.info(f"处理进度: {i}/{len(stock_pool)}")
            
            try:
                # 获取股票基本信息
                stock_info = self._get_stock_info(stock_code)
                
                # 计算各因子得分
                factor_scores = {}
                for factor_name in factors.keys():
                    score = self.calculate_factor_score(stock_code, factor_name)
                    factor_scores[factor_name] = score
                
                # 计算加权总分
                total_score = sum(factor_scores[f] * factors[f] for f in factors)
                
                if total_score >= min_score:
                    results.append({
                        "stock_code": stock_code,
                        "stock_name": stock_info.get("name", "未知"),
                        "total_score": round(total_score, 3),
                        "factor_scores": factor_scores,
                        "market": stock_info.get("market", "未知")
                    })
            except Exception as e:
                logger.error(f"处理股票{stock_code}失败: {e}")
                continue
        
        # 按得分排序
        results.sort(key=lambda x: x["total_score"], reverse=True)
        
        # 返回前N只
        top_results = results[:top_n]
        
        logger.info(f"选股完成，共选出{len(top_results)}只股票")
        
        # 保存结果
        self._save_results(top_results, strategy, strategy_desc)
        
        return top_results
    
    def _get_default_stock_pool(self) -> List[str]:
        """
        获取默认股票池（A股主板和创业板）
        """
        logger.info("获取默认股票池...")
        
        stock_pool = []
        
        # 尝试从股票数据服务获取
        if self.stock_service:
            try:
                all_stocks = self.stock_service.get_stock_basic_info()
                if isinstance(all_stocks, list):
                    # 过滤：只保留主板、创业板、科创板
                    for stock in all_stocks:
                        code = stock.get('code', '')
                        if code.startswith(('60', '00', '30', '68')):
                            stock_pool.append(code)
                    logger.info(f"从数据服务获取到{len(stock_pool)}只股票")
                    return stock_pool[:100]  # 限制数量，避免处理太久
            except Exception as e:
                logger.warning(f"从数据服务获取股票池失败: {e}")
        
        # 降级方案：使用示例股票池
        logger.info("使用示例股票池")
        stock_pool = [
            "600519", "600036", "601318", "600887", "601166",  # 沪市主板
            "000001", "000002", "000858", "002594", "002475",  # 深市主板
            "300750", "300059", "300015", "300142", "300223",  # 创业板
            "688981", "688599", "688111", "688012", "688008"   # 科创板
        ]
        
        return stock_pool
    
    def _get_stock_info(self, stock_code: str) -> Dict[str, Any]:
        """获取股票基本信息"""
        if self.stock_service:
            try:
                info = self.stock_service.get_stock_basic_info(stock_code)
                if info and not isinstance(info, list):
                    return info
            except Exception as e:
                logger.warning(f"获取股票{stock_code}信息失败: {e}")
        
        # 降级返回
        return {
            "code": stock_code,
            "name": f"股票{stock_code}",
            "market": "未知"
        }
    
    def _save_results(self, results: List[Dict[str, Any]], 
                     strategy: str, strategy_desc: str):
        """保存选股结果"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 保存为JSON
        json_file = self.output_dir / f"selection_{strategy}_{timestamp}.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump({
                "strategy": strategy,
                "description": strategy_desc,
                "timestamp": timestamp,
                "total_count": len(results),
                "stocks": results
            }, f, ensure_ascii=False, indent=2)
        
        # 保存为CSV
        csv_file = self.output_dir / f"selection_{strategy}_{timestamp}.csv"
        df = pd.DataFrame(results)
        df.to_csv(csv_file, index=False, encoding='utf-8-sig')
        
        logger.info(f"选股结果已保存到: {json_file} 和 {csv_file}")
        
        # 保存最新结果（覆盖）
        latest_json = self.output_dir / f"selection_{strategy}_latest.json"
        latest_csv = self.output_dir / f"selection_{strategy}_latest.csv"
        
        with open(latest_json, 'w', encoding='utf-8') as f:
            json.dump({
                "strategy": strategy,
                "description": strategy_desc,
                "timestamp": timestamp,
                "total_count": len(results),
                "stocks": results
            }, f, ensure_ascii=False, indent=2)
        
        df.to_csv(latest_csv, index=False, encoding='utf-8-sig')
    
    def get_available_strategies(self) -> Dict[str, str]:
        """
        获取所有可用的预定义策略
        
        Returns:
            策略名称到描述的映射
        """
        return {name: config["description"] 
                for name, config in self.PREDEFINED_STRATEGIES.items()}
