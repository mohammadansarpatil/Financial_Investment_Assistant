from fastapi import FastAPI, HTTPException, status, Request
from pydantic import BaseModel, Field
import pandas as pd
import numpy as np
from typing import List, Dict
import yfinance as yf
import logging
import uvicorn
import warnings
from functools import lru_cache
from enum import Enum
from datetime import datetime
from utils import fetch_sp500_tickers, fetch_stock_data, save_stock_data
from preprocess import load_data, adjust_prices, align_dates, calculate_returns, clean_metadata, save_processed_data
from analysis import load_processed_data, calculate_volatility, calculate_beta
from portfolio_optimization import optimize_portfolio

logging.basicConfig(
    filename='../logs/fastapi.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=FutureWarning)

app = FastAPI()

class StockRequest(BaseModel):
    tickers: List[str] = Field(..., min_items=1, max_items=500)
    min_market_cap: float = Field(5e9, gt=1e6, description="Minimum $1M market cap")
    min_volume: float = Field(1e6, gt=1e3, description="Minimum 1,000 average volume")
    period: str = Field("1y", pattern="^(1y|2y|5y|10y)$")

class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

class PortfolioRequest(BaseModel):
    risk_level: RiskLevel
    investment_amount: float = Field(..., gt=500, le=1e9, description="Minimum $500 investment")
    max_sector_allocation: float = Field(0.3, gt=0.05, le=0.5)
    max_stock_weight: float = Field(0.1, gt=0.01, le=0.2)

class RiskMetricsRequest(BaseModel):
    risk_level: RiskLevel

class RiskMetric(BaseModel):
    ticker: str
    volatility: float
    beta: float

class RiskMetricsResponse(BaseModel):
    volatility: List[RiskMetric]
    beta: List[RiskMetric]

class PortfolioItem(BaseModel):
    ticker: str = Field(..., alias="Ticker")
    sector: str = Field(..., alias="Sector")
    weight: float = Field(..., alias="Weight", ge=0, le=1)
    shares: float = Field(..., alias="Shares", ge=0)
    price: float = Field(..., alias="Price", gt=0)
    investment: float = Field(..., alias="Investment", ge=0)
    expected_return: float = Field(..., alias="Expected Return")
    volatility: float = Field(..., alias="Volatility", ge=0)
    beta: float = Field(..., alias="Beta")

class PortfolioStatistics(BaseModel):
    expected_return: float
    volatility: float
    sharpe_ratio: float = Field(..., alias="sharpeRatio")
    sector_allocation: Dict[str, float]
    diversification_ratio: float
    portfolio_beta: float

class PortfolioMetadata(BaseModel):
    risk_level: str
    investment_amount: float
    max_sector_allocation: float
    max_stock_weight: float
    generated_at: str
    stocks_count: int
    total_investment: float
    min_investment_per_stock: float

class PortfolioResponse(BaseModel):
    portfolio: List[PortfolioItem]
    statistics: PortfolioStatistics
    metadata: PortfolioMetadata

@lru_cache(maxsize=1)
def get_returns_matrix():
    history, _ = load_processed_data()
    return history.pivot_table(
        index='Date', columns='Ticker', values='Daily Return', aggfunc='mean'
    ).dropna(axis=1, how='all')

def calculate_portfolio_stats(optimized_df: pd.DataFrame, cov_matrix: pd.DataFrame) -> dict:
    """Calculate comprehensive portfolio statistics with safety checks"""
    try:
        weights = optimized_df['Weight'].values
        returns = optimized_df['Expected Return'].values
        betas = optimized_df['Beta'].values
        
        portfolio_return = max(0, np.dot(weights, returns))
        portfolio_vol = np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)))
        sharpe_ratio = (portfolio_return - 0.02) / (portfolio_vol + 1e-6)
        
        return {
            'expected_return': float(portfolio_return),
            'volatility': float(portfolio_vol),
            'sharpeRatio': float(sharpe_ratio),
            'sector_allocation': optimized_df.groupby('Sector')['Weight'].sum().to_dict(),
            'diversification_ratio': len(optimized_df) / len(optimized_df['Sector'].unique()),
            'portfolio_beta': float(np.dot(weights, betas))
        }
    except Exception as e:
        logging.error(f"Stats calculation error: {e}")
        raise ValueError("Failed to calculate portfolio statistics")

@app.get("/")
async def root():
    return {"message": "Financial Investment Assistant API"}

@app.get("/health")
async def health_check():
    try:
        history, metadata = load_processed_data()
        return {
            "status": "healthy",
            "data_stats": {
                "history_records": len(history),
                "metadata_records": len(metadata),
                "oldest_date": str(history['Date'].min()),
                "newest_date": str(history['Date'].max())
            }
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Service unhealthy: {str(e)}"
        )

@app.post("/stocks")
async def get_stocks(request: StockRequest):
    try:
        stock_data = fetch_stock_data(
            request.tickers,
            request.min_market_cap,
            request.min_volume,
            request.period
        )
        save_stock_data(stock_data)
        return {"message": "Stock data fetched and saved successfully."}
    except Exception as e:
        logging.error(f"Error fetching stock data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@app.post("/risk-metrics", response_model=RiskMetricsResponse)
async def get_risk_metrics(request: RiskMetricsRequest):
    try:
        history, _ = load_processed_data()
        volatility = calculate_volatility(history)
        beta = calculate_beta(history)
        
        return {
            "volatility": [{"ticker": row['Ticker'], "volatility": row['Volatility']} 
                          for _, row in volatility.iterrows()],
            "beta": [{"ticker": row['Ticker'], "beta": row['Beta']} 
                    for _, row in beta.iterrows()]
        }
    except Exception as e:
        logging.error(f"Error calculating risk metrics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e))

@app.post("/optimize-portfolio", response_model=PortfolioResponse)
async def get_optimized_portfolio(request: PortfolioRequest):
    """Optimize portfolio based on risk tolerance and constraints"""
    try:
        if request.investment_amount < 3000:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Minimum recommended investment is $3000"
            )

        history, metadata = load_processed_data()
        if history.empty or metadata.empty:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No processed data available"
            )

        volatility = calculate_volatility(history)
        beta = calculate_beta(history)
        
        risk_data = (
            volatility.merge(beta, on='Ticker')
            .merge(metadata[['Ticker', 'Sector', 'Market Cap']], on='Ticker')
            .dropna(subset=['Volatility', 'Beta', 'Sector'])
        )
        
        if len(risk_data) < 10:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Insufficient stocks for optimization"
            )

        returns_matrix = get_returns_matrix()
        
        optimized = optimize_portfolio(
            risk_data=risk_data,
            risk_level=request.risk_level.value,
            investment_amount=request.investment_amount,
            returns_matrix=returns_matrix,
            max_sector_allocation=request.max_sector_allocation,
            max_stock_weight=request.max_stock_weight,
            min_investment_per_stock=100
        )
        
        cov_matrix = returns_matrix[optimized['Ticker']].cov() * 252
        stats = calculate_portfolio_stats(optimized, cov_matrix)

        return {
            "portfolio": optimized.to_dict(orient="records"),
            "statistics": stats,
            "metadata": {
                "risk_level": request.risk_level.value,
                "investment_amount": request.investment_amount,
                "max_sector_allocation": request.max_sector_allocation,
                "max_stock_weight": request.max_stock_weight,
                "generated_at": datetime.now().isoformat(),
                "stocks_count": len(optimized),
                "total_investment": float(optimized['Investment'].sum()),
                "min_investment_per_stock": 100
            }
        }

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logging.error(f"Unexpected error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred"
        )

if __name__ == "__main__":
    uvicorn.run(
        app, 
        host="0.0.0.0", 
        port=8000,
        timeout_keep_alive=30
    )