# TradeALGO

[![Python package](https://github.com/Himanshu-PRO01/TradeALGO/actions/workflows/python-package.yml/badge.svg)](https://github.com/Himanshu-PRO01/TradeALGO/actions/workflows/python-package.yml)

Indian algo-trading strategy testing and paper-trading platform built with Python and Streamlit.

Live app: https://tradingalgov2.streamlit.app

## Features
- Strategy backtesting and reality checks
- Paper trading, practice room, and journal
- Position sizing, option breakeven, and risk tools
- Strategy builder, scanner, and signal alerts
- Live markets, Upstox sandbox, and OpenAlgo execution bridges
- AI strategy agent and simulation labs

## Run locally
```bash
pip install -r requirements.txt
streamlit run Trading_Desk.py
```

## Tests
```bash
python -m compileall algobot pages Trading_Desk.py
pytest -q
```

## Disclaimer
Educational and paper-trading tool only. Not financial advice. Trading involves risk; test thoroughly before any live use and never trade money you cannot afford to lose.
