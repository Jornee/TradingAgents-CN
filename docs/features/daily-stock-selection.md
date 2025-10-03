# 每日自动选股功能文档

## 📋 目录

- [功能概述](#功能概述)
- [核心特性](#核心特性)
- [快速开始](#快速开始)
- [选股策略](#选股策略)
- [使用指南](#使用指南)
- [配置说明](#配置说明)
- [API参考](#api参考)
- [最佳实践](#最佳实践)
- [常见问题](#常见问题)

## 功能概述

每日自动选股功能允许您基于多种技术指标和基本面因子，自动筛选出符合特定条件的股票。系统支持：

- ✅ 多种预定义选股策略
- ✅ 自定义因子和权重
- ✅ 定时自动执行
- ✅ 结果自动保存
- ✅ 执行历史追踪

## 核心特性

### 🎯 预定义策略

系统内置5种专业选股策略：

| 策略名称 | 描述 | 主要因子 | 适用场景 |
|---------|------|---------|---------|
| **综合评分** | 多维度综合评估 | RSI, MACD, 量比, 动量 | 日常选股 |
| **技术强势** | 技术指标强势 | RSI, MACD, 均线趋势 | 短线交易 |
| **价值投资** | 低估值股票 | PE, PB, ROE | 长线投资 |
| **量价配合** | 量价关系良好 | 量比, 量价相关性 | 趋势跟踪 |
| **动量策略** | 近期动量强劲 | 20日动量, 60日动量 | 动量交易 |

### 📊 支持的因子

#### 技术指标类
- **RSI** (相对强弱指标): 评估超买超卖状态
- **MACD** (指数平滑异同移动平均线): 判断趋势和买卖点
- **均线趋势**: 多头/空头排列判断

#### 量价类
- **量比**: 当前成交量与历史平均的比值
- **量价相关性**: 价格和成交量的协同性

#### 动量类
- **20日动量**: 近20个交易日的涨跌幅
- **60日动量**: 近60个交易日的涨跌幅
- **波动率**: 股价波动程度

#### 基本面类（规划中）
- **PE比率**: 市盈率
- **PB比率**: 市净率
- **ROE**: 净资产收益率

## 快速开始

### 1. 基本用法

```python
from tradingagents.selection import FactorStockSelector

# 创建选股器
selector = FactorStockSelector()

# 使用预定义策略选股
results = selector.select_stocks(
    strategy="综合评分",
    top_n=10,
    min_score=0.6
)

# 查看结果
for stock in results:
    print(f"{stock['stock_name']}: {stock['total_score']:.3f}")
```

### 2. 自定义因子

```python
# 定义自定义因子和权重
custom_factors = {
    "rsi": 0.3,
    "macd": 0.4,
    "momentum_20d": 0.3
}

results = selector.select_stocks(
    custom_factors=custom_factors,
    top_n=10
)
```

### 3. 定时任务

```python
from tradingagents.selection import StockSelectionScheduler

# 创建调度器
scheduler = StockSelectionScheduler(
    config_file="./config/stock_selection_config.json"
)

# 添加定时任务
scheduler.add_task(
    name="每日综合选股",
    strategy="综合评分",
    schedule_time="09:00",
    top_n=10
)

# 启动调度器
scheduler.start()
```

## 选股策略

### 综合评分策略

**适用场景**: 日常选股，平衡多个维度

**因子权重**:
```python
{
    "rsi": 0.25,          # RSI指标
    "macd": 0.25,         # MACD指标
    "volume_ratio": 0.25, # 量比
    "momentum_20d": 0.25  # 20日动量
}
```

**评分标准**:
- RSI在45-65之间得分最高
- MACD金叉且强势得分高
- 量比在1.5-3之间为理想
- 20日涨幅5%-20%为理想区间

### 技术强势策略

**适用场景**: 短线交易，追踪技术强势股

**因子权重**:
```python
{
    "rsi": 0.3,        # RSI指标
    "macd": 0.4,       # MACD指标
    "ma_trend": 0.3    # 均线趋势
}
```

**特点**:
- 重视MACD指标（40%权重）
- 要求多头排列（均线趋势）
- 适合短期操作

### 价值投资策略

**适用场景**: 长线投资，寻找价值洼地

**因子权重**:
```python
{
    "pe_ratio": 0.4,   # 市盈率
    "pb_ratio": 0.3,   # 市净率
    "roe": 0.3         # 净资产收益率
}
```

**特点**:
- 重视估值指标
- 适合长期持有
- 注重基本面质量

### 动量策略

**适用场景**: 趋势跟踪，捕捉强势股

**因子权重**:
```python
{
    "momentum_20d": 0.4,  # 20日动量
    "momentum_60d": 0.4,  # 60日动量
    "volatility": 0.2     # 波动率
}
```

**特点**:
- 关注中短期涨幅
- 结合波动率控制风险
- 适合趋势明显时使用

## 使用指南

### 命令行工具

系统提供了完整的命令行工具：

```bash
# 立即执行一次选股
python scripts/run_daily_selection.py --once

# 执行指定任务
python scripts/run_daily_selection.py --once --task "每日综合选股"

# 启动定时调度器
python scripts/run_daily_selection.py --start

# 后台运行
python scripts/run_daily_selection.py --start --background

# 查看配置的任务
python scripts/run_daily_selection.py --show-tasks

# 查看执行历史
python scripts/run_daily_selection.py --show-history
```

### Web界面集成（规划中）

未来版本将在Web界面中提供：
- 可视化选股配置
- 实时选股结果展示
- 历史记录查询
- 策略回测功能

## 配置说明

### 配置文件结构

配置文件位于 `config/stock_selection_config.json`：

```json
{
  "tasks": [
    {
      "name": "每日综合选股",
      "description": "每天早上9点执行综合评分选股",
      "strategy": "综合评分",
      "schedule_time": "09:00",
      "top_n": 10,
      "min_score": 0.6,
      "enabled": true
    }
  ],
  "timezone": "Asia/Shanghai",
  "max_retries": 3,
  "retry_interval": 300,
  "stock_pool": {
    "type": "default",
    "custom_codes": [],
    "exclude_codes": [],
    "market_filters": ["沪市主板", "深市主板", "创业板", "科创板"]
  }
}
```

### 配置参数说明

#### 任务配置

| 参数 | 类型 | 说明 | 示例 |
|-----|------|------|------|
| name | string | 任务名称 | "每日综合选股" |
| strategy | string | 选股策略 | "综合评分" |
| schedule_time | string | 执行时间 (HH:MM) | "09:00" |
| top_n | int | 选择股票数量 | 10 |
| min_score | float | 最低得分要求 | 0.6 |
| enabled | bool | 是否启用 | true |

#### 全局配置

| 参数 | 类型 | 说明 | 默认值 |
|-----|------|------|--------|
| timezone | string | 时区 | "Asia/Shanghai" |
| max_retries | int | 最大重试次数 | 3 |
| retry_interval | int | 重试间隔(秒) | 300 |

#### 股票池配置

| 参数 | 类型 | 说明 |
|-----|------|------|
| type | string | 股票池类型 ("default"/"custom") |
| custom_codes | array | 自定义股票代码列表 |
| exclude_codes | array | 排除的股票代码 |
| market_filters | array | 市场过滤器 |

## API参考

### FactorStockSelector

#### 初始化

```python
selector = FactorStockSelector(output_dir="./data/stock_selection")
```

**参数**:
- `output_dir` (str): 选股结果输出目录

#### select_stocks()

```python
results = selector.select_stocks(
    stock_pool=None,
    strategy="综合评分",
    custom_factors=None,
    top_n=10,
    min_score=0.6
)
```

**参数**:
- `stock_pool` (List[str], optional): 股票池，None表示全市场
- `strategy` (str): 预定义策略名称
- `custom_factors` (Dict[str, float], optional): 自定义因子和权重
- `top_n` (int): 返回股票数量
- `min_score` (float): 最低得分要求

**返回**: List[Dict[str, Any]]
```python
[
    {
        "stock_code": "600519",
        "stock_name": "贵州茅台",
        "total_score": 0.85,
        "factor_scores": {
            "rsi": 0.9,
            "macd": 0.8,
            ...
        },
        "market": "上海"
    },
    ...
]
```

#### get_available_strategies()

```python
strategies = selector.get_available_strategies()
```

**返回**: Dict[str, str] - 策略名称到描述的映射

### StockSelectionScheduler

#### 初始化

```python
scheduler = StockSelectionScheduler(
    selector=None,
    config_file="./config/stock_selection_config.json"
)
```

#### add_task()

```python
scheduler.add_task(
    name="我的策略",
    strategy="综合评分",
    schedule_time="09:00",
    top_n=10,
    min_score=0.6,
    enabled=True
)
```

#### start()

```python
scheduler.start(blocking=True)
```

**参数**:
- `blocking` (bool): 是否阻塞主线程

#### run_once()

```python
scheduler.run_once(task_name=None)
```

**参数**:
- `task_name` (str, optional): 任务名称，None表示执行所有任务

## 最佳实践

### 1. 选股时机

**推荐时间**:
- **09:00**: 开盘前选股，制定当日策略
- **14:30**: 尾盘前选股，准备第二天操作
- **21:00**: 晚间复盘选股

### 2. 因子权重调整

**原则**:
- 根据市场环境调整权重
- 牛市增加动量因子权重
- 震荡市增加技术指标权重
- 熊市增加价值因子权重

**示例**:
```python
# 牛市配置
bull_market_factors = {
    "momentum_20d": 0.4,
    "momentum_60d": 0.3,
    "macd": 0.3
}

# 震荡市配置
range_market_factors = {
    "rsi": 0.35,
    "macd": 0.35,
    "volume_ratio": 0.3
}
```

### 3. 结果验证

**建议步骤**:
1. 查看选出股票的基本面
2. 检查技术形态
3. 了解行业和市场环境
4. 制定具体交易计划

### 4. 风险控制

**注意事项**:
- 选股结果仅供参考，需结合其他分析
- 设置合理的止损止盈
- 分散投资，不要集中持仓
- 定期复盘和调整策略

## 常见问题

### Q1: 选股结果保存在哪里？

**A**: 结果保存在 `./data/stock_selection/` 目录下，包括：
- `selection_<策略>_<时间戳>.json` - 完整结果（JSON格式）
- `selection_<策略>_<时间戳>.csv` - 结果表格（CSV格式）
- `selection_<策略>_latest.json` - 最新结果
- `execution_history.json` - 执行历史记录

### Q2: 如何自定义股票池？

**A**: 两种方式：

**方式1 - 代码指定**:
```python
my_pool = ["600519", "600036", "000001"]
results = selector.select_stocks(stock_pool=my_pool, ...)
```

**方式2 - 配置文件**:
```json
{
  "stock_pool": {
    "type": "custom",
    "custom_codes": ["600519", "600036", "000001"]
  }
}
```

### Q3: 调度器如何在后台运行？

**A**: 使用以下方法：

```bash
# Linux/Mac - 使用nohup
nohup python scripts/run_daily_selection.py --start > selection.log 2>&1 &

# Windows - 使用start
start /B python scripts/run_daily_selection.py --start

# 或使用系统服务（推荐生产环境）
# systemd (Linux) 或 Windows服务
```

### Q4: 如何添加新的因子？

**A**: 在 `FactorStockSelector` 类中添加：

```python
def calculate_my_factor_score(self, df: pd.DataFrame) -> float:
    """自定义因子评分逻辑"""
    # 实现评分逻辑
    return score

# 在 calculate_factor_score 方法中注册
elif factor_name == "my_factor":
    return self.calculate_my_factor_score(df)
```

### Q5: 选股速度较慢怎么办？

**A**: 优化建议：
1. 限制股票池大小
2. 减少因子数量
3. 使用缓存（MongoDB/Redis）
4. 并行处理（未来版本支持）

### Q6: 如何评估策略效果？

**A**: 建议方法：
1. 记录每次选股结果
2. 跟踪后续表现
3. 计算胜率和收益
4. 定期调整优化

## 相关文档

- [配置管理指南](../configuration/config-guide.md)
- [数据源集成](../data/data-sources.md)
- [Web界面使用指南](../usage/web-interface-guide.md)
- [API文档](../api/api-reference.md)

## 更新日志

- **v1.0.0** (2025-10-03): 初始版本发布
  - ✅ 5种预定义策略
  - ✅ 自定义因子支持
  - ✅ 定时任务调度
  - ✅ 命令行工具
  - ✅ 结果自动保存

---

**提示**: 此功能仍在持续优化中，欢迎提供反馈和建议！
