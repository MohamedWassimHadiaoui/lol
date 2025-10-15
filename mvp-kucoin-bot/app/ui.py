"""Web dashboard using Dash for the trading bot."""

import dash
from dash import dcc, html, Input, Output, State, callback_context
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import time
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

class TradingDashboard:
    """Dash web dashboard for the trading bot."""
    
    def __init__(self, config, data_manager, strategies, broker, engine):
        self.config = config
        self.data_manager = data_manager
        self.strategies = strategies
        self.broker = broker
        self.engine = engine
        
        # Initialize Dash app
        self.app = dash.Dash(__name__)
        self.app.title = "KuCoin Futures AI Trading Bot"
        
        # Global state
        self.selected_symbol = None
        self.refresh_interval = 2000  # 2 seconds
        
        self._setup_layout()
        self._setup_callbacks()
        
        logger.info("Trading Dashboard initialized")
    
    def _setup_layout(self):
        """Setup the dashboard layout."""
        self.app.layout = html.Div([
            # Header
            html.Div([
                html.H1("KuCoin Futures AI Trading Bot", 
                       style={'textAlign': 'center', 'color': '#2E86AB'}),
                html.Hr()
            ]),
            
            # Control Panel
            html.Div([
                html.Div([
                    html.Button('Start Trading', id='start-btn', n_clicks=0,
                               style={'backgroundColor': '#28a745', 'color': 'white', 
                                     'border': 'none', 'padding': '10px 20px', 
                                     'margin': '5px', 'borderRadius': '5px'}),
                    html.Button('Stop Trading', id='stop-btn', n_clicks=0,
                               style={'backgroundColor': '#dc3545', 'color': 'white', 
                                     'border': 'none', 'padding': '10px 20px', 
                                     'margin': '5px', 'borderRadius': '5px'}),
                ], style={'textAlign': 'center', 'margin': '20px'}),
                
                # Symbol Selection
                html.Div([
                    html.Label("Select Symbol:", style={'fontWeight': 'bold'}),
                    dcc.Dropdown(
                        id='symbol-dropdown',
                        placeholder="Select a symbol...",
                        style={'width': '200px', 'margin': '10px'}
                    )
                ], style={'textAlign': 'center', 'margin': '20px'}),
                
                # Status Display
                html.Div([
                    html.Div(id='status-display', 
                            style={'textAlign': 'center', 'fontSize': '18px', 
                                  'fontWeight': 'bold', 'margin': '20px'})
                ])
            ]),
            
            # Main Content
            html.Div([
                # Left Column - Chart and Performance
                html.Div([
                    # Price Chart
                    dcc.Graph(id='price-chart'),
                    
                    # Performance Stats
                    html.Div([
                        html.H3("Performance", style={'textAlign': 'center'}),
                        html.Div(id='performance-stats')
                    ], style={'margin': '20px'})
                ], style={'width': '70%', 'display': 'inline-block', 'verticalAlign': 'top'}),
                
                # Right Column - Positions and Trades
                html.Div([
                    # Current Position
                    html.Div([
                        html.H3("Current Position", style={'textAlign': 'center'}),
                        html.Div(id='position-card')
                    ], style={'margin': '20px'}),
                    
                    # Recent Trades
                    html.Div([
                        html.H3("Recent Trades", style={'textAlign': 'center'}),
                        html.Div(id='trades-table')
                    ], style={'margin': '20px'})
                ], style={'width': '30%', 'display': 'inline-block', 'verticalAlign': 'top'})
            ]),
            
            # Auto-refresh
            dcc.Interval(
                id='interval-component',
                interval=self.refresh_interval,
                n_intervals=0
            ),
            
            # Hidden div to store data
            html.Div(id='data-store', style={'display': 'none'})
        ])
    
    def _setup_callbacks(self):
        """Setup Dash callbacks."""
        
        @self.app.callback(
            [Output('start-btn', 'disabled'),
             Output('stop-btn', 'disabled'),
             Output('status-display', 'children')],
            [Input('start-btn', 'n_clicks'),
             Input('stop-btn', 'n_clicks')]
        )
        def update_controls(start_clicks, stop_clicks):
            """Update control buttons and status."""
            ctx = callback_context
            if not ctx.triggered:
                return False, True, "Ready to start trading"
            
            button_id = ctx.triggered[0]['prop_id'].split('.')[0]
            
            if button_id == 'start-btn':
                self.engine.start()
                return True, False, "Trading Started"
            elif button_id == 'stop-btn':
                self.engine.stop()
                return False, True, "Trading Stopped"
            
            return False, True, "Ready to start trading"
        
        @self.app.callback(
            Output('symbol-dropdown', 'options'),
            [Input('interval-component', 'n_intervals')]
        )
        def update_symbol_dropdown(n_intervals):
            """Update symbol dropdown options."""
            symbols = self.data_manager.symbols
            return [{'label': symbol, 'value': symbol} for symbol in symbols]
        
        @self.app.callback(
            Output('symbol-dropdown', 'value'),
            [Input('symbol-dropdown', 'options')]
        )
        def set_default_symbol(options):
            """Set default symbol when options are loaded."""
            if options and not self.selected_symbol:
                self.selected_symbol = options[0]['value']
                return options[0]['value']
            return self.selected_symbol
        
        @self.app.callback(
            [Output('price-chart', 'figure'),
             Output('performance-stats', 'children'),
             Output('position-card', 'children'),
             Output('trades-table', 'children')],
            [Input('interval-component', 'n_intervals'),
             Input('symbol-dropdown', 'value')]
        )
        def update_dashboard(n_intervals, selected_symbol):
            """Update all dashboard components."""
            if not selected_symbol:
                return self._empty_chart(), "No data", "No position", "No trades"
            
            self.selected_symbol = selected_symbol
            
            # Update chart
            chart_fig = self._create_price_chart(selected_symbol)
            
            # Update performance stats
            perf_stats = self._create_performance_stats()
            
            # Update position card
            position_card = self._create_position_card(selected_symbol)
            
            # Update trades table
            trades_table = self._create_trades_table()
            
            return chart_fig, perf_stats, position_card, trades_table
    
    def _create_price_chart(self, symbol: str) -> go.Figure:
        """Create candlestick chart for selected symbol."""
        try:
            bars = self.data_manager.get_all_bars(symbol)
            if not bars or len(bars) < 10:
                return self._empty_chart()
            
            # Convert to DataFrame
            df = pd.DataFrame(bars, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            
            # Create candlestick chart
            fig = go.Figure(data=go.Candlestick(
                x=df['timestamp'],
                open=df['open'],
                high=df['high'],
                low=df['low'],
                close=df['close'],
                name=symbol
            ))
            
            # Add moving averages
            if len(df) >= 10:
                df['ma10'] = df['close'].rolling(window=10).mean()
                fig.add_trace(go.Scatter(
                    x=df['timestamp'],
                    y=df['ma10'],
                    mode='lines',
                    name='MA(10)',
                    line=dict(color='orange', width=2)
                ))
            
            # Update layout
            fig.update_layout(
                title=f"{symbol} Price Chart",
                xaxis_title="Time",
                yaxis_title="Price",
                height=400,
                showlegend=True,
                template="plotly_white"
            )
            
            return fig
            
        except Exception as e:
            logger.error(f"Error creating chart for {symbol}: {e}")
            return self._empty_chart()
    
    def _empty_chart(self) -> go.Figure:
        """Create empty chart when no data is available."""
        fig = go.Figure()
        fig.update_layout(
            title="No Data Available",
            xaxis_title="Time",
            yaxis_title="Price",
            height=400,
            template="plotly_white"
        )
        return fig
    
    def _create_performance_stats(self) -> List:
        """Create performance statistics display."""
        try:
            stats = self.engine.get_performance_stats()
            
            return [
                html.Div([
                    html.P(f"Total Trades: {stats['total_trades']}"),
                    html.P(f"Win Rate: {stats['win_rate']:.1f}%"),
                    html.P(f"Total PnL: ${stats['total_pnl']:.2f}"),
                    html.P(f"Current Equity: ${stats['equity']:.2f}"),
                    html.P(f"Return: {stats['return_pct']:.2f}%")
                ], style={'textAlign': 'left', 'fontSize': '14px'})
            ]
            
        except Exception as e:
            logger.error(f"Error creating performance stats: {e}")
            return [html.P("Error loading performance data")]
    
    def _create_position_card(self, symbol: str) -> List:
        """Create current position display."""
        try:
            position = self.broker.get_position(symbol)
            if not position:
                return [html.P("No position", style={'textAlign': 'center', 'color': 'gray'})]
            
            current_price = self.data_manager.get_price(symbol)
            if not current_price:
                return [html.P("Price data unavailable", style={'textAlign': 'center', 'color': 'red'})]
            
            unrealized_pnl = self.engine.risk_manager.calculate_pnl(position, current_price)
            pnl_color = 'green' if unrealized_pnl >= 0 else 'red'
            
            return [
                html.Div([
                    html.P(f"Symbol: {position['symbol']}", style={'fontWeight': 'bold'}),
                    html.P(f"Side: {position['side']}"),
                    html.P(f"Size: {position['size']}"),
                    html.P(f"Entry: ${position['entry_price']:.4f}"),
                    html.P(f"Current: ${current_price:.4f}"),
                    html.P(f"Stop Loss: ${position.get('stop_loss', 0):.4f}"),
                    html.P(f"Take Profit: ${position.get('take_profit', 0):.4f}"),
                    html.P(f"Unrealized PnL: ${unrealized_pnl:.2f}", 
                          style={'color': pnl_color, 'fontWeight': 'bold'})
                ], style={'textAlign': 'left', 'fontSize': '14px', 
                         'border': '1px solid #ddd', 'padding': '10px', 
                         'borderRadius': '5px', 'backgroundColor': '#f9f9f9'})
            ]
            
        except Exception as e:
            logger.error(f"Error creating position card: {e}")
            return [html.P("Error loading position data")]
    
    def _create_trades_table(self) -> List:
        """Create recent trades table."""
        try:
            trades = self.broker.get_trade_log()
            if not trades:
                return [html.P("No trades yet", style={'textAlign': 'center', 'color': 'gray'})]
            
            # Get last 10 trades
            recent_trades = trades[-10:]
            
            # Create table rows
            rows = []
            for trade in reversed(recent_trades):  # Most recent first
                pnl_color = 'green' if trade['pnl'] >= 0 else 'red'
                timestamp = time.strftime('%H:%M:%S', time.localtime(trade['timestamp']))
                
                rows.append(html.Tr([
                    html.Td(timestamp),
                    html.Td(trade['symbol']),
                    html.Td(trade['side']),
                    html.Td(trade['size']),
                    html.Td(f"${trade['price']:.4f}"),
                    html.Td(f"${trade['pnl']:.2f}", style={'color': pnl_color})
                ]))
            
            return [
                html.Table([
                    html.Thead([
                        html.Tr([
                            html.Th("Time"),
                            html.Th("Symbol"),
                            html.Th("Side"),
                            html.Th("Size"),
                            html.Th("Price"),
                            html.Th("PnL")
                        ])
                    ]),
                    html.Tbody(rows)
                ], style={'width': '100%', 'fontSize': '12px', 'border': '1px solid #ddd'})
            ]
            
        except Exception as e:
            logger.error(f"Error creating trades table: {e}")
            return [html.P("Error loading trades data")]
    
    def run(self, debug: bool = False):
        """Run the dashboard server."""
        logger.info(f"Starting dashboard on port {self.config.DASHBOARD_PORT}")
        self.app.run_server(debug=debug, host='0.0.0.0', port=self.config.DASHBOARD_PORT)