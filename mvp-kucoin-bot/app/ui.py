from typing import List, Optional

import dash
from dash import Dash, dcc, html, Input, Output, State, dash_table
import plotly.graph_objs as go
import pandas as pd

from .data import DataManager
from .engine import Engine


def create_app(data: DataManager, engine: Engine, get_running_flag, set_running_flag) -> Dash:
    app = dash.Dash(__name__)

    app.layout = html.Div([
        html.H2("MVP KuCoin Futures Bot"),
        html.Div([
            html.Button(id="start-stop", n_clicks=0, children="Start"),
            html.Span(" \u00A0"),
            dcc.Dropdown(id="symbol-dropdown", options=[], value=None, placeholder="Select symbol"),
        ]),
        dcc.Interval(id="refresh", interval=2000, n_intervals=0),
        dcc.Store(id="running-store"),
        html.Div(id="running-status"),
        dcc.Graph(id="chart"),
        html.Div([
            html.H4("Open Position"),
            html.Div(id="position-card"),
        ]),
        html.Div([
            html.H4("Recent Trades"),
            dash_table.DataTable(
                id="trades-table",
                columns=[
                    {"name": "time", "id": "time"},
                    {"name": "symbol", "id": "symbol"},
                    {"name": "pnl", "id": "pnl"},
                ],
                data=[],
                page_size=10,
            ),
        ]),
    ], style={"maxWidth": "900px", "margin": "0 auto"})

    @app.callback(
        Output("running-status", "children"),
        Output("start-stop", "children"),
        Input("start-stop", "n_clicks"),
        prevent_initial_call=False,
    )
    def toggle_running(n_clicks):
        running = get_running_flag()
        if n_clicks is None:
            return ("Stopped", "Start")
        if n_clicks % 2 == 1 and not running:
            set_running_flag(True)
            return ("Running", "Stop")
        if n_clicks % 2 == 0 and running:
            set_running_flag(False)
            return ("Stopped", "Start")
        return ("Running" if get_running_flag() else "Stopped", "Stop" if get_running_flag() else "Start")

    @app.callback(
        Output("symbol-dropdown", "options"),
        Output("symbol-dropdown", "value"),
        Input("refresh", "n_intervals"),
    )
    def refresh_symbols(_):
        syms = data.symbols or []
        opts = [{"label": s, "value": s} for s in syms]
        value = syms[0] if syms else None
        return opts, value

    @app.callback(
        Output("chart", "figure"),
        Output("position-card", "children"),
        Output("trades-table", "data"),
        Input("refresh", "n_intervals"),
        State("symbol-dropdown", "value"),
    )
    def refresh_content(_, symbol):
        if not symbol:
            return go.Figure(), "No symbol", []
        df = data.get_bars_df(symbol)
        if df is None or len(df) < 2:
            return go.Figure(), "Waiting for data...", []
        ma10 = df["close"].rolling(10).mean()
        fig = go.Figure(data=[
            go.Candlestick(x=pd.to_datetime(df["ts"], unit="s"), open=df["open"], high=df["high"], low=df["low"], close=df["close"], name="OHLC"),
            go.Scatter(x=pd.to_datetime(df["ts"], unit="s"), y=ma10, mode="lines", name="MA10"),
        ])
        fig.update_layout(margin=dict(l=10, r=10, t=30, b=10), height=500)

        last_price = float(df["close"].iloc[-1])
        pos_view = engine.get_open_position_view(symbol, last_price)
        if pos_view:
            pos_html = html.Table([
                html.Tr([html.Th("Side"), html.Td(pos_view["side"]) ]),
                html.Tr([html.Th("Qty"), html.Td(pos_view["size"]) ]),
                html.Tr([html.Th("Entry"), html.Td(round(pos_view["entry"], 6)) ]),
                html.Tr([html.Th("SL/TP"), html.Td(f"{round(pos_view['stop_loss'],6)} / {round(pos_view['take_profit'],6)}") ]),
                html.Tr([html.Th("UPL"), html.Td(round(pos_view["upl"], 4)) ]),
            ], style={"width": "300px"})
        else:
            pos_html = "No open position"

        trades = engine.trade_log[-10:]
        return fig, pos_html, trades

    return app
