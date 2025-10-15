"""
Web dashboard using Dash for the KuCoin Futures Trading Bot
"""
import dash
from dash import dcc, html, Input, Output, State, dash_table
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
from datetime import datetime
import time

from .data import data_manager
from .engine import engine
from .broker import broker
from .rl import agent
from . import config

# Global variables for main app state
RUNNING = False
current_symbol = None

def create_app():
    """Create and configure the Dash app"""
    app = dash.Dash(__name__)
    app.title = "KuCoin Futures Trading Bot"
    
    # Define the layout
    app.layout = html.Div([
        # Header
        html.Div([
            html.H1("KuCoin Futures Trading Bot", className="header-title"),
            html.Div([
                html.Span("Live Trading" if config.LIVE_TRADING else "Paper Trading", 
                         className="trading-mode live" if config.LIVE_TRADING else "trading-mode paper"),
                html.Span(f"Risk: {config.RISK_PER_TRADE*100:.1f}%", className="risk-info")
            ], className="header-info")
        ], className="header"),
        
        # Control Panel
        html.Div([
            html.Div([
                html.Button("Start Trading", id="start-btn", n_clicks=0, className="btn start-btn"),
                html.Button("Stop Trading", id="stop-btn", n_clicks=0, className="btn stop-btn"),
                html.Span("Stopped", id="status-indicator", className="status stopped")
            ], className="controls"),
            
            html.Div([
                html.Label("Symbol:"),
                dcc.Dropdown(
                    id="symbol-dropdown",
                    options=[],
                    value=None,
                    className="symbol-dropdown"
                )
            ], className="symbol-selector")
        ], className="control-panel"),
        
        # Main Content
        html.Div([
            # Left Column - Chart
            html.Div([
                html.H3("Price Chart", className="section-title"),
                dcc.Graph(id="price-chart", className="chart")
            ], className="chart-section"),
            
            # Right Column - Info Panels
            html.Div([
                # Account Info
                html.Div([
                    html.H4("Account", className="panel-title"),
                    html.Div(id="account-info", className="account-info")
                ], className="info-panel"),
                
                # Open Position
                html.Div([
                    html.H4("Open Position", className="panel-title"),
                    html.Div(id="position-info", className="position-info")
                ], className="info-panel"),
                
                # Recent Trades
                html.Div([
                    html.H4("Recent Trades", className="panel-title"),
                    html.Div(id="trades-table", className="trades-table")
                ], className="info-panel"),
                
                # RL Agent Stats
                html.Div([
                    html.H4("AI Agent", className="panel-title"),
                    html.Div(id="agent-stats", className="agent-stats")
                ], className="info-panel")
            ], className="info-section")
        ], className="main-content"),
        
        # Auto-refresh component
        dcc.Interval(
            id='interval-component',
            interval=2000,  # Update every 2 seconds
            n_intervals=0
        ),
        
        # Store for current symbol
        dcc.Store(id='current-symbol-store')
    ], className="app-container")
    
    # Add CSS styles
    app.index_string = '''
    <!DOCTYPE html>
    <html>
        <head>
            {%metas%}
            <title>{%title%}</title>
            {%favicon%}
            {%css%}
            <style>
                body { font-family: Arial, sans-serif; margin: 0; padding: 0; background-color: #f5f5f5; }
                .app-container { max-width: 1400px; margin: 0 auto; padding: 20px; }
                .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; border-radius: 10px; margin-bottom: 20px; }
                .header-title { margin: 0; font-size: 2em; }
                .header-info { margin-top: 10px; }
                .trading-mode { padding: 5px 10px; border-radius: 5px; margin-right: 15px; font-weight: bold; }
                .trading-mode.live { background-color: #e74c3c; }
                .trading-mode.paper { background-color: #27ae60; }
                .risk-info { background-color: rgba(255,255,255,0.2); padding: 5px 10px; border-radius: 5px; }
                .control-panel { background: white; padding: 20px; border-radius: 10px; margin-bottom: 20px; display: flex; justify-content: space-between; align-items: center; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
                .controls { display: flex; align-items: center; gap: 15px; }
                .btn { padding: 10px 20px; border: none; border-radius: 5px; cursor: pointer; font-weight: bold; transition: all 0.3s; }
                .start-btn { background-color: #27ae60; color: white; }
                .start-btn:hover { background-color: #219a52; }
                .stop-btn { background-color: #e74c3c; color: white; }
                .stop-btn:hover { background-color: #c0392b; }
                .status { padding: 5px 10px; border-radius: 5px; font-weight: bold; }
                .status.running { background-color: #27ae60; color: white; }
                .status.stopped { background-color: #95a5a6; color: white; }
                .symbol-selector { display: flex; align-items: center; gap: 10px; }
                .symbol-dropdown { min-width: 150px; }
                .main-content { display: flex; gap: 20px; }
                .chart-section { flex: 2; background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
                .info-section { flex: 1; display: flex; flex-direction: column; gap: 15px; }
                .info-panel { background: white; padding: 15px; border-radius: 10px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
                .section-title, .panel-title { margin: 0 0 15px 0; color: #2c3e50; }
                .chart { height: 500px; }
                .account-info, .position-info, .agent-stats { font-size: 14px; }
                .trades-table { max-height: 200px; overflow-y: auto; }
                .metric { display: flex; justify-content: space-between; margin-bottom: 8px; }
                .metric-label { font-weight: bold; }
                .metric-value { color: #2c3e50; }
                .positive { color: #27ae60; }
                .negative { color: #e74c3c; }
                @media (max-width: 1024px) {
                    .main-content { flex-direction: column; }
                    .control-panel { flex-direction: column; gap: 15px; align-items: stretch; }
                }
            </style>
        </head>
        <body>
            {%app_entry%}
            <footer>
                {%config%}
                {%scripts%}
                {%renderer%}
            </footer>
        </body>
    </html>
    '''
    
    return app

def register_callbacks(app):
    """Register all Dash callbacks"""
    
    @app.callback(
        [Output('status-indicator', 'children'),
         Output('status-indicator', 'className')],
        [Input('start-btn', 'n_clicks'),
         Input('stop-btn', 'n_clicks')]
    )
    def update_trading_status(start_clicks, stop_clicks):
        """Handle start/stop button clicks"""
        global RUNNING
        
        ctx = dash.callback_context
        if not ctx.triggered:
            return "Stopped", "status stopped"
        
        button_id = ctx.triggered[0]['prop_id'].split('.')[0]
        
        if button_id == 'start-btn' and start_clicks > 0:
            RUNNING = True
            engine.start()
            return "Running", "status running"
        elif button_id == 'stop-btn' and stop_clicks > 0:
            RUNNING = False
            engine.stop()
            return "Stopped", "status stopped"
        
        return "Stopped", "status stopped"
    
    @app.callback(
        Output('symbol-dropdown', 'options'),
        [Input('interval-component', 'n_intervals')]
    )
    def update_symbol_options(n):
        """Update symbol dropdown options"""
        if engine.symbols:
            return [{'label': symbol, 'value': symbol} for symbol in engine.symbols]
        return []
    
    @app.callback(
        Output('current-symbol-store', 'data'),
        [Input('symbol-dropdown', 'value')]
    )
    def store_current_symbol(selected_symbol):
        """Store the currently selected symbol"""
        global current_symbol
        if selected_symbol:
            current_symbol = selected_symbol
        return selected_symbol
    
    @app.callback(
        Output('price-chart', 'figure'),
        [Input('interval-component', 'n_intervals'),
         Input('current-symbol-store', 'data')]
    )
    def update_chart(n, selected_symbol):
        """Update price chart"""
        if not selected_symbol or selected_symbol not in engine.symbols:
            # Return empty chart
            fig = go.Figure()
            fig.update_layout(
                title="Select a symbol to view chart",
                xaxis_title="Time",
                yaxis_title="Price",
                template="plotly_white"
            )
            return fig
        
        # Get OHLCV data
        bars = data_manager.get_bars(selected_symbol, 100)
        
        if not bars:
            fig = go.Figure()
            fig.update_layout(
                title=f"No data available for {selected_symbol}",
                template="plotly_white"
            )
            return fig
        
        # Convert to DataFrame
        df = pd.DataFrame(bars, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['datetime'] = pd.to_datetime(df['timestamp'], unit='s')
        
        # Create candlestick chart
        fig = go.Figure(data=go.Candlestick(
            x=df['datetime'],
            open=df['open'],
            high=df['high'],
            low=df['low'],
            close=df['close'],
            name=selected_symbol
        ))
        
        # Add moving average
        if len(df) >= 10:
            df['ma10'] = df['close'].rolling(window=10).mean()
            fig.add_trace(go.Scatter(
                x=df['datetime'],
                y=df['ma10'],
                mode='lines',
                name='MA(10)',
                line=dict(color='orange', width=1)
            ))
        
        # Mark current position if exists
        position = engine.open_positions.get(selected_symbol)
        if position:
            entry_time = pd.to_datetime(position['timestamp'], unit='s')
            entry_price = position['entry_price']
            
            # Add entry point
            fig.add_trace(go.Scatter(
                x=[entry_time],
                y=[entry_price],
                mode='markers',
                name=f"Entry ({position['side']})",
                marker=dict(
                    color='green' if position['side'] == 'BUY' else 'red',
                    size=10,
                    symbol='triangle-up' if position['side'] == 'BUY' else 'triangle-down'
                )
            ))
            
            # Add stop loss and take profit lines
            fig.add_hline(
                y=position.get('stop_loss', 0),
                line_dash="dash",
                line_color="red",
                annotation_text="Stop Loss"
            )
            fig.add_hline(
                y=position.get('take_profit', 0),
                line_dash="dash",
                line_color="green",
                annotation_text="Take Profit"
            )
        
        fig.update_layout(
            title=f"{selected_symbol} Price Chart",
            xaxis_title="Time",
            yaxis_title="Price",
            template="plotly_white",
            showlegend=True,
            height=500
        )
        
        return fig
    
    @app.callback(
        Output('account-info', 'children'),
        [Input('interval-component', 'n_intervals')]
    )
    def update_account_info(n):
        """Update account information"""
        if not broker:
            return html.Div("Broker not initialized")
        
        equity = broker.get_equity()
        stats = engine.get_stats()
        
        return html.Div([
            html.Div([
                html.Span("Equity:", className="metric-label"),
                html.Span(f"${equity:,.2f}", className="metric-value")
            ], className="metric"),
            html.Div([
                html.Span("Total Trades:", className="metric-label"),
                html.Span(f"{stats['total_trades']}", className="metric-value")
            ], className="metric"),
            html.Div([
                html.Span("Win Rate:", className="metric-label"),
                html.Span(f"{stats['win_rate']:.1f}%", className="metric-value")
            ], className="metric"),
            html.Div([
                html.Span("Total PnL:", className="metric-label"),
                html.Span(f"${stats['total_pnl']:.2f}", 
                         className=f"metric-value {'positive' if stats['total_pnl'] > 0 else 'negative'}")
            ], className="metric")
        ])
    
    @app.callback(
        Output('position-info', 'children'),
        [Input('interval-component', 'n_intervals'),
         Input('current-symbol-store', 'data')]
    )
    def update_position_info(n, selected_symbol):
        """Update position information"""
        if not selected_symbol:
            return html.Div("Select a symbol")
        
        positions = engine.get_open_positions()
        position = positions.get(selected_symbol)
        
        if not position:
            return html.Div("No open position")
        
        unrealized_pnl = position.get('unrealized_pnl', 0)
        current_price = position.get('current_price', 0)
        
        return html.Div([
            html.Div([
                html.Span("Side:", className="metric-label"),
                html.Span(position['side'], className="metric-value")
            ], className="metric"),
            html.Div([
                html.Span("Size:", className="metric-label"),
                html.Span(f"{position['size']}", className="metric-value")
            ], className="metric"),
            html.Div([
                html.Span("Entry:", className="metric-label"),
                html.Span(f"{position['entry_price']:.4f}", className="metric-value")
            ], className="metric"),
            html.Div([
                html.Span("Current:", className="metric-label"),
                html.Span(f"{current_price:.4f}", className="metric-value")
            ], className="metric"),
            html.Div([
                html.Span("Unrealized PnL:", className="metric-label"),
                html.Span(f"${unrealized_pnl:.2f}", 
                         className=f"metric-value {'positive' if unrealized_pnl > 0 else 'negative'}")
            ], className="metric"),
            html.Div([
                html.Span("Stop Loss:", className="metric-label"),
                html.Span(f"{position.get('stop_loss', 0):.4f}", className="metric-value")
            ], className="metric"),
            html.Div([
                html.Span("Take Profit:", className="metric-label"),
                html.Span(f"{position.get('take_profit', 0):.4f}", className="metric-value")
            ], className="metric")
        ])
    
    @app.callback(
        Output('trades-table', 'children'),
        [Input('interval-component', 'n_intervals')]
    )
    def update_trades_table(n):
        """Update recent trades table"""
        trades = engine.get_trade_log(10)
        
        if not trades:
            return html.Div("No trades yet")
        
        # Convert to DataFrame for easier handling
        df = pd.DataFrame(trades)
        df['datetime'] = pd.to_datetime(df['timestamp'], unit='s').dt.strftime('%H:%M:%S')
        
        # Create table rows
        rows = []
        for _, trade in df.iterrows():
            pnl_class = "positive" if trade['pnl'] > 0 else "negative"
            rows.append(html.Tr([
                html.Td(trade['datetime']),
                html.Td(trade['symbol']),
                html.Td(trade['side']),
                html.Td(f"${trade['pnl']:.2f}", className=pnl_class)
            ]))
        
        return html.Table([
            html.Thead([
                html.Tr([
                    html.Th("Time"),
                    html.Th("Symbol"),
                    html.Th("Side"),
                    html.Th("PnL")
                ])
            ]),
            html.Tbody(rows)
        ], className="trades-table-content")
    
    @app.callback(
        Output('agent-stats', 'children'),
        [Input('interval-component', 'n_intervals')]
    )
    def update_agent_stats(n):
        """Update RL agent statistics"""
        if not agent:
            return html.Div("Agent not initialized")
        
        stats = agent.get_stats()
        
        return html.Div([
            html.Div([
                html.Span("Epsilon:", className="metric-label"),
                html.Span(f"{stats['epsilon']:.3f}", className="metric-value")
            ], className="metric"),
            html.Div([
                html.Span("Steps:", className="metric-label"),
                html.Span(f"{stats['step_count']:,}", className="metric-value")
            ], className="metric"),
            html.Div([
                html.Span("Memory:", className="metric-label"),
                html.Span(f"{stats['memory_size']:,}", className="metric-value")
            ], className="metric"),
            html.Div([
                html.Span("Device:", className="metric-label"),
                html.Span(stats['device'], className="metric-value")
            ], className="metric")
        ])

def create_dashboard():
    """Create and return the configured Dash app"""
    app = create_app()
    register_callbacks(app)
    return app