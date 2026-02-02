import requests
from bs4 import BeautifulSoup
import pandas as pd
import yfinance as yf

# 获取S&P 500成分股（添加User-Agent防爬）
url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"}
response = requests.get(url, headers=headers)
soup = BeautifulSoup(response.text, "html.parser")

# 查找正确的成分股表格
stock_table = soup.find("table", {"id": "constituents"})
if not stock_table:
    stock_table = soup.find("table", {"class": "wikitable sortable"})
if not stock_table:
    raise Exception("无法找到S&P 500成分股表格")

df = pd.read_html(str(stock_table))[0]
tickers = df["Symbol"].tolist()

# 分析每只股票
results = []
total = len(tickers)
for idx, ticker in enumerate(tickers):
    try:
        if idx % 50 == 0:
            print(f"处理进度: {idx}/{total}...")
        
        stock = yf.Ticker(ticker)
        hist_5d = stock.history(period="5d")
        if len(hist_5d) < 5:
            continue
        
        price_change = ((hist_5d["Close"].iloc[-1] - hist_5d["Close"].iloc[0]) / hist_5d["Close"].iloc[0]) * 100
        
        hist_30d = stock.history(period="30d")
        avg_volume = hist_30d["Volume"].mean()
        current_volume = hist_5d["Volume"].iloc[-1]
        
        if price_change > 5 and current_volume > avg_volume:
            name = stock.info.get("longName", "N/A")
            results.append({
                "ticker": ticker,
                "name": name,
                "change_pct": round(price_change, 2),
                "volume": int(current_volume),
                "avg_volume": int(avg_volume)
            })
    except Exception as e:
        pass

# 输出结果
if not results:
    print("❌ 未找到符合标准的股票")
else:
    sorted_results = sorted(results, key=lambda x: x['change_pct'], reverse=True)[:10]
    print("📊 今日美股精选列表（涨幅>5%且成交量高于30日平均）")
    for i, stock in enumerate(sorted_results):
        print(f"{i+1}. {stock['ticker']} ({stock['name']})")
        print(f"   涨幅: {stock['change_pct']}% | 当前量: {stock['volume']} | 30日均量: {stock['avg_volume']}")
