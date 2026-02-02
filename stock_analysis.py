#!/usr/bin/env python3
"""
S&P 500股票策略分析工具（集成缓存优化）
策略A：5日涨幅>5% + 成交量高于30日平均
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import yfinance as yf
import hashlib
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List

class CacheOptimizer:
    """缓存优化器 - 减少重复数据获取"""
    
    def __init__(self, cache_dir: str = ".stock_cache"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.stats = {"api_calls": 0, "cache_hits": 0, "data_saved_mb": 0}
    
    def get_cache_key(self, data: str) -> str:
        return hashlib.md5(data.encode('utf-8')).hexdigest()
    
    def get_cached(self, key: str, ttl_hours: int = 24) -> Optional[Any]:
        cache_file = self.cache_dir / f"{self.get_cache_key(key)}.json"
        if not cache_file.exists():
            return None
        
        with open(cache_file, 'r', encoding='utf-8') as f:
            cached = json.load(f)
        
        cached_time = datetime.fromisoformat(cached['timestamp'])
        if datetime.now() - cached_time > timedelta(hours=ttl_hours):
            cache_file.unlink()
            return None
        
        self.stats["cache_hits"] += 1
        return cached['data']
    
    def save_cache(self, key: str, data: Any):
        cache_file = self.cache_dir / f"{self.get_cache_key(key)}.json"
        cache_data = {
            "timestamp": datetime.now().isoformat(),
            "data": data
        }
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump(cache_data, f, ensure_ascii=False)
        self.stats["api_calls"] += 1
    
    def get_stats(self) -> Dict[str, Any]:
        total = self.stats["api_calls"] + self.stats["cache_hits"]
        hit_rate = (self.stats["cache_hits"] / total * 100) if total > 0 else 0
        return {
            "总请求数": total,
            "缓存命中": self.stats["cache_hits"],
            "实际API调用": self.stats["api_calls"],
            "缓存命中率": f"{hit_rate:.1f}%"
        }


def get_sp500_tickers(cache: CacheOptimizer) -> List[str]:
    """获取S&P 500成分股列表（带缓存）"""
    
    cache_key = "sp500_tickers"
    cached = cache.get_cached(cache_key, ttl_hours=168)  # 缓存7天
    if cached:
        print("✅ 使用缓存的S&P 500成分股列表")
        return cached
    
    print("⏳ 从Wikipedia获取S&P 500成分股列表...")
    url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    
    response = requests.get(url, headers=headers)
    response.raise_for_status()
    
    soup = BeautifulSoup(response.text, "html.parser")
    
    # 查找成分股表格（优先通过id，备用class）
    stock_table = soup.find("table", {"id": "constituents"})
    if not stock_table:
        stock_table = soup.find("table", {"class": "wikitable sortable"})
    if not stock_table:
        raise Exception("❌ 无法找到S&P 500成分股表格")
    
    df = pd.read_html(str(stock_table))[0]
    tickers = df["Symbol"].tolist()
    
    cache.save_cache(cache_key, tickers)
    print(f"✅ 已获取 {len(tickers)} 只成分股")
    return tickers


def analyze_stock(ticker: str, cache: CacheOptimizer) -> Optional[Dict[str, Any]]:
    """分析单只股票（带缓存）"""
    
    # 缓存键包含日期，确保每天数据更新
    today = datetime.now().strftime("%Y-%m-%d")
    cache_key = f"stock_{ticker}_{today}"
    
    cached = cache.get_cached(cache_key, ttl_hours=6)  # 缓存6小时
    if cached:
        return cached
    
    try:
        stock = yf.Ticker(ticker)
        hist_5d = stock.history(period="5d")
        if len(hist_5d) < 5:
            return None
        
        price_change = ((hist_5d["Close"].iloc[-1] - hist_5d["Close"].iloc[0]) / 
                       hist_5d["Close"].iloc[0]) * 100
        
        hist_30d = stock.history(period="30d")
        avg_volume = hist_30d["Volume"].mean()
        current_volume = hist_5d["Volume"].iloc[-1]
        
        if price_change > 5 and current_volume > avg_volume:
            result = {
                "ticker": ticker,
                "name": stock.info.get("longName", "N/A"),
                "change_pct": round(price_change, 2),
                "volume": int(current_volume),
                "avg_volume": int(avg_volume)
            }
            cache.save_cache(cache_key, result)
            return result
    except Exception as e:
        pass
    
    return None


def main():
    """主函数"""
    print("=" * 60)
    print("📈 S&P 500股票策略分析工具（集成缓存优化）")
    print("=" * 60)
    print(f"⏰ 执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}")
    print("")
    
    # 初始化缓存优化器
    cache = CacheOptimizer()
    
    # 获取S&P 500成分股列表
    tickers = get_sp500_tickers(cache)
    
    # 分析所有股票
    print(f"⏳ 开始分析 {len(tickers)} 只股票...")
    results = []
    
    for idx, ticker in enumerate(tickers):
        if idx % 100 == 0:
            print(f"   进度: {idx}/{len(tickers)}...")
        
        result = analyze_stock(ticker, cache)
        if result:
            results.append(result)
    
    print("")
    
    # 输出结果
    if not results:
        print("❌ 未找到符合标准的股票")
    else:
        sorted_results = sorted(results, key=lambda x: x['change_pct'], reverse=True)[:10]
        print("=" * 60)
        print("📊 今日美股精选TOP 10（涨幅>5% + 成交量>30日均量）")
        print("=" * 60)
        for i, stock in enumerate(sorted_results, 1):
            print(f"{i}. {stock['ticker']} - {stock['name']}")
            print(f"   💹 涨幅: {stock['change_pct']}%")
            print(f"   📊 当前量: {stock['volume']:,} | 30日均量: {stock['avg_volume']:,}")
            print("")
    
    # 显示优化统计
    print("=" * 60)
    print("⚡ 缓存优化统计")
    print("=" * 60)
    stats = cache.get_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    # 保存报告
    report_file = f"report_{datetime.now().strftime('%Y-%m-%d')}.md"
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(f"# 股票分析报告 - {datetime.now().strftime('%Y-%m-%d')}\n\n")
        f.write("## TOP 10 股票\n\n")
        for i, stock in enumerate(sorted_results[:10] if results else [], 1):
            f.write(f"{i}. **{stock['ticker']}** ({stock['name']})\n")
            f.write(f"   - 涨幅: {stock['change_pct']}%\n")
            f.write(f"   - 当前量: {stock['volume']:,}\n")
            f.write(f"   - 30日均量: {stock['avg_volume']:,}\n\n")
        
        f.write("\n## 性能统计\n\n")
        for key, value in stats.items():
            f.write(f"- {key}: {value}\n")
    
    print(f"✅ 报告已保存至: {report_file}")


if __name__ == "__main__":
    main()
