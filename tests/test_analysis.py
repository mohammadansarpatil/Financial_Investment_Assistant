import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
import numpy as np
import sys, os
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend import analysis



class TestAnalysis(unittest.TestCase):

    @patch("pandas.read_parquet")
    @patch("pandas.read_csv")
    def test_load_processed_data_success(self, mock_read_csv, mock_read_parquet):
        hist = pd.DataFrame({'Date': ['2024-01-01'], 'Ticker': ['AAPL'], 'Daily Return': [0.01]})
        meta = pd.DataFrame({'Ticker': ['AAPL'], 'Sector': ['Tech']})
        mock_read_parquet.return_value = hist
        mock_read_csv.return_value = meta

        h, m = analysis.load_processed_data()
        self.assertFalse(h.empty)
        self.assertFalse(m.empty)

    @patch("pandas.read_parquet", side_effect=Exception("fail"))
    def test_load_processed_data_failure(self, mock_read_parquet):
        with self.assertRaises(Exception):
            analysis.load_processed_data()

    def test_calculate_volatility_success(self):
        df = pd.DataFrame({
            'Ticker': ['AAPL'] * 60,
            'Daily Return': np.random.normal(0, 0.02, 60)
        })
        vol = analysis.calculate_volatility(df)
        self.assertIn('Volatility', vol.columns)

    def test_calculate_volatility_failure(self):
        with self.assertRaises(Exception):
            analysis.calculate_volatility(pd.DataFrame({'Ticker': ['AAPL']}))  # Missing 'Daily Return'

    @patch("yfinance.download")
    def test_calculate_beta_success(self, mock_download):
        history = pd.DataFrame({
            'Date': pd.date_range(start='2024-01-01', periods=60),
            'Ticker': ['AAPL'] * 60,
            'Daily Return': np.random.normal(0, 0.01, 60)
        })

        spy_df = pd.DataFrame({
            'Close': np.linspace(100, 110, 60)
        }, index=pd.date_range(start='2024-01-01', periods=60))
        mock_download.return_value = spy_df

        beta = analysis.calculate_beta(history)
        self.assertIn('Beta', beta.columns)

    @patch("yfinance.download", side_effect=Exception("Download failed"))
    def test_calculate_beta_failure(self, mock_download):
        history = pd.DataFrame({
            'Date': pd.date_range(start='2024-01-01', periods=60),
            'Ticker': ['AAPL'] * 60,
            'Daily Return': np.random.normal(0, 0.01, 60)
        })
        with self.assertRaises(Exception):
            analysis.calculate_beta(history)

    def test_sector_diversification_success(self):
        df = pd.DataFrame({'Sector': ['Tech', 'Health', 'Tech']})
        result = analysis.sector_diversification(df)
        self.assertIn('Weight (%)', result.columns)

    def test_sector_diversification_failure(self):
        with self.assertRaises(Exception):
            analysis.sector_diversification(pd.DataFrame({'Ticker': ['AAPL']}))  # Missing 'Sector'

    def test_filter_stocks_success(self):
        df = pd.DataFrame({
            'Market Cap': [15e9, 5e9],
            'Volume': [2e6, 1e5]
        })
        filtered = analysis.filter_stocks(df)
        self.assertEqual(len(filtered), 1)

    def test_filter_stocks_failure(self):
        with self.assertRaises(Exception):
            analysis.filter_stocks(pd.DataFrame({'Volume': [1000]}))  # Missing 'Market Cap'

    @patch("pandas.DataFrame.to_csv")
    def test_save_analysis_results_success(self, mock_csv):
        df = pd.DataFrame({'Ticker': ['AAPL'], 'Val': [1]})
        analysis.save_analysis_results(df, df, df, df)
        self.assertEqual(mock_csv.call_count, 4)

    @patch("pandas.DataFrame.to_csv", side_effect=Exception("Save failed"))
    def test_save_analysis_results_failure(self, mock_csv):
        df = pd.DataFrame({'Ticker': ['AAPL'], 'Val': [1]})
        with self.assertRaises(Exception):
            analysis.save_analysis_results(df, df, df, df)


if __name__ == "__main__":
    unittest.main()
