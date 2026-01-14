import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
import numpy as np
import os
import sys
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend import preprocess



class TestPreprocess(unittest.TestCase):

    @patch("pandas.read_parquet")
    @patch("pandas.read_csv")
    def test_load_data_success(self, mock_read_csv, mock_read_parquet):
        mock_hist = pd.DataFrame({'Date': ['2024-01-01'], 'Ticker': ['AAPL'], 'Close': [100]})
        mock_meta = pd.DataFrame({'Ticker': ['AAPL'], 'Sector': ['Tech']})
        mock_read_parquet.return_value = mock_hist
        mock_read_csv.return_value = mock_meta

        history, metadata = preprocess.load_data()
        self.assertFalse(history.empty)
        self.assertFalse(metadata.empty)

    @patch("pandas.read_parquet", side_effect=Exception("Read error"))
    @patch("pandas.read_csv")
    def test_load_data_failure(self, mock_read_csv, mock_read_parquet):
        with self.assertRaises(Exception):
            preprocess.load_data()

    def test_adjust_prices_success(self):
        df = pd.DataFrame({
            'Close': [100, 102],
            'Dividends': [2, 0],
            'Stock Splits': [0, 1]
        })
        result = preprocess.adjust_prices(df.copy())
        self.assertIn('Adj Close', result.columns)
        self.assertTrue((result['Adj Close'] > 0).all())

    def test_adjust_prices_failure(self):
        df = pd.DataFrame({'Close': [100], 'Dividends': [2]})  # Missing 'Stock Splits'
        with self.assertRaises(Exception):
            preprocess.adjust_prices(df)

    def test_align_dates_success(self):
        df = pd.DataFrame({
            'Date': pd.to_datetime(['2024-01-01', '2024-01-02', '2024-01-03', '2024-01-01', '2024-01-02']),
            'Ticker': ['AAPL', 'AAPL', 'AAPL', 'MSFT', 'MSFT'],
            'Close': [100, 101, 102, 200, 202]
        })
        aligned = preprocess.align_dates(df.copy())
        self.assertTrue((aligned['Date'] >= aligned['Date'].min()).all())

    def test_align_dates_failure(self):
        df = pd.DataFrame({'Ticker': ['AAPL'], 'Close': [100]})  # Missing 'Date'
        with self.assertRaises(Exception):
            preprocess.align_dates(df)

    def test_calculate_returns_success(self):
        df = pd.DataFrame({
            'Ticker': ['AAPL'] * 3,
            'Adj Close': [100, 110, 121]
        })
        result = preprocess.calculate_returns(df.copy())
        self.assertIn('Daily Return', result.columns)
        self.assertAlmostEqual(result['Daily Return'].iloc[1], 0.10)

    def test_calculate_returns_failure(self):
        df = pd.DataFrame({'Ticker': ['AAPL'], 'Close': [100]})  # No 'Adj Close'
        with self.assertRaises(Exception):
            preprocess.calculate_returns(df)

    def test_clean_metadata_success(self):
        df = pd.DataFrame({
            'Ticker': ['AAPL', 'MSFT'],
            'Sector': ['Tech', np.nan],
            'Beta': [1.2, np.nan],
            'Dividend Yield': [0.01, np.nan]
        })
        cleaned = preprocess.clean_metadata(df.copy())
        self.assertEqual(cleaned['Sector'].isnull().sum(), 0)
        self.assertEqual(cleaned['Dividend Yield'].iloc[1], 0)

    def test_clean_metadata_failure(self):
        df = pd.DataFrame({'Ticker': ['AAPL']})  # Missing required columns
        with self.assertRaises(Exception):
            preprocess.clean_metadata(df)

    @patch("pandas.DataFrame.to_parquet")
    @patch("pandas.DataFrame.to_csv")
    def test_save_processed_data_success(self, mock_to_csv, mock_to_parquet):
        df_hist = pd.DataFrame({'Adj Close': [100], 'Ticker': ['AAPL'], 'Date': ['2024-01-01']})
        df_meta = pd.DataFrame({'Ticker': ['AAPL'], 'Sector': ['Tech'], 'Beta': [1.1], 'Dividend Yield': [0.01]})
        preprocess.save_processed_data(df_hist, df_meta)
        mock_to_parquet.assert_called_once()
        mock_to_csv.assert_called_once()

    @patch("pandas.DataFrame.to_parquet", side_effect=Exception("Save failed"))
    def test_save_processed_data_failure(self, mock_to_parquet):
        df_hist = pd.DataFrame({'Adj Close': [100], 'Ticker': ['AAPL'], 'Date': ['2024-01-01']})
        df_meta = pd.DataFrame({'Ticker': ['AAPL'], 'Sector': ['Tech'], 'Beta': [1.1], 'Dividend Yield': [0.01]})
        with self.assertRaises(Exception):
            preprocess.save_processed_data(df_hist, df_meta)


if __name__ == "__main__":
    unittest.main()
