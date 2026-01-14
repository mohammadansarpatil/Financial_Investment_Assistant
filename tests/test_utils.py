import unittest
from unittest.mock import patch, MagicMock, mock_open
import pandas as pd
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend import utils





class TestUtils(unittest.TestCase):

    @patch("pandas.read_html")
    def test_fetch_sp500_tickers_success(self, mock_read_html):
        mock_df = pd.DataFrame({
            'Symbol': ['AAPL'],
            'Security': ['Apple Inc.'],
            'GICS Sector': ['Information Technology']
        })
        mock_read_html.return_value = [mock_df]

        result = utils.fetch_sp500_tickers()
        self.assertEqual(len(result), 1)
        self.assertEqual(result.columns.tolist(), ['Symbol', 'Security', 'Sector'])

    @patch("pandas.read_html", side_effect=Exception("Failed"))
    @patch("pandas.read_csv")
    def test_fetch_sp500_tickers_fallback(self, mock_read_csv, mock_read_html):
        fallback_df = pd.DataFrame({'Symbol': ['MSFT'], 'Security': ['Microsoft'], 'Sector': ['Tech']})
        mock_read_csv.return_value = fallback_df

        result = utils.fetch_sp500_tickers()
        self.assertEqual(result.iloc[0]["Symbol"], "MSFT")

    @patch("backend.utils.yf.Ticker")
    def test_fetch_stock_data_filters_by_market_cap_and_volume(self, mock_ticker_class):
        mock_ticker = MagicMock()
        mock_ticker.info = {
            'marketCap': 10e9,
            'averageVolume': 2e6,
            'sector': 'Tech',
            'beta': 1.2,
            'dividendYield': 0.01
        }
        mock_hist = pd.DataFrame({'Close': [100]*60})
        mock_ticker.history.return_value = mock_hist
        mock_ticker_class.return_value = mock_ticker

        data = utils.fetch_stock_data(['FAKE'], min_market_cap=5e9, min_volume=1e6, max_retries=1)
        self.assertIn('FAKE', data)
        self.assertIn('metadata', data['FAKE'])

    @patch("backend.utils.yf.Ticker")
    def test_fetch_stock_data_handles_empty_history(self, mock_ticker_class):
        mock_ticker = MagicMock()
        mock_ticker.info = {
            'marketCap': 10e9,
            'averageVolume': 2e6,
        }
        mock_ticker.history.return_value = pd.DataFrame()
        mock_ticker_class.return_value = mock_ticker

        data = utils.fetch_stock_data(['EMPTY'], max_retries=1)
        self.assertNotIn('EMPTY', data)

    @patch("os.makedirs")
    @patch("pandas.DataFrame.to_csv")
    @patch("pandas.DataFrame.to_parquet")
    def test_save_stock_data(self, mock_parquet, mock_csv, mock_makedirs):
        mock_data = {
            'AAPL': {
                'history': pd.DataFrame({'Close': [100], 'Date': ['2024-01-01']}),
                'metadata': {'Ticker': 'AAPL', 'Market Cap': 10e9, 'Sector': 'Tech', 'Volume': 1e6, 'Beta': 1.2, 'Dividend Yield': 0.01}
            }
        }

        utils.save_stock_data(mock_data, folder="test_folder")
        mock_parquet.assert_called_once()
        mock_csv.assert_called_once()

if __name__ == "__main__":
    unittest.main()
