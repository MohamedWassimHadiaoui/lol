from __future__ import annotations
import threading
import pandas as pd
from typing import List

import dash
from dash import dcc, html, dash_table
from dash.dependencies import Input, Output, State
import plotly.graph_objs as go

from .config import Config
from .data import DataClient
from .engine import Engine


RUNNING_FLAG = {"running": False}


def serve_layout(cfg: Config, data: DataClient, engine: Engine, symbols: List[str]):
    return html.Div([
        html.H3("KuCoin Futures MVP Bot"),
        html.Div([
            html.Button(id="start-stop", n_clicks=0, children="Start"),
            html.Span(id="run-state", style={"marginLeft": "10px"}, children="Stopped"),
            dcc.Dropdown(id="symbol-dropdown", options=[{"label": s, "value": s} for s in symbols], value=symbols[0] if symbols else None, style={"width": "300px", "marginLeft": "20px"}),
        ], style={"display": "flex", "alignItems": "center"}),
        dcc.Interval(id="refresh", interval=2000, n_intervals=0),
        dcc.Graph(id="chart"),
        html.Div([
            html.Div([
                html.H4("Open Position"),
                html.Div(id="position-card"),
            ], style={"width": "30%", "display": "inline-block", "verticalAlign": "top"}),
            html.Div([
                html.H4("Recent Trades"),
                dash_table.DataTable(id="trades-table", columns=[{"name": c, "id": c} for c in ["time", "symbol", "side", "size", "entry", "exit", "pnl"]], page_size=10),
            ], style={"width": "68%", "display": "inline-block", "marginLeft": "2%"}),
        ])
    ])


def create_app(cfg: Config, data: DataClient, engine: Engine, symbols: List[str]):
    app = dash.Dash(__name__)
    app.layout = serve_layout(cfg, data, engine, symbols)

    @app.callback(
        [Output("run-state", "children"), Output("start-stop", "children")],
        [Input("start-stop", "n_clicks")],
        [State("start-stop", "children")]
    )
    def toggle_run(n_clicks, label):
        if n_clicks is None:
            raise dash.exceptions.PreventUpdate
        RUNNING_FLAG["running"] = not RUNNING_FLAG["running"]
        return ("Running" if RUNNING_FLAG["running"] else "Stopped", "Stop" if RUNNING_FLAG["running"] else "Start")

    @app.callback(
        Output("chart", "figure"),
        [Input("refresh", "n_intervals"), Input("symbol-dropdown", "value")]
    )
    def update_chart(n, symbol):
        if not symbol:
            raise dash.exceptions.PreventUpdate
        df = data.get_bars_df(symbol)
        if df is None or df.empty:
            return go.Figure()
        fig = go.Figure(data=[go.Candlestick(x=df["dt"], open=df["open"], high=df["high"], low=df["low"], close=df["close"])])
        # MA10
        if len(df) >= 10:
            ma10 = df["close"].rolling(10).mean()
            fig.add_trace(go.Scatter(x=df["dt"], y=ma10, mode="lines", name="MA10"))
        fig.update_layout(margin=dict(l=20, r=20, t=30, b=20))
        return fig

    @app.callback(
        Output("position-card", "children"),
        [Input("refresh", "n_intervals"), Input("symbol-dropdown", "value")]
    )
    def update_position(n, symbol):
        if not symbol:
            return "No symbol"
        pos = getattr(engine.broker, "get_position", lambda s: None)(symbol)
        if not pos or pos.size == 0:
            return "Flat"
        return html.Div([
            html.Div(f"Side: {pos.side}"),
            html.Div(f"Qty: {pos.size}"),
            html.Div(f"Entry: {pos.entry_price:.4f}"),
            html.Div(f"SL: {pos.sl:.4f}" if pos.sl else "SL: -"),
            html.Div(f"TP: {pos.tp:.4f}" if pos.tp else "TP: -"),
        ])

    @app.callback(
        Output("trades-table", "data"),
        [Input("refresh", "n_intervals")]
    )
    def update_trades(n):
        rows = engine.trade_log[-10:]
        out = []
        for t in rows:
            out.append({
                "time": t.ts,
                "symbol": t.symbol,
                "side": t.side,
                "size": t.size,
                "entry": round(t.entry, 6),
                "exit": round(t.exit, 6),
                "pnl": round(t.pnl, 6),
            })
        return out

    return app
