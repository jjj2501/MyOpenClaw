# 股票策略分析工具

## 功能说明
自动分析S&P 500成分股，筛选符合策略A的股票：
- **5日涨幅 > 5%**
- **当前成交量 > 30日平均成交量**

## 技术栈
- Python 3.12+
- yfinance：股票数据获取
- pandas：数据处理
- requests + BeautifulSoup4：Wikipedia数据抓取

## 安装依赖

```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install yfinance pandas requests beautifulsoup4
```

## 使用方法

### 手动执行
```bash
python stock_analysis.py
```

### 定时任务（每日21:00 UTC自动执行）
```bash
# 添加到crontab
0 21 * * * /path/to/venv/bin/python /path/to/stock_analysis.py >> /path/to/logs/analysis.log 2>&1
```

## 输出示例
```
📊 今日美股精选列表（涨幅>5%且成交量高于30日平均）
1. NVDA (NVIDIA Corporation)
   涨幅: 8.45% | 当前量: 15234567 | 30日均量: 12345678
2. TSLA (Tesla, Inc.)
   涨幅: 7.23% | 当前量: 98765432 | 30日均量: 87654321
...
```

## 注意事项
- 首次运行需安装所有依赖包
- 确保网络连接正常（需访问Wikipedia和Yahoo Finance）
- 建议在美股收盘后执行（21:00 UTC即美东下午4点后）

## 未来优化
- [ ] 添加新闻情绪分析（负面新闻过滤）
- [ ] 支持多策略配置
- [ ] 添加邮件/WhatsApp推送功能
