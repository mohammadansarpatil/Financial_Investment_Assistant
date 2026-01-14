import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
import numpy as np
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend import portfolio_optimization as po

class TestPortfolioOptimization(unittest.TestCase):

    def setUp(self):
        self.tickers = [f"STK{i}" for i in range(11)]
        self.volatilities = [
            0.10, 0.12,                 # Low
            0.154, 0.156, 0.158, 0.160, 0.170, 0.180,  # Medium
            0.195, 0.22, 0.25           # High
        ]

        self.data = pd.DataFrame({
            'Ticker': self.tickers,
            'Volatility': self.volatilities,
            'Beta': np.linspace(0.8, 1.2, 11),
            'Sector': ['Tech'] * 6 + ['Finance'] * 5,
            'Market Cap': [1e12] * 11,
            'Volume': [1e7] * 11
        })
        self.data['Expected Return'] = 0.02 + self.data['Beta'] * 0.06

        self.returns_matrix = pd.DataFrame(
            np.random.normal(0, 0.01, (100, 11)),
            columns=self.tickers
        )

    @patch("pandas.read_csv")
    def test_load_analysis_data_success(self, mock_read_csv):
        # Simulate all 3 required CSV files with proper structure
        filtered_stocks = pd.DataFrame({
            'Ticker': ['A'],
            'Market Cap': [1e12],
            'Volume': [1e7]
        })
        volatility = pd.DataFrame({
            'Ticker': ['A'],
            'Volatility': [0.2]
        })
        beta = pd.DataFrame({
            'Ticker': ['A'],
            'Beta': [1.1]
        })

        # Set the mock's side_effect in the order read_csv is called
        mock_read_csv.side_effect = [volatility, beta, filtered_stocks]

        result = po.load_analysis_data()
        self.assertIn("Ticker", result.columns)
        self.assertIn("Volatility", result.columns)
        self.assertIn("Beta", result.columns)

    @patch("pandas.read_csv", side_effect=Exception("file missing"))
    def test_load_analysis_data_failure(self, mock_read_csv):
        with self.assertRaises(Exception) as context:
            po.load_analysis_data()
        self.assertIn("file missing", str(context.exception))

    @patch("backend.portfolio_optimization.minimize")
    @patch("backend.portfolio_optimization.yf.download")
    def test_optimize_portfolio_optimizer_failure(self, mock_download, mock_minimize):
        mock_minimize.return_value = MagicMock(success=False, message="No solution")

        # Provide mock prices
        mock_download.return_value = pd.DataFrame(
            {"Close": [100 + i for i in range(11)]}, index=self.tickers
        ).T

        with self.assertRaises(ValueError) as context:
            po.optimize_portfolio(
                risk_data=self.data,
                risk_level="medium",
                investment_amount=10000,
                returns_matrix=self.returns_matrix,
            )
        self.assertIn("Optimization failed", str(context.exception))

    def test_optimize_portfolio_missing_tickers(self):
        returns_missing = self.returns_matrix.drop(columns=["STK3"])
        with self.assertRaises(ValueError) as context:
            po.optimize_portfolio(
                risk_data=self.data,
                risk_level="medium",
                investment_amount=10000,
                returns_matrix=returns_missing
            )
        self.assertIn("Missing return data", str(context.exception))

    def test_expected_return_success(self):
        result = po.calculate_expected_returns(self.data.copy())
        self.assertIn("Expected Return", result.columns)
        self.assertFalse(result["Expected Return"].isnull().any())

    def test_expected_return_failure(self):
        bad_data = self.data.drop(columns=["Beta"])
        with self.assertRaises(ValueError):
            po.calculate_expected_returns(bad_data)

    def test_sharpe_ratio_logic(self):
        weights = np.array([0.5, 0.5])
        returns = np.array([0.08, 0.1])
        cov = np.array([[0.02, 0.01], [0.01, 0.03]])
        sr = po.sharpe_ratio(weights, returns, cov)
        self.assertIsInstance(sr, float)

    @patch("backend.portfolio_optimization.minimize")
    @patch("backend.portfolio_optimization.yf.download")
    def test_optimize_portfolio_success(self, mock_download, mock_minimize):
        # Mock optimization result
        mock_minimize.return_value = MagicMock(
            success=True,
            x=np.array([0.15, 0.15, 0.15, 0.15, 0.4]),  # Unequal weights
            message='Optimization successful'
        )

        # Create mock price data with proper structure
        columns = pd.MultiIndex.from_product(
            [['Close'], self.tickers],
            names=['PriceType', 'Ticker']
        )
        mock_prices = pd.DataFrame(
            [[100]*11],  # All prices $100
            columns=columns,
            index=[pd.Timestamp.today()]
        )
        mock_download.return_value = mock_prices

        # Configure test data with proper sector distribution
        self.data['Sector'] = ['Tech', 'Tech', 'Finance', 'Tech', 'Finance', 
                            'Health', 'Health', 'Energy', 'Tech', 'Finance', 'Tech']
        self.data['Volatility'] = [0.10, 0.11, 0.15, 0.16, 0.17, 0.18, 0.19, 0.20, 0.21, 0.22, 0.25]

        result = po.optimize_portfolio(
            risk_data=self.data,
            risk_level="medium",
            investment_amount=10000,
            returns_matrix=self.returns_matrix,
            max_stock_weight=0.4,  # Increased from 0.3
            max_sector_allocation=0.5  # Relaxed constraint
        )

        # Assertions
        self.assertIsInstance(result, pd.DataFrame)
        self.assertGreaterEqual(len(result), 3)
        self.assertTrue(all(result['Weight'] > 0))

    def test_optimize_portfolio_failure_too_few_stocks(self):
        small_data = self.data.iloc[:4]
        with self.assertRaises(ValueError) as context:
            po.optimize_portfolio(
                risk_data=small_data,
                risk_level="medium",
                investment_amount=10000,
                returns_matrix=self.returns_matrix[self.tickers[:4]]
            )
        self.assertIn("stocks available", str(context.exception))

    def test_optimize_portfolio_failure_bad_columns(self):
        incomplete = self.data.drop(columns=["Sector"])
        with self.assertRaises(ValueError):
            po.optimize_portfolio(
                risk_data=incomplete,
                risk_level="low",
                investment_amount=10000,
                returns_matrix=self.returns_matrix
            )

    def test_calculate_portfolio_stats(self):
        df = pd.DataFrame({
            "Ticker": ["A", "B"],
            "Sector": ["Tech", "Finance"],
            "Investment": [5000, 5000],
            "Expected Return": [0.08, 0.09],
            "Volatility": [0.2, 0.25],
            "Beta": [1.1, 0.9]
        })
        cov = pd.DataFrame(
            [[0.02, 0.01], [0.01, 0.03]],
            columns=["A", "B"],
            index=["A", "B"]
        )
        stats = po.calculate_portfolio_stats(df, cov)
        self.assertIn("sharpe_ratio", stats)
        self.assertIn("expected_return", stats)
        self.assertIn("diversification_ratio", stats)

    @patch("pandas.DataFrame.to_csv")
    def test_save_results_success(self, mock_to_csv):
        df = pd.DataFrame({"Ticker": ["A"], "Investment": [1000]})
        try:
            po.save_portfolio_results(df, df, df)
            self.assertEqual(mock_to_csv.call_count, 3)
        except Exception:
            self.fail("save_portfolio_results raised Exception unexpectedly!")

    @patch("pandas.DataFrame.to_csv", side_effect=Exception("fail"))
    def test_save_results_failure(self, mock_to_csv):
        df = pd.DataFrame({"Ticker": ["A"], "Investment": [1000]})
        with self.assertRaises(Exception):
            po.save_portfolio_results(df, df, df)

    def test_calculate_portfolio_stats_failure(self):
        df = pd.DataFrame({
            "Ticker": ["A", "B"],
            "Sector": ["Tech", "Finance"],
            "Investment": [5000, 5000],
            "Expected Return": [0.08, 0.09],
            "Volatility": [0.2, 0.25],
            "Beta": [1.1, 0.9]
        })
        # Malformed covariance matrix (wrong shape)
        bad_cov = pd.DataFrame(
            [[0.02, 0.01]],  # Should be 2x2
            columns=["A", "B"]
        )
        with self.assertRaises(ValueError):
            po.calculate_portfolio_stats(df, bad_cov)

    @patch("pandas.read_csv")
    def test_load_analysis_data_missing_beta_column(self, mock_read_csv):
        # Simulate Beta column missing after merge
        filtered_stocks = pd.DataFrame({'Ticker': ['A'], 'Market Cap': [1e12], 'Volume': [1e7]})
        volatility = pd.DataFrame({'Ticker': ['A'], 'Volatility': [0.2]})
        beta = pd.DataFrame({'Ticker': ['A'], 'Other': [999]})  # 'Beta' column missing

        mock_read_csv.side_effect = [volatility, beta, filtered_stocks]

        with self.assertRaises(ValueError) as context:
            po.load_analysis_data()
        self.assertIn("Column 'Beta' not found", str(context.exception))

    def test_optimize_portfolio_returns_matrix_empty(self):
        with self.assertRaises(ValueError) as context:
            po.optimize_portfolio(
                risk_data=self.data,
                risk_level="medium",
                investment_amount=10000,
                returns_matrix=pd.DataFrame()  # Empty matrix
            )
        self.assertIn("Returns matrix must be provided", str(context.exception))

    @patch("backend.portfolio_optimization.minimize")
    @patch("backend.portfolio_optimization.yf.download")
    def test_optimize_portfolio_zero_weights(self, mock_download, mock_minimize):
        # Return very small weights for exactly 5 assets (filtered by 'medium' risk)
        mock_minimize.return_value = MagicMock(
            success=True,
            x=np.array([0.001] * 5),  # Match number of filtered tickers
            message="Success"
        )

        # Provide mock prices for only the 5 medium-risk tickers
        medium_tickers = ['STK3', 'STK4', 'STK5', 'STK6', 'STK7']
        mock_download.return_value = pd.DataFrame({
            "Close": [100 + i for i in range(5)]
        }, index=medium_tickers).T

        with self.assertRaises(ValueError) as context:
            po.optimize_portfolio(
                risk_data=self.data,
                risk_level="medium",
                investment_amount=10000,
                returns_matrix=self.returns_matrix[medium_tickers]
            )
        self.assertIn("No valid portfolio", str(context.exception))

    @patch("pandas.read_csv")
    def test_load_analysis_data_missing_required_columns(self, mock_read_csv):
        filtered_stocks = pd.DataFrame({'Ticker': ['A']})  # Missing 'Market Cap', 'Volume'
        volatility = pd.DataFrame({'Ticker': ['A'], 'Volatility': [0.2]})
        beta = pd.DataFrame({'Ticker': ['A'], 'Beta': [1.1]})
        mock_read_csv.side_effect = [volatility, beta, filtered_stocks]

        result = po.load_analysis_data()
        # Assert missing columns are indeed not there
        self.assertNotIn("Market Cap", result.columns)
        self.assertNotIn("Volume", result.columns)


    @patch("pandas.DataFrame.to_csv", side_effect=PermissionError("Permission denied"))
    def test_save_results_permission_error(self, mock_to_csv):
        df = pd.DataFrame({"Ticker": ["A"], "Investment": [1000]})
        with self.assertRaises(PermissionError):
            po.save_portfolio_results(df, df, df)

    def test_diversification_ratio_zero_variance(self):
        df = pd.DataFrame({
            "Ticker": ["A", "B"],
            "Sector": ["Tech", "Finance"],
            "Investment": [5000, 5000],
            "Expected Return": [0.08, 0.09],
            "Volatility": [0.2, 0.25],
            "Beta": [1.1, 0.9]
        })
        cov = pd.DataFrame(
            [[0, 0], [0, 0]],  # Zero variance
            columns=["A", "B"],
            index=["A", "B"]
        )
        stats = po.calculate_portfolio_stats(df, cov)
        self.assertEqual(stats["diversification_ratio"], 1.0)

if __name__ == "__main__":
    unittest.main()
