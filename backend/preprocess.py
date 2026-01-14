import pandas as pd
import numpy as np
import logging
import os

logging.basicConfig(
    filename='../logs/preprocessing.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def load_data():
    try:
        history = pd.read_parquet(os.path.join("..", "data", "combined_history.parquet"))
        metadata = pd.read_csv(os.path.join("..", "data", "combined_metadata.csv"))
        logging.info("Data loaded successfully.")
        return history, metadata
    except Exception as e:
        logging.error(f"Failed to load data: {e}")
        raise

def adjust_prices(history):
    try:
        history['Adj Close'] = history['Close'] * (1 - history['Dividends'] / history['Close']) / (1 + history['Stock Splits'])
        history['Adj Close'] = history['Adj Close'].fillna(history['Close'])
        logging.info("Adjusted prices for dividends/splits.")
        return history
    except Exception as e:
        logging.error(f"Price adjustment failed: {e}")
        raise

def align_dates(history):
    try:
        history['Date'] = pd.to_datetime(history['Date'])
        
        min_start = history.groupby('Ticker')['Date'].min().max()
        max_end = history.groupby('Ticker')['Date'].max().min()
        
        aligned_history = history[
            (history['Date'] >= min_start) & (history['Date'] <= max_end)
        ]
        
        if len(aligned_history) < 0.5 * len(history):
            logging.warning(f"Aligned date range is narrow: {min_start} to {max_end}")
        
        logging.info(f"Dates aligned to common range: {min_start} to {max_end}.")
        return aligned_history
    except Exception as e:
        logging.error(f"Date alignment failed: {e}")
        raise

def calculate_returns(history):
    try:
        history['Daily Return'] = history.groupby('Ticker')['Adj Close'].pct_change()
        
        history['Daily Return'] = history['Daily Return'].clip(lower=-1.0, upper=1.0)
        
        history = history.dropna(subset=['Daily Return'])
        
        logging.info("Daily returns calculated and outliers handled.")
        return history
    except Exception as e:
        logging.error(f"Return calculation failed: {e}")
        raise

def clean_metadata(metadata):
    try:
        metadata['Sector'] = metadata['Sector'].fillna("Unknown")
        metadata['Beta'] = metadata.groupby('Sector')['Beta'].transform(
            lambda x: x.fillna(x.median())
        )
        metadata['Dividend Yield'] = metadata['Dividend Yield'].fillna(0)
        metadata = metadata.dropna(subset=['Sector'])
        logging.info("Metadata cleaned.")
        return metadata
    except Exception as e:
        logging.error(f"Metadata cleaning failed: {e}")
        raise

def save_processed_data(history, metadata):
    try:
        history.to_parquet(os.path.join("..", "data", "processed_history.parquet"), index=False)
        metadata.to_csv(os.path.join("..", "data", "processed_metadata.csv"), index=False)
        logging.info("Processed data saved.")
    except Exception as e:
        logging.error(f"Failed to save data: {e}")
        raise

if __name__ == "__main__":
    try:
        history, metadata = load_data()
        history = adjust_prices(history)
        history = align_dates(history)
        history = calculate_returns(history)
        metadata = clean_metadata(metadata)
        save_processed_data(history, metadata)
        print("Preprocessing completed successfully.")
    except Exception as e:
        print(f"Preprocessing failed: {str(e)}")
        print("Check logs/preprocessing.log for details.")