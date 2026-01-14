import pandas as pd
import numpy as np
import yfinance as yf
import logging

logging.basicConfig(
    filename='../logs/analysis.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def load_processed_data():
    """Load preprocessed data."""
    try:
        history = pd.read_parquet("../data/processed_history.parquet")
        metadata = pd.read_csv("../data/processed_metadata.csv")
        
        history['Date'] = pd.to_datetime(history['Date']).dt.tz_localize(None)
        
        logging.info("Processed data loaded successfully.")
        return history, metadata
    except Exception as e:
        logging.error(f"Data load failed: {e}")
        raise

def calculate_volatility(history):
    """Calculate annualized volatility for each stock."""
    try:
        ticker_counts = history['Ticker'].value_counts()
        valid_tickers = ticker_counts[ticker_counts >= 50].index.tolist()
        history = history[history['Ticker'].isin(valid_tickers)]
        
        volatility = (
            history.groupby('Ticker')['Daily Return']
            .std()
            .mul(np.sqrt(252))
            .reset_index()
            .rename(columns={'Daily Return': 'Volatility'})
        )
        logging.info("Volatility calculated successfully.")
        return volatility
    except Exception as e:
        logging.error(f"Volatility calculation failed: {e}")
        raise

def calculate_beta(history):
    """Calculate Beta for each stock relative to SPY."""
    try:
        spy = yf.download('SPY', start=history['Date'].min(), end=history['Date'].max())
        
        if isinstance(spy.columns, pd.MultiIndex):
            spy.columns = spy.columns.get_level_values(0)  # Flatten columns
        
        spy.index = spy.index.tz_localize(None)
        
        spy_returns = spy['Close'].pct_change().rename('Market_Return')
        spy_returns = pd.DataFrame(spy_returns).dropna()
        
        stock_returns = history.pivot(index='Date', columns='Ticker', values='Daily Return')
        
        combined = pd.merge(
            stock_returns,
            spy_returns,
            left_index=True,
            right_index=True,
            how='inner'
        ).dropna()
        
        cov_matrix = combined.cov()
        
        market_variance = cov_matrix.loc['Market_Return', 'Market_Return']
        beta = cov_matrix['Market_Return'] / market_variance
        beta = beta.drop('Market_Return', errors='ignore').reset_index()
        beta.columns = ['Ticker', 'Beta']
        
        logging.info("Beta calculated successfully.")
        return beta
    except Exception as e:
        logging.error(f"Beta calculation failed: {e}")
        raise

def sector_diversification(metadata):
    """Calculate sector weights."""
    try:
        metadata['Sector'] = metadata['Sector'].fillna("Unknown")
        sector_weights = (
            metadata['Sector']
            .value_counts(normalize=True)
            .mul(100)
            .reset_index()
            .rename(columns={'index': 'Sector', 'Sector': 'Weight (%)'})
        )
        logging.info("Sector diversification calculated successfully.")
        return sector_weights
    except Exception as e:
        logging.error(f"Sector diversification failed: {e}")
        raise

def filter_stocks(metadata, min_market_cap=10e9, min_volume=1e6):
    """Filter stocks based on market cap and volume."""
    try:
        filtered = metadata[
            (metadata['Market Cap'] >= min_market_cap) &
            (metadata['Volume'] >= min_volume)
        ]
        logging.info(f"Filtered {len(filtered)} stocks based on market cap and volume.")
        return filtered
    except Exception as e:
        logging.error(f"Stock filtering failed: {e}")
        raise

def save_analysis_results(volatility, beta, sector_weights, filtered_stocks):
    """Save analysis results to disk."""
    try:
        volatility.to_csv("../data/volatility.csv", index=False)
        beta.to_csv("../data/beta.csv", index=False)
        sector_weights.to_csv("../data/sector_weights.csv", index=False)
        filtered_stocks.to_csv("../data/filtered_stocks.csv", index=False)
        logging.info("Analysis results saved successfully.")
    except Exception as e:
        logging.error(f"Failed to save analysis results: {e}")
        raise

if __name__ == "__main__":
    try:
        print("\n" + "="*40 + "\nStep 1: Loading Data\n" + "="*40)
        history, metadata = load_processed_data()
        
        print("\n" + "="*40 + "\nStep 2: Calculating Volatility\n" + "="*40)
        volatility = calculate_volatility(history)
        
        print("\n" + "="*40 + "\nStep 3: Calculating Beta\n" + "="*40)
        beta = calculate_beta(history)
        
        print("\n" + "="*40 + "\nStep 4: Sector Diversification\n" + "="*40)
        sector_weights = sector_diversification(metadata)
        
        print("\n" + "="*40 + "\nStep 5: Filtering Stocks\n" + "="*40)
        filtered_stocks = filter_stocks(metadata)
        
        print("\n" + "="*40 + "\nStep 6: Saving Results\n" + "="*40)
        save_analysis_results(volatility, beta, sector_weights, filtered_stocks)
        
        print("\nAnalysis completed successfully!")
    except Exception as e:
        print(f"\nAnalysis failed: {e}")