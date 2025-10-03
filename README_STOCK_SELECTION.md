# 📊 每日自动选股功能

## 🎯 功能简介

TradingAgents-CN 新增了强大的每日自动选股功能，支持基于多种技术指标和因子进行智能选股，并可设置定时任务自动执行。

## ✨ 核心特性

- ✅ **5种预定义策略**: 综合评分、技术强势、价值投资、量价配合、动量策略
- ✅ **自定义因子**: 支持自定义因子组合和权重配置
- ✅ **定时任务**: 每日自动执行，无需人工干预
- ✅ **多种因子**: RSI, MACD, 均线, 量价, 动量等技术指标
- ✅ **结果保存**: 自动保存为JSON和CSV格式
- ✅ **执行历史**: 完整记录每次选股结果

## 🚀 快速开始

### 1. 运行演示

```bash
# 运行交互式演示
python examples/stock_selection_demo.py
```

### 2. 立即执行一次选股

```bash
# 执行所有启用的任务
python scripts/run_daily_selection.py --once

# 执行指定任务
python scripts/run_daily_selection.py --once --task "每日综合选股"
```

### 3. 启动定时调度器

```bash
# 前台运行（按Ctrl+C停止）
python scripts/run_daily_selection.py --start

# 后台运行
python scripts/run_daily_selection.py --start --background
```

## 📋 预定义策略

| 策略名称 | 适用场景 | 主要因子 |
|---------|---------|---------|
| **综合评分** | 日常选股 | RSI + MACD + 量比 + 动量 |
| **技术强势** | 短线交易 | RSI + MACD + 均线趋势 |
| **价值投资** | 长线投资 | PE + PB + ROE |
| **量价配合** | 趋势跟踪 | 量比 + 量价相关性 |
| **动量策略** | 动量交易 | 20日动量 + 60日动量 |

## 💻 代码示例

### 基本用法

```python
from tradingagents.selection import FactorStockSelector

# 创建选股器
selector = FactorStockSelector()

# 使用预定义策略
results = selector.select_stocks(
    strategy="综合评分",
    top_n=10,
    min_score=0.6
)

# 查看结果
for stock in results:
    print(f"{stock['stock_name']}: {stock['total_score']:.3f}")
```

### 自定义因子

```python
# 定义自定义因子和权重
custom_factors = {
    "rsi": 0.3,           # RSI占30%
    "macd": 0.4,          # MACD占40%
    "momentum_20d": 0.3   # 20日动量占30%
}

results = selector.select_stocks(
    custom_factors=custom_factors,
    top_n=10
)
```

### 定时任务

```python
from tradingagents.selection import StockSelectionScheduler

# 创建调度器
scheduler = StockSelectionScheduler(
    config_file="./config/stock_selection_config.json"
)

# 添加任务
scheduler.add_task(
    name="每日动量选股",
    strategy="动量策略",
    schedule_time="09:00",
    top_n=10,
    min_score=0.65
)

# 启动
scheduler.start()
```

## ⚙️ 配置文件

配置文件位于 `config/stock_selection_config.json`:

```json
{
  "tasks": [
    {
      "name": "每日综合选股",
      "strategy": "综合评分",
      "schedule_time": "09:00",
      "top_n": 10,
      "min_score": 0.6,
      "enabled": true
    }
  ],
  "timezone": "Asia/Shanghai",
  "max_retries": 3
}
```

## 📊 结果输出

选股结果保存在 `./data/stock_selection/` 目录：

- `selection_综合评分_20251003_090000.json` - 完整结果
- `selection_综合评分_20251003_090000.csv` - CSV格式
- `selection_综合评分_latest.json` - 最新结果
- `execution_history.json` - 执行历史

### 结果格式

```json
{
  "strategy": "综合评分",
  "timestamp": "20251003_090000",
  "total_count": 10,
  "stocks": [
    {
      "stock_code": "600519",
      "stock_name": "贵州茅台",
      "total_score": 0.85,
      "factor_scores": {
        "rsi": 0.9,
        "macd": 0.8,
        "volume_ratio": 0.85,
        "momentum_20d": 0.85
      },
      "market": "上海"
    }
  ]
}
```

## 📖 命令行工具

```bash
# 查看帮助
python scripts/run_daily_selection.py --help

# 查看配置的任务
python scripts/run_daily_selection.py --show-tasks

# 查看执行历史
python scripts/run_daily_selection.py --show-history

# 使用自定义配置文件
python scripts/run_daily_selection.py --config my_config.json --once
```

## 🔧 支持的因子

### 技术指标
- **RSI**: 相对强弱指标
- **MACD**: 指数平滑异同移动平均线
- **MA Trend**: 均线趋势（多头/空头排列）

### 量价指标
- **Volume Ratio**: 量比
- **Price-Volume Correlation**: 量价相关性

### 动量指标
- **20日动量**: 近20日涨跌幅
- **60日动量**: 近60日涨跌幅
- **波动率**: 股价波动程度

### 基本面（规划中）
- **PE Ratio**: 市盈率
- **PB Ratio**: 市净率
- **ROE**: 净资产收益率

## 🎯 使用场景

### 场景1: 每日开盘前选股

```bash
# 配置每天9:00自动选股
# 在config/stock_selection_config.json中设置
{
  "tasks": [{
    "schedule_time": "09:00",
    "strategy": "综合评分"
  }]
}

# 启动调度器
python scripts/run_daily_selection.py --start --background
```

### 场景2: 周末复盘选股

```python
from tradingagents.selection import FactorStockSelector

selector = FactorStockSelector()

# 使用多个策略
strategies = ["综合评分", "技术强势", "动量策略"]

for strategy in strategies:
    print(f"\n{'='*50}")
    print(f"策略: {strategy}")
    print('='*50)
    
    results = selector.select_stocks(
        strategy=strategy,
        top_n=10
    )
    
    for stock in results[:5]:
        print(f"{stock['stock_name']}: {stock['total_score']:.3f}")
```

### 场景3: 自定义选股逻辑

```python
# 趋势+价值组合策略
custom_factors = {
    "ma_trend": 0.3,      # 均线趋势
    "momentum_20d": 0.3,  # 短期动量
    "pe_ratio": 0.2,      # 估值
    "volume_ratio": 0.2   # 量能
}

results = selector.select_stocks(
    custom_factors=custom_factors,
    stock_pool=my_watch_list,  # 自选股池
    top_n=5,
    min_score=0.7
)
```

## 📚 详细文档

完整文档请参考: [docs/features/daily-stock-selection.md](docs/features/daily-stock-selection.md)

包含以下内容:
- 详细的策略说明
- 因子评分逻辑
- API完整参考
- 最佳实践
- 常见问题解答

## 🔄 工作流程

```
1. 获取股票池
   ↓
2. 对每只股票计算因子得分
   ↓
3. 根据权重计算总分
   ↓
4. 筛选并排序
   ↓
5. 返回Top N股票
   ↓
6. 保存结果（JSON + CSV）
   ↓
7. 记录执行历史
```

## ⚠️ 注意事项

1. **数据依赖**: 需要有效的数据源（通达信API、Tushare等）
2. **执行时间**: 建议在交易时间外执行，避免数据获取延迟
3. **结果验证**: 选股结果仅供参考，需结合其他分析
4. **风险控制**: 务必设置止损止盈，分散投资

## 🛠️ 故障排除

### 问题1: 无法获取股票数据

**解决方案**:
- 检查网络连接
- 确认API配置正确
- 查看MongoDB/Redis状态

### 问题2: 选股结果为空

**解决方案**:
- 降低 `min_score` 要求
- 扩大股票池范围
- 检查数据时间范围

### 问题3: 调度器未按时执行

**解决方案**:
- 确认系统时间正确
- 检查时区配置
- 查看日志文件

## 📞 反馈与支持

- **GitHub Issues**: [提交问题](https://github.com/hsliuping/TradingAgents-CN/issues)
- **文档**: [完整文档](docs/features/daily-stock-selection.md)
- **示例**: [examples/stock_selection_demo.py](examples/stock_selection_demo.py)

## 🎉 开始使用

```bash
# 1. 运行演示了解功能
python examples/stock_selection_demo.py

# 2. 执行一次选股试试
python scripts/run_daily_selection.py --once

# 3. 配置定时任务
# 编辑 config/stock_selection_config.json

# 4. 启动调度器
python scripts/run_daily_selection.py --start --background
```

---

**祝您选股顺利，投资成功！** 📈
