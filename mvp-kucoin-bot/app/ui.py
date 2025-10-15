"""
Minimal Dash dashboard for monitoring and control
"""
import plotly.graph_objs as go
from dash import Dash, html, dcc, Input, Output, State
import pandas as pd
from datetime import datetime

from app import config, data


def create_dashboard(broker, symbols, running_flag):
    """
    Create and configure the Dash application.
    
    Args:
        broker: Broker instance (Paper or Live)
        symbols: List of tradeable symbols
        running_flag: Dict with 'value' key to control trading loop
    
    Returns:
        Dash app instance
    """
    app = Dash(__name__)
    
    # Global state
    state = {
        "current_symbol": symbols[0] if symbols else "BTCUSDT",
        "symbols": symbols
    }
    
    # Layout
    app.layout = html.Div([
        html.H1("🤖 KuCoin Futures Trading Bot", style={"textAlign": "center"}),
        
        # Control Panel
        html.Div([
            html.Div([
                html.Button("▶️ Start", id="start-btn", n_clicks=0, 
                           style={"marginRight": "10px", "padding": "10px 20px", 
                                  "backgroundColor": "#28a745", "color": "white", 
                                  "border": "none", "borderRadius": "5px", "cursor": "pointer"}),
                html.Button("⏸️ Stop", id="stop-btn", n_clicks=0,
                           style={"padding": "10px 20px", "backgroundColor": "#dc3545", 
                                  "color": "white", "border": "none", "borderRadius": "5px", 
                                  "cursor": "pointer"}),
                html.Span(id="status-indicator", children="⚪ Stopped", 
                         style={"marginLeft": "20px", "fontSize": "18px", "fontWeight": "bold"})
            ], style={"marginBottom": "20px"}),
            
            html.Div([
                html.Label("Symbol: ", style={"marginRight": "10px", "fontWeight": "bold"}),
                dcc.Dropdown(
                    id="symbol-dropdown",
                    options=[{"label": s, "value": s} for s in symbols],
                    value=symbols[0] if symbols else "BTCUSDT",
                    style={"width": "200px", "display": "inline-block"}
                )
            ])
        ], style={"padding": "20px", "backgroundColor": "#f8f9fa", "borderRadius": "10px", 
                  "marginBottom": "20px"}),
        
        # Stats Row
        html.Div([
            html.Div([
                html.H4("💰 Equity"),
                html.H3(id="equity-display", children="$0.00")
            ], style={"flex": "1", "padding": "20px", "backgroundColor": "#e7f3ff", 
                     "borderRadius": "10px", "margin": "5px", "textAlign": "center"}),
            
            html.Div([
                html.H4("📊 Open Positions"),
                html.H3(id="position-count", children="0")
            ], style={"flex": "1", "padding": "20px", "backgroundColor": "#fff3cd", 
                     "borderRadius": "10px", "margin": "5px", "textAlign": "center"}),
            
            html.Div([
                html.H4("📈 Total Trades"),
                html.H3(id="trade-count", children="0")
            ], style={"flex": "1", "padding": "20px", "backgroundColor": "#d4edda", 
                     "borderRadius": "10px", "margin": "5px", "textAlign": "center"}),
        ], style={"display": "flex", "marginBottom": "20px"}),
        
        # Chart
        html.Div([
            html.H3("📈 Price Chart", style={"marginBottom": "10px"}),
            dcc.Graph(id="price-chart")
        ], style={"padding": "20px", "backgroundColor": "#ffffff", "borderRadius": "10px", 
                  "marginBottom": "20px", "boxShadow": "0 2px 4px rgba(0,0,0,0.1)"}),
        
        # Current Position Card
        html.Div([
            html.H3("📍 Current Position", style={"marginBottom": "10px"}),
            html.Div(id="position-card")
        ], style={"padding": "20px", "backgroundColor": "#ffffff", "borderRadius": "10px", 
                  "marginBottom": "20px", "boxShadow": "0 2px 4px rgba(0,0,0,0.1)"}),
        
        # Recent Trades Table
        html.Div([
            html.H3("📋 Recent Trades", style={"marginBottom": "10px"}),
            html.Div(id="trades-table")
        ], style={"padding": "20px", "backgroundColor": "#ffffff", "borderRadius": "10px", 
                  "boxShadow": "0 2px 4px rgba(0,0,0,0.1)"}),
        
        # Auto-refresh interval
        dcc.Interval(id="interval-component", interval=2000, n_intervals=0)
    ], style={"fontFamily": "Arial, sans-serif", "padding": "20px", "backgroundColor": "#f0f0f0"})
    
    # Callbacks
    @app.callback(
        Output("status-indicator", "children"),
        [Input("start-btn", "n_clicks"),
         Input("stop-btn", "n_clicks")]
    )
    def update_status(start_clicks, stop_clicks):
        """Update trading status"""
        if start_clicks > stop_clicks:
            running_flag["value"] = True
            return "🟢 Running"
        else:
            running_flag["value"] = False
            return "🔴 Stopped"
    
    @app.callback(
        Output("current_symbol", "data"),
        [Input("symbol-dropdown", "value")]
    )
    def update_current_symbol(symbol):
        """Update current symbol selection"""
        state["current_symbol"] = symbol
        return symbol
    
    @app.callback(
        [Output("equity-display", "children"),
         Output("position-count", "children"),
         Output("trade-count", "children"),
         Output("price-chart", "figure"),
         Output("position-card", "children"),
         Output("trades-table", "children")],
        [Input("interval-component", "n_intervals"),
         Input("symbol-dropdown", "value")]
    )
    def update_dashboard(n, symbol):
        """Update all dashboard components"""
        # Equity
        equity = broker.get_equity()
        equity_str = f"${equity:,.2f}"
        
        # Positions
        positions = broker.get_all_positions()
        position_count_str = str(len(positions))
        
        # Trades
        trades = broker.get_trade_history()
        trade_count_str = str(len(trades))
        
        # Chart
        bars = data.get_bars(symbol)
        chart_figure = create_candlestick_chart(bars, symbol)
        
        # Position Card
        current_position = broker.get_position(symbol)
        position_card = create_position_card(current_position)
        
        # Trades Table
        trades_table = create_trades_table(trades)
        
        return equity_str, position_count_str, trade_count_str, chart_figure, position_card, trades_table
    
    return app


def create_candlestick_chart(bars, symbol):
    """Create candlestick chart with MA"""
    if not bars or len(bars) == 0:
        return go.Figure()
    
    df = pd.DataFrame(bars, columns=["timestamp", "open", "high", "low", "close", "volume"])
    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
    
    # Calculate MA(10)
    df["ma10"] = df["close"].rolling(10).mean()
    
    fig = go.Figure()
    
    # Candlestick
    fig.add_trace(go.Candlestick(
        x=df["timestamp"],
        open=df["open"],
        high=df["high"],
        low=df["low"],
        close=df["close"],
        name="Price"
    ))
    
    # MA(10)
    fig.add_trace(go.Scatter(
        x=df["timestamp"],
        y=df["ma10"],
        mode="lines",
        name="MA(10)",
        line=dict(color="orange", width=2)
    ))
    
    fig.update_layout(
        title=f"{symbol} - 1m Chart",
        xaxis_title="Time",
        yaxis_title="Price",
        template="plotly_white",
        height=400,
        xaxis_rangeslider_visible=False
    )
    
    return fig


def create_position_card(position):
    """Create position info card"""
    if not position:
        return html.Div("No open position", style={"color": "#6c757d", "fontStyle": "italic"})
    
    # Color based on PnL
    pnl_color = "green" if position.unrealized_pnl >= 0 else "red"
    
    return html.Div([
        html.Div([
            html.Span(f"Symbol: ", style={"fontWeight": "bold"}),
            html.Span(position.symbol)
        ], style={"marginBottom": "5px"}),
        
        html.Div([
            html.Span(f"Side: ", style={"fontWeight": "bold"}),
            html.Span(position.side, style={
                "color": "green" if position.side == "BUY" else "red",
                "fontWeight": "bold"
            })
        ], style={"marginBottom": "5px"}),
        
        html.Div([
            html.Span(f"Size: ", style={"fontWeight": "bold"}),
            html.Span(str(position.size))
        ], style={"marginBottom": "5px"}),
        
        html.Div([
            html.Span(f"Entry: ", style={"fontWeight": "bold"}),
            html.Span(f"${position.entry_price:.2f}")
        ], style={"marginBottom": "5px"}),
        
        html.Div([
            html.Span(f"Stop Loss: ", style={"fontWeight": "bold"}),
            html.Span(f"${position.stop_loss:.2f}")
        ], style={"marginBottom": "5px"}),
        
        html.Div([
            html.Span(f"Take Profit: ", style={"fontWeight": "bold"}),
            html.Span(f"${position.take_profit:.2f}")
        ], style={"marginBottom": "5px"}),
        
        html.Div([
            html.Span(f"Unrealized PnL: ", style={"fontWeight": "bold"}),
            html.Span(f"${position.unrealized_pnl:.2f}", style={
                "color": pnl_color,
                "fontWeight": "bold"
            })
        ])
    ], style={"padding": "10px", "backgroundColor": "#f8f9fa", "borderRadius": "5px"})


def create_trades_table(trades):
    """Create recent trades table"""
    if not trades or len(trades) == 0:
        return html.Div("No trades yet", style={"color": "#6c757d", "fontStyle": "italic"})
    
    # Show last 10 trades
    recent_trades = trades[-10:][::-1]  # Reverse to show newest first
    
    table_header = html.Tr([
        html.Th("Time"),
        html.Th("Symbol"),
        html.Th("Side"),
        html.Th("Size"),
        html.Th("Entry"),
        html.Th("Exit"),
        html.Th("PnL"),
        html.Th("Reason")
    ])
    
    table_rows = []
    for trade in recent_trades:
        pnl_color = "green" if trade["pnl"] >= 0 else "red"
        
        row = html.Tr([
            html.Td(datetime.fromtimestamp(trade["timestamp"]).strftime("%H:%M:%S")),
            html.Td(trade["symbol"]),
            html.Td(trade["side"], style={
                "color": "green" if trade["side"] == "BUY" else "red",
                "fontWeight": "bold"
            }),
            html.Td(str(trade["size"])),
            html.Td(f"${trade['entry']:.2f}"),
            html.Td(f"${trade['exit']:.2f}"),
            html.Td(f"${trade['pnl']:.2f}", style={
                "color": pnl_color,
                "fontWeight": "bold"
            }),
            html.Td(trade.get("reason", "N/A"))
        ])
        table_rows.append(row)
    
    table = html.Table([
        html.Thead(table_header),
        html.Tbody(table_rows)
    ], style={
        "width": "100%",
        "borderCollapse": "collapse",
        "fontSize": "14px"
    })
    
    # Add CSS styling
    return html.Div(table, style={
        "overflowX": "auto"
    })
