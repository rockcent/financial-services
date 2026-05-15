#!/usr/bin/env python3
"""
Local MCP-compatible financial data server using AKShare + Tushare.
Replaces commercial MCPs (FactSet, S&P, Daloopa, etc.) with local data sources.

PREFER Sina-source AKShare APIs — 东方财富 (EM) sources are network-blocked.

Usage:
  scripts/financial_data_mcp.py <command> [args...]

Commands:
  stock_realtime <code>    A-stock quote (sh600519, sz000001)
  index_realtime <code>    Index quote (sh000001, sz399001)
  stock_kline <code> <freq=D> <days=30>  K-line (D/W/M)
  moneyflow_indiv <code>   Individual stock money flow
  moneyflow_daily          Market-wide money flow summary
  financial_report <code>  Latest financial indicators
  hk_realtime <code>       Hong Kong stock quote
  us_realtime <symbol>     US stock quote
  list                     List all commands
"""

import sys, os, json, tempfile, subprocess, textwrap

TUSHARE_TOKEN = "bf2f6adaf28308d4b3dc8d1e12c203f0b1cd23a1281e7a20e274ad4b"

def run_py(code: str, timeout: int = 120):
    """Write code to tempfile and execute with python3."""
    code = textwrap.dedent(code).strip()
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
        f.write(code)
        tmppath = f.name
    try:
        r = subprocess.run(
            ["python3", tmppath],
            capture_output=True, text=True, timeout=timeout,
            env={**os.environ, "PYTHONUNBUFFERED": "1"}
        )
        if r.returncode != 0:
            err = r.stderr[:800]
            return {"error": err, "stdout": r.stdout[:500]}
        try:
            return json.loads(r.stdout.strip())
        except json.JSONDecodeError:
            return {"raw": r.stdout[:2000], "stderr": r.stderr[:300]}
    finally:
        os.unlink(tmppath)


def cmd_list():
    return {"commands": sorted(k for k in COMMANDS if k != "list"),
            "engines": "AKShare (sina) + Tushare Pro",
            "note": "All data sources local/free. No commercial MCP subscriptions needed."}


def cmd_stock_realtime(code: str):
    py = f'''
import akshare as ak, json
df = ak.stock_zh_a_spot()
c = "{code}".lower().replace("sh","").replace("sz","").replace("bj","")
row = df[df["代码"] == "{code}".lower()]
if row.empty:
    row = df[df["代码"].str.contains(c, na=False)]
if row.empty:
    print(json.dumps({{"error": "Stock not found: {code}"}})); exit(0)
r = row.iloc[0]
print(json.dumps({{
    "code": r["代码"], "name": r["名称"], "price": float(r["最新价"]),
    "change_pct": float(r["涨跌幅"]), "change": float(r["涨跌额"]),
    "open": float(r["今开"]), "high": float(r["最高"]), "low": float(r["最低"]),
    "prev_close": float(r["昨收"]), "volume": float(r["成交量"]),
    "amount": float(r["成交额"]), "time": str(r["时间戳"]),
}}, ensure_ascii=False, default=str))
'''
    return run_py(py)


def cmd_index_realtime(code: str):
    py = f'''
import akshare as ak, json
df = ak.stock_zh_index_spot()
row = df[df["代码"] == "{code.lower()}"]
if row.empty:
    print(json.dumps({{"error": "Index not found: {code}"}})); exit(0)
r = row.iloc[0]
print(json.dumps({{
    "code": r["代码"], "name": r["名称"], "price": float(r["最新价"]),
    "change_pct": float(r["涨跌幅"]), "change": float(r["涨跌额"]),
    "open": float(r["今开"]), "high": float(r["最高"]), "low": float(r["最低"]),
    "prev_close": float(r["昨收"]), "volume": float(r["成交量"]),
    "amount": float(r["成交额"]),
}}, ensure_ascii=False, default=str))
'''
    return run_py(py)


def cmd_stock_kline(code: str, freq: str = "D", days: str = "30"):
    fm = {"D": "daily", "W": "weekly", "M": "monthly"}
    f = fm.get(freq.upper(), "daily")
    py = f'''
import akshare as ak, json
df = ak.stock_zh_a_hist(symbol="{code}", period="{f}", adjust="qfq")
if df.empty:
    print(json.dumps({{"error": "No data for {code}"}})); exit(0)
df = df.tail({days})
print(json.dumps(df.to_dict(orient="records"), ensure_ascii=False, default=str))
'''
    return run_py(py)


def cmd_moneyflow_indiv(code: str):
    py = f'''
import tushare as ts, json
ts.set_token("{TUSHARE_TOKEN}")
pro = ts.pro_api()
for s in ["", ".SZ", ".SH"]:
    df = pro.moneyflow(ts_code="{code}"+s)
    if not df.empty: break
if df.empty:
    print(json.dumps({{"error": "No moneyflow for {code}"}})); exit(0)
print(json.dumps(df.head(5).to_dict(orient="records"), ensure_ascii=False, default=str))
'''
    return run_py(py)


def cmd_moneyflow_daily():
    py = f'''
import tushare as ts, json
from datetime import datetime, timedelta
ts.set_token("{TUSHARE_TOKEN}")
pro = ts.pro_api()
d = datetime.now()
for i in range(7):
    td = (d - timedelta(days=i)).strftime("%Y%m%d")
    df = pro.moneyflow(trade_date=td)
    if not df.empty: break
if df.empty:
    print(json.dumps({{"error": "No recent moneyflow data"}})); exit(0)
print(json.dumps(df.head(20).to_dict(orient="records"), ensure_ascii=False, default=str))
'''
    return run_py(py)


def cmd_financial_report(code: str):
    py = f'''
import tushare as ts, json
ts.set_token("{TUSHARE_TOKEN}")
pro = ts.pro_api()
for s in ["", ".SZ", ".SH"]:
    df = pro.fina_indicator(ts_code="{code}"+s, limit=1)
    if not df.empty: break
if df.empty:
    print(json.dumps({{"error": "No financial data for {code}"}})); exit(0)
print(json.dumps(df.iloc[0].to_dict(), ensure_ascii=False, default=str))
'''
    return run_py(py)


def cmd_hk_realtime(code: str):
    c = code.lower().replace("hk","").replace("h","")
    py = f'''
import akshare as ak, json
df = ak.stock_hk_spot_em()
row = df[df["代码"].astype(str).str.contains("{c}", na=False)]
if row.empty:
    print(json.dumps({{"error": "HK stock not found: {c}"}})); exit(0)
r = row.iloc[0]
print(json.dumps({{
    "code": str(r["代码"]), "name": r["名称"],
    "price": float(r["最新价"]), "change_pct": float(r["涨跌幅"]),
    "amount": float(r["成交额"]),
}}, ensure_ascii=False, default=str))
'''
    return run_py(py)


def cmd_us_realtime(symbol: str):
    py = f'''
import akshare as ak, json
try:
    df = ak.stock_us_spot_em()
    row = df[df["代码"].str.contains("{symbol}", case=False, na=False)]
    if row.empty:
        print(json.dumps({{"error": "US stock not found: {symbol}"}})); exit(0)
    r = row.iloc[0]
    print(json.dumps({{
        "code": r["代码"], "name": r["名称"],
        "price": float(r["最新价"]), "change_pct": float(r["涨跌幅"]),
    }}, ensure_ascii=False, default=str))
except Exception as e:
    print(json.dumps({{"error": str(e)}}))
'''
    return run_py(py)


COMMANDS = {}
for _k in dir():
    if _k.startswith("cmd_"):
        COMMANDS[_k[4:]] = locals()[_k]

def main():
    if len(sys.argv) < 2:
        print(json.dumps({"error": "No command", "help": cmd_list()}, indent=2))
        sys.exit(1)
    cmd = sys.argv[1]
    args = sys.argv[2:]
    if cmd not in COMMANDS:
        print(json.dumps({"error": f"Unknown: {cmd}", "help": cmd_list()}))
        sys.exit(1)
    result = COMMANDS[cmd](*args)
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
