import streamlit as st
import pandas as pd
import plotly.express as px
import requests
from datetime import datetime
import time
from frontend.navigation import go_to_onboarding, go_to_news
import os

def show_main_app():
    st.set_page_config(
        page_title="Financial Investment Assistant",
        page_icon="📈",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    API_URL = os.getenv("BACKEND_API_URL", "http://127.0.0.1:8000")

    st.markdown("""
    <style>
       .welcome-header {
        font-size: 2rem !important;
        font-weight: 700 !important;  /* Added bold */
        margin-bottom: 0.5rem;
        }
        .welcome-subheader {
            color: #666;
            margin-bottom: 1.5rem;
        }
        .recommendation-box {
            background-color: #f8f9fa;
            border-radius: 10px;
            padding: 20px;
            margin-bottom: 20px;
            border-left: 5px solid #4CAF50;
        }
        .recommendation-header {
            font-size: 1.2rem;
            font-weight: bold;
            margin-bottom: 10px;
        }
        .recommendation-item {
            margin-bottom: 8px;
        }
        .rationale-box {
            background-color: #f0f2f6;
            border-radius: 8px;
            padding: 15px;
            margin-top: 15px;
        }
        .stNumberInput [data-baseweb=input], 
        .stRadio [data-baseweb=radio] {
            background-color: #f0f2f6;
        }
        .stButton button {
            width: 100%;
            background-color: #4CAF50;
            color: white;
            font-weight: bold;
        }
        .metric-card {
            background-color: #f0f2f6;
            border-radius: 8px;
            padding: 15px;
            margin-bottom: 15px;
        }
        @media (max-width: 600px) {
            .stMetric { padding: 10px !important; }
            .stDataFrame { font-size: 14px; }
        }
    </style>
    """, unsafe_allow_html=True)

    def get_optimized_portfolio(investment, risk):
        try:
            if investment < 3000:
                raise ValueError("💡 Minimum recommended investment is $3,000 for proper diversification")
                
            with st.spinner("Optimizing your portfolio..."):
                start_time = time.time()
                
                response = requests.post(
                    f"{API_URL}/optimize-portfolio",
                    json={
                        "risk_level": risk,
                        "investment_amount": investment,
                        "max_sector_allocation": 0.3,
                        "max_stock_weight": 0.1
                    },
                    timeout=15
                )
                
                if response.status_code == 200:
                    processing_time = time.time() - start_time
                    st.toast(f"Portfolio generated in {processing_time:.1f} seconds!", icon="✅")
                    return response.json()
                else:
                    error_detail = response.json().get('detail', 'Unknown error occurred')
                    if "Minimum recommended investment" in error_detail:
                        raise ValueError("💡 " + error_detail)
                    else:
                        raise ValueError(f"⚠️ Portfolio optimization failed: {error_detail}")
                    
        except requests.exceptions.RequestException as e:
            raise ValueError(f"🔌 Connection error: Could not reach the optimization service")
        except ValueError as e:
            raise
        except Exception as e:
            raise ValueError(f"❌ An unexpected error occurred: {str(e)}")

    if 'risk_level' not in st.session_state:
        st.session_state.risk_level = "medium"
    if 'portfolio_data' not in st.session_state:
        st.session_state.portfolio_data = None
    if 'last_optimized' not in st.session_state:
        st.session_state.last_optimized = None
    if 'current_risk_level' not in st.session_state:
        st.session_state.current_risk_level = "medium"

    if 'user_profile' in st.session_state:
        user_profile = st.session_state.user_profile
        
        st.markdown(
            f'<div class="welcome-header">Welcome back, {user_profile["name"].split()[0]}!</div>', 
            unsafe_allow_html=True
        )
        st.markdown(
            '<div class="welcome-subheader">Your personalized investment assistant</div>', 
            unsafe_allow_html=True
        )
        
        with st.container():
            st.markdown("""
            <div class="recommendation-box">
                <div class="recommendation-header">Your Personalized Recommendation</div>
                <div class="recommendation-item"><strong>Investment Amount:</strong> ${:,.0f}</div>
                <div class="recommendation-item"><strong>Risk Level:</strong> {}</div>
                <div class="recommendation-item"><strong>Strategy:</strong> {}</div>
                <div class="rationale-box">
                    <strong>Why this fits you:</strong><br>{}
                </div>
            </div>
            """.format(
                user_profile['suggested_investment'],
                user_profile['suggested_risk'].capitalize(),
                user_profile['description'],
                user_profile['rationale']
            ), unsafe_allow_html=True)
    else:
        st.title("📈 Financial Investment Assistant")

    st.markdown("""
    Optimize your stock portfolio based on risk tolerance and investment amount.  
    Our algorithm uses Modern Portfolio Theory to maximize returns for your selected risk level.
    """)

    if 'user_profile' in st.session_state and st.session_state.portfolio_data is None:
        with st.spinner("Building your initial recommended portfolio..."):
            try:
                st.session_state.portfolio_data = get_optimized_portfolio(
                    st.session_state.user_profile['suggested_investment'],
                    st.session_state.user_profile['suggested_risk']
                )
                st.session_state.current_risk_level = st.session_state.user_profile['suggested_risk']
                st.session_state.last_optimized = datetime.now().strftime("%Y-%m-%d %H:%M")
                st.rerun()
            except Exception as e:
                st.error(f"Couldn't generate initial portfolio: {str(e)}")

    with st.sidebar:
        if st.button("← Back to Onboarding", type="primary"):
            go_to_onboarding()
        
        st.header("⚙️ Investment Parameters")
        
        default_amount = (
            st.session_state.user_profile['suggested_investment'] 
            if 'user_profile' in st.session_state 
            else 10000
        )
        default_risk = (
            st.session_state.user_profile['suggested_risk'].title()
            if 'user_profile' in st.session_state
            else "Medium"
        )
        
        investment_amount = st.number_input(
            "Amount to Invest ($)", 
            min_value=1000, 
            max_value=10000000,
            value=min(int(default_amount), 10000000),
            step=1000,
            help="Minimum $3,000 recommended for proper diversification"
        )
        
        risk_level = st.radio(
            "Risk Level",
            options=["Low", "Medium", "High"],
            index=["Low", "Medium", "High"].index(default_risk),
            help="""\
            Low: Conservative portfolio (lower volatility)  
            Medium: Balanced risk/return  
            High: Aggressive growth (higher volatility)"""
        )
        st.session_state.risk_level = risk_level.lower()
        
        if st.button("✨ Optimize Portfolio", type="primary"):
            try:
                st.session_state.portfolio_data = get_optimized_portfolio(
                    investment_amount,
                    st.session_state.risk_level
                )
                st.session_state.current_risk_level = st.session_state.risk_level
                st.session_state.last_optimized = datetime.now().strftime("%Y-%m-%d %H:%M")
                st.rerun()
            except ValueError as e:
                st.warning(str(e))
            except Exception as e:
                st.error(f"An error occurred: {str(e)}")
        
        st.divider()
        st.markdown("""
        **How it works:**
        1. Set your investment amount
        2. Choose risk tolerance
        3. Get optimized portfolio
        4. Review and adjust as needed
        """)

        st.markdown("---")
        if st.button("📰 Finance News", type="secondary", use_container_width=True):
            go_to_news()

    if st.session_state.portfolio_data:
        portfolio_data = st.session_state.portfolio_data
        stats = portfolio_data['statistics']
        portfolio_df = pd.DataFrame(portfolio_data['portfolio'])
        
        st.subheader("📊 Portfolio Performance")
        
        risk_emoji = {
            "low": ("🟢", "Conservative (Capital Preservation)"),
            "medium": ("🟡", "Balanced (Growth & Stability)"), 
            "high": ("🔴", "Aggressive (Maximum Growth)")
        }
        emoji, description = risk_emoji[st.session_state.current_risk_level]
        
        cols = st.columns([3,2,2,2,3])
        cols[0].markdown(f"**Risk Level:** {emoji} {st.session_state.current_risk_level.capitalize()}") 
        cols[0].caption(f"*{description}*")
        if st.session_state.last_optimized:
            cols[-1].caption(f"Last optimized: {st.session_state.last_optimized}")
        
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Expected Return", f"{stats['expected_return']*100:.2f}%", help="Annualized expected return")
        col2.metric("Volatility", f"{stats['volatility']*100:.2f}%", help="Annualized standard deviation of returns")
        col3.metric("Sharpe Ratio", f"{stats['sharpeRatio']:.2f}", help="Risk-adjusted return (higher is better)")
        col4.metric("Portfolio Beta", f"{stats['portfolio_beta']:.2f}", help="Sensitivity to market movements")
        
        tab1, tab2, tab3 = st.tabs(["📋 Portfolio Allocation", "📈 Risk Analysis", "💡 Insights"])
        
        with tab1:
            st.subheader("Sector Allocation")
            fig = px.pie(
                names=list(stats['sector_allocation'].keys()),
                values=list(stats['sector_allocation'].values()),
                title="Sector Distribution",
                hole=0.3,
                color_discrete_sequence=px.colors.qualitative.Pastel
            )
            fig.update_traces(textposition='inside', textinfo='percent+label')
            st.plotly_chart(fig, use_container_width=True)
            
            st.subheader("Portfolio Holdings")
            holdings_df = portfolio_df[['Ticker', 'Sector', 'Shares', 'Price', 'Investment', 'Weight']].sort_values('Weight', ascending=False)
            holdings_df['% of Portfolio'] = holdings_df['Weight'] * 100
            
            st.dataframe(
                holdings_df.style.format({
                    'Weight': '{:.1%}',
                    'Price': '${:.2f}',
                    'Investment': '${:,.2f}',
                    '% of Portfolio': '{:.1f}%'
                }).applymap(lambda x: 'font-weight: bold' if x == holdings_df['Weight'].max() else '', 
                        subset=['Weight']),
                use_container_width=True,
                hide_index=True,
                column_order=['Ticker', 'Sector', 'Investment', '% of Portfolio', 'Shares', 'Price']
            )
            
            csv = portfolio_df.to_csv(index=False)
            st.download_button(
                label="📥 Export Portfolio as CSV",
                data=csv,
                file_name=f"portfolio_{st.session_state.current_risk_level}_{datetime.now().date()}.csv",
                mime="text/csv"
            )
        
        with tab2:
            st.subheader("Risk-Return Profile")
            scatter_fig = px.scatter(
                portfolio_df,
                x='Volatility',
                y='Expected Return',
                color='Sector',
                size='Investment',
                hover_name='Ticker',
                hover_data=['Beta'],
                title="Risk vs Return by Stock",
                template='plotly_white'
            )
            scatter_fig.update_traces(
                hovertemplate="<b>%{hovertext}</b><br>Return: %{y:.2%}<br>Risk: %{x:.2%}<br>Investment: $%{marker.size:,}"
            )
            scatter_fig.add_hline(y=0.08, line_dash="dot", annotation_text="Market Benchmark (8%)")
            scatter_fig.update_layout(
                xaxis_title="Volatility (Risk)",
                yaxis_title="Expected Return"
            )
            st.plotly_chart(scatter_fig, use_container_width=True)
            
            st.subheader("Beta Distribution")
            beta_fig = px.histogram(
                portfolio_df,
                x='Beta',
                nbins=10,
                title="Beta Value Distribution",
                color_discrete_sequence=['#4CAF50'],
                opacity=0.8
            )
            beta_fig.update_layout(
                xaxis_title="Beta (Market Sensitivity)",
                yaxis_title="Number of Stocks",
                bargap=0.1
            )
            st.plotly_chart(beta_fig, use_container_width=True)
        
        with tab3:
            st.subheader("Portfolio Insights")
            
            if st.session_state.current_risk_level == "low":
                st.success("**Conservative Profile:** This portfolio focuses on stable, low-volatility stocks with consistent returns.")
                st.markdown("""
                - ✅ Lower sensitivity to market swings  
                - ✅ More stable returns over time  
                - ⚠️ Potentially lower long-term growth  
                """)
            elif st.session_state.current_risk_level == "high":
                st.warning("**Aggressive Profile:** This portfolio targets high-growth stocks with greater potential returns.")
                st.markdown("""
                - ✅ Higher growth potential  
                - ✅ Exposure to innovative sectors  
                - ⚠️ More susceptible to market volatility  
                """)
            else:
                st.info("**Balanced Profile:** This portfolio provides a mix of stability and growth opportunities.")
                st.markdown("""
                - ✅ Good balance of risk and return  
                - ✅ Diversified across sectors  
                - ⚠️ Moderate exposure to market movements  
                """)
            
            st.divider()
            st.subheader("Suggested Actions")
            
            top_sectors = pd.Series(stats['sector_allocation']).nlargest(3)
            overweight_sector = max(stats['sector_allocation'].items(), key=lambda x: x[1])
            
            if overweight_sector[1] > 0.35:
                st.warning(f"⚠️ {overweight_sector[0]} is {overweight_sector[1]:.0%} of portfolio (consider rebalancing)")
            
            col1, col2 = st.columns(2)
            col1.markdown("**Sector Focus:**")
            for sector, weight in top_sectors.items():
                col1.progress(int(weight * 100), f"{sector} ({weight:.1%})")
            
            col2.markdown("**Rebalancing Tips:**")
            col2.markdown("""
            - Consider quarterly rebalancing  
            - Review sector weights after earnings seasons  
            - Adjust based on changing market conditions  
            """)
            
    else:
        st.subheader("Your Optimized Portfolio")
        
        if st.session_state.portfolio_data is None:
            with st.expander("ℹ️ How to get started", expanded=True):
                st.markdown("""
                1. Set your investment amount in the sidebar (minimum $3,000 recommended)
                2. Choose your risk tolerance level
                3. Click "Optimize Portfolio" to generate recommendations
                """)
            
            st.subheader("Example Portfolio Metrics")
            cols = st.columns(4)
            cols[0].metric("Expected Return", "7.2%")
            cols[1].metric("Volatility", "18.0%")
            cols[2].metric("Sharpe Ratio", "0.36")
            cols[3].metric("Portfolio Beta", "0.92")
            
            st.subheader("Example Sector Allocation")
            sample_sectors = {
                "Technology": 0.35,
                "Healthcare": 0.22,
                "Financials": 0.18,
                "Consumer Cyclical": 0.15,
                "Energy": 0.10
            }
            fig = px.pie(
                names=list(sample_sectors.keys()),
                values=list(sample_sectors.values()),
                title="Sample Allocation",
                hole=0.3,
                color_discrete_sequence=px.colors.qualitative.Pastel
            )
            st.plotly_chart(fig, use_container_width=True)

    st.divider()
    st.caption("""
    © 2024 Financial Investment Assistant | Data from Yahoo Finance  
    """)

def main():
    show_main_app()

if __name__ == "__main__":
    main()
