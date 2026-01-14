import yfinance as yf
import pandas as pd
import os
import logging
import time
from tqdm import tqdm

os.makedirs("../logs", exist_ok=True)

logging.basicConfig(
    filename='../logs/data_errors.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def fetch_sp500_tickers():
    url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
    try:
        tables = pd.read_html(url)
        sp500_df = tables[0].copy()
        sp500_df['Symbol'] = sp500_df['Symbol'].str.replace('.', '-', regex=False)
        sp500_df = sp500_df.rename(columns={'GICS Sector': 'Sector'})
        return sp500_df[['Symbol', 'Security', 'Sector']]
    except Exception as e:
        logging.error(f"Wikipedia fetch failed: {e}")
        return pd.read_csv("../data/sp500_fallback.csv")

def fetch_stock_data(tickers, min_market_cap=5e9, min_volume=1e6, period="1y", max_retries=3, delay=1):
    data = {}
    failed_tickers = []
    
    for ticker in tqdm(tickers, desc="Fetching stocks"):
        retries = 0
        while retries < max_retries:
            try:
                stock = yf.Ticker(ticker)
                info = stock.info
                
                market_cap = info.get('marketCap', 0)
                avg_volume = info.get('averageVolume', 0)
                if market_cap < min_market_cap or avg_volume < min_volume:
                    logging.info(f"Skipped {ticker}: Market Cap ${market_cap/1e9:.2f}B, Volume {avg_volume:.0f}")
                    break

                hist_data = stock.history(period=period)
                if hist_data.empty or len(hist_data) < 50:
                    raise ValueError(f"Insufficient data for {ticker}")
                
                metadata = {
                    "Ticker": ticker,
                    "Market Cap": market_cap,
                    "Sector": info.get('sector', 'N/A'),
                    "Volume": avg_volume,
                    "Beta": info.get('beta', 'N/A'),
                    "Dividend Yield": info.get('dividendYield', 'N/A')
                }
                
                data[ticker] = {"history": hist_data, "metadata": metadata}
                time.sleep(delay)
                break

            except Exception as e:
                logging.error(f"Failed {ticker} (attempt {retries+1}): {str(e)}")
                retries += 1
                time.sleep(delay * 2)
        else:
            failed_tickers.append(ticker)
    
    print(f"Fetched: {len(data)}, Failed: {failed_tickers}")
    return data

def save_stock_data(data, folder="../data"):
    if not os.path.exists(folder):
        os.makedirs(folder)
    
    history_dfs = []
    metadata_rows = []
    
    for ticker, stock_data in data.items():
        hist_df = stock_data["history"].reset_index()
        hist_df["Ticker"] = ticker
        history_dfs.append(hist_df)
        metadata_rows.append(stock_data["metadata"])
    
    pd.concat(history_dfs).to_parquet(f"{folder}/combined_history.parquet", index=False)
    pd.DataFrame(metadata_rows).to_csv(f"{folder}/combined_metadata.csv", index=False)

if __name__ == "__main__":
    sp500_df = fetch_sp500_tickers()
    
    if sp500_df is not None:
        all_tickers = sp500_df['Symbol'].tolist()
        stock_data = fetch_stock_data(all_tickers)
        
        metadata_df = pd.DataFrame([d["metadata"] for d in stock_data.values()])
        top_150 = metadata_df.nlargest(150, "Market Cap")["Ticker"].tolist()
        filtered_data = {t: stock_data[t] for t in top_150 if t in stock_data}
        
        save_stock_data(filtered_data)
        print("Data saved successfully.")
    else:
        print("Failed to fetch S&P 500 list.")