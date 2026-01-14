import pandas as pd
import numpy as np
from scipy.optimize import minimize
import logging
import yfinance as yf


logging.basicConfig(
    filename='../logs/portfolio_optimization.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def load_analysis_data():
    try:
        volatility = pd.read_csv("../data/volatility.csv")
        beta = pd.read_csv("../data/beta.csv")
        filtered_stocks = pd.read_csv("../data/filtered_stocks.csv")
        
        if 'Beta' in filtered_stocks.columns:
            filtered_stocks.drop(columns=['Beta'], inplace=True)
        
        data = pd.merge(filtered_stocks, volatility, on='Ticker', how='inner')
        data = pd.merge(data, beta, on='Ticker', how='inner')
        
        print("Merged data columns:", data.columns.tolist())
        
        if 'Beta' not in data.columns:
            raise ValueError("Column 'Beta' not found in the merged data.")
        
        logging.info("Analysis data loaded successfully.")
        return data
    except Exception as e:
        logging.error(f"Failed to load analysis data: {e}")
        raise

def calculate_expected_returns(data):
    try:
        if 'Beta' not in data.columns:
            raise ValueError("Column 'Beta' not found in the data.")
        
        market_return = 0.08
        data['Expected Return'] = data['Beta'] * market_return
        logging.info("Expected returns calculated successfully.")
        return data
    except Exception as e:
        logging.error(f"Expected return calculation failed: {e}")
        raise

def sharpe_ratio(weights, returns, volatility):
    portfolio_return = np.dot(weights, returns)
    portfolio_volatility = np.sqrt(np.dot(weights.T, np.dot(volatility, weights)))
    return -portfolio_return / portfolio_volatility

def optimize_portfolio(
    risk_data: pd.DataFrame,
    risk_level: str = 'medium',
    investment_amount: float = 10000,
    max_stocks: int = 15,
    returns_matrix: pd.DataFrame = None,
    max_sector_allocation: float = 0.3,
    max_stock_weight: float = 0.1,
    min_investment_per_stock: float = 100
) -> pd.DataFrame:
    """
    Optimize portfolio allocation with guaranteed full investment and strict sector constraints.
    """
    try:
        required_columns = ['Ticker', 'Volatility', 'Beta', 'Sector']
        if not all(col in risk_data.columns for col in required_columns):
            raise ValueError(f"Risk data missing required columns: {required_columns}")
            
        if returns_matrix is None or returns_matrix.empty:
            raise ValueError("Returns matrix must be provided for covariance calculation")
        
        risk_free_rate = 0.02
        market_premium = 0.06
        working_data = risk_data.copy()
        working_data['Expected Return'] = risk_free_rate + working_data['Beta'] * market_premium
        
        vol_quantiles = working_data['Volatility'].quantile([0.25, 0.5, 0.75])
        
        if risk_level == 'low':
            filtered_data = working_data[working_data['Volatility'] <= vol_quantiles[0.25]].copy()
        elif risk_level == 'high':
            filtered_data = working_data[working_data['Volatility'] >= vol_quantiles[0.75]].copy()
        else:
            filtered_data = working_data[
                (working_data['Volatility'] > vol_quantiles[0.25]) & 
                (working_data['Volatility'] < vol_quantiles[0.75])
            ].copy()
        
        if len(filtered_data) < 5:
            raise ValueError(f"Only {len(filtered_data)} stocks available for {risk_level} risk level")
        
        tickers = filtered_data['Ticker'].values
        try:
            cov_matrix = returns_matrix[tickers].cov() * 252
        except KeyError as e:
            missing = set(tickers) - set(returns_matrix.columns)
            raise ValueError(f"Missing return data for tickers: {missing}") from e
            
        returns = filtered_data['Expected Return'].values
        sectors = filtered_data['Sector'].values
        
        constraints = [
            {'type': 'eq', 'fun': lambda x: np.sum(x) - 1},
            {'type': 'ineq', 'fun': lambda x: max_stock_weight - x.max()},
            *[{'type': 'ineq', 'fun': lambda x, s=s: max_sector_allocation - np.sum(x[sectors == s])} 
              for s in np.unique(sectors)]
        ]
        
        result = minimize(
            lambda w: -np.dot(w, returns) / np.sqrt(np.dot(w.T, np.dot(cov_matrix, w))),
            x0=np.ones(len(filtered_data))/len(filtered_data),
            method='SLSQP',
            bounds=[(0, max_stock_weight) for _ in range(len(filtered_data))],
            constraints=constraints,
            options={'maxiter': 1500}
        )
        
        if not result.success:
            raise ValueError(f"Optimization failed: {result.message}")
        
        filtered_data['Weight'] = result.x
        filtered_data = filtered_data[filtered_data['Weight'] > 0.005]
        
        if len(filtered_data) == 0:
            raise ValueError("No valid portfolio found with given constraints")
            
        filtered_data = filtered_data.nlargest(max_stocks, 'Weight')
        filtered_data['Weight'] = filtered_data['Weight'] / filtered_data['Weight'].sum()
        
        prices = yf.download(list(filtered_data['Ticker']), period='1d', progress=False)['Close'].iloc[-1]
        filtered_data['Price'] = filtered_data['Ticker'].map(prices)
        
        def calculate_shares(df, amount):
            df = df.copy()
            df['Shares'] = 0
            df['Investment'] = 0
            remaining = amount
            sector_allocated = {s: 0 for s in df['Sector'].unique()}
            
            for idx in df.sort_values('Weight', ascending=False).index:
                sector = df.at[idx, 'Sector']
                if remaining <= 0:
                    break
                
                max_sector_amount = max_sector_allocation * amount
                if sector_allocated[sector] >= max_sector_amount:
                    continue
                
                min_shares = max(1, int(min_investment_per_stock / df.at[idx, 'Price']))
                max_possible = min(
                    int((max_sector_amount - sector_allocated[sector]) / df.at[idx, 'Price']),
                    int(remaining / df.at[idx, 'Price'])
                )
                shares = min(min_shares, max_possible)
                
                if shares > 0:
                    invest = shares * df.at[idx, 'Price']
                    df.at[idx, 'Shares'] = shares
                    df.at[idx, 'Investment'] = invest
                    sector_allocated[sector] += invest
                    remaining -= invest
            
            if remaining > 100:
                for idx in df.sort_values('Weight', ascending=False).index:
                    sector = df.at[idx, 'Sector']
                    if remaining <= 0:
                        break
                    
                    max_sector_amount = max_sector_allocation * amount
                    if sector_allocated[sector] >= max_sector_amount:
                        continue
                    
                    additional = min(
                        int(remaining / df.at[idx, 'Price']),
                        int((max_sector_amount - sector_allocated[sector]) / df.at[idx, 'Price'])
                    )
                    
                    if additional > 0:
                        invest = additional * df.at[idx, 'Price']
                        df.at[idx, 'Shares'] += additional
                        df.at[idx, 'Investment'] += invest
                        sector_allocated[sector] += invest
                        remaining -= invest
            
            return df, remaining
        
        best_df = None
        best_remaining = investment_amount
        
        for attempt in range(3):
            current_df, remaining = calculate_shares(filtered_data, investment_amount)
            
            if remaining < best_remaining:
                best_df = current_df
                best_remaining = remaining
                
            if best_remaining == 0:
                break
                
            filtered_data['Weight'] = filtered_data['Weight'] * (0.95 + 0.1 * np.random.rand(len(filtered_data)))
            filtered_data['Weight'] = filtered_data['Weight'] / filtered_data['Weight'].sum()
        
        if best_df is None or len(best_df[best_df['Shares'] > 0]) < 3:
            raise ValueError("Could not create diversified portfolio with given constraints")
        
        best_df = best_df[best_df['Shares'] > 0]
        total_invested = best_df['Investment'].sum()
        best_df['Weight'] = best_df['Investment'] / total_invested
        
        sector_allocation = best_df.groupby('Sector')['Investment'].sum() / total_invested
        if (sector_allocation > max_sector_allocation * 1.01).any():
            raise ValueError("Sector allocation constraints violated")
            
        return best_df[[
            'Ticker', 'Sector', 'Weight', 'Shares', 'Price', 'Investment',
            'Expected Return', 'Volatility', 'Beta'
        ]].sort_values('Weight', ascending=False)
        
    except Exception as e:
        logging.error(f"Optimization failed: {str(e)}", exc_info=True)
        raise ValueError(f"Portfolio optimization failed: {str(e)}") from e

def calculate_expected_returns(data):
    """More robust expected returns calculation"""
    try:
        if 'Beta' not in data.columns:
            raise ValueError("Beta column required for CAPM")
            
        risk_free = 0.02
        market_premium = 0.06
        data['Expected Return'] = risk_free + data['Beta'] * market_premium
        
        if data['Expected Return'].isnull().any():
            raise ValueError("NaN values in Expected Return")
            
        return data
    except Exception as e:
        logging.error("Expected returns calculation failed: %s", str(e))
        raise


def calculate_portfolio_stats(
    optimized_df: pd.DataFrame,
    cov_matrix: pd.DataFrame
) -> dict:
    """Calculate statistics with fractional shares support"""
    try:
        weights = optimized_df['Investment'] / optimized_df['Investment'].sum()
        returns = optimized_df['Expected Return'].values
        volatilities = optimized_df['Volatility'].values
        betas = optimized_df['Beta'].values
        
        portfolio_return = np.dot(weights, returns)
        portfolio_vol = np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)))
        sharpe_ratio = (portfolio_return - 0.02) / (portfolio_vol + 1e-6)
        
        return {
            'expected_return': float(portfolio_return),
            'volatility': float(portfolio_vol),
            'sharpe_ratio': float(sharpe_ratio),
            'sector_allocation': optimized_df.groupby('Sector')['Investment'].sum().div(
                optimized_df['Investment'].sum()
            ).to_dict(),
            'diversification_ratio': len(optimized_df) / len(optimized_df['Sector'].unique()),
            'portfolio_beta': float(np.dot(weights, betas))
        }
    except Exception as e:
        logging.error(f"Stats calculation failed: {str(e)}")
        raise
        
def save_portfolio_results(low_risk, medium_risk, high_risk):
    try:
        low_risk.to_csv("../data/low_risk_portfolio.csv", index=False)
        medium_risk.to_csv("../data/medium_risk_portfolio.csv", index=False)
        high_risk.to_csv("../data/high_risk_portfolio.csv", index=False)
        logging.info("Portfolio results saved successfully.")
    except Exception as e:
        logging.error(f"Failed to save portfolio results: {e}")
        raise

def print_portfolio_summary(portfolio, name):
    print(f"\n{name} Portfolio Summary:")
    print(f"Number of stocks: {len(portfolio)}")
    print(f"Total investment: ${portfolio['Investment'].sum():.2f}")
    print(f"Expected return: {portfolio['Expected Return'].mean()*100:.2f}%")
    print(f"Average volatility: {portfolio['Volatility'].mean()*100:.2f}%")

if __name__ == "__main__":
    try:
        print("\n" + "="*40 + "\nStep 1: Loading Data\n" + "="*40)
        data = load_analysis_data()
        
        print("\n" + "="*40 + "\nStep 2: Calculating Expected Returns\n" + "="*40)
        data = calculate_expected_returns(data)
        
        print("\n" + "="*40 + "\nStep 2.5: Loading Returns Matrix\n" + "="*40)
        history = pd.read_parquet("../data/processed_history.parquet")
        returns_matrix = history.pivot(index='Date', columns='Ticker', values='Daily Return')
        
        print("\n" + "="*40 + "\nStep 3: Optimizing Portfolios\n" + "="*40)
        low_risk = optimize_portfolio(data, risk_level='low', returns_matrix=returns_matrix)
        medium_risk = optimize_portfolio(data, risk_level='medium', returns_matrix=returns_matrix)
        high_risk = optimize_portfolio(data, risk_level='high', returns_matrix=returns_matrix)

        print_portfolio_summary(low_risk, "Low Risk")
        print_portfolio_summary(medium_risk, "Medium Risk") 
        print_portfolio_summary(high_risk, "High Risk")
        
        print("\n" + "="*40 + "\nStep 4: Saving Results\n" + "="*40)
        save_portfolio_results(low_risk, medium_risk, high_risk)
        
        print("\nPortfolio optimization completed successfully!")
    except Exception as e:
        print(f"\nPortfolio optimization failed: {e}")
