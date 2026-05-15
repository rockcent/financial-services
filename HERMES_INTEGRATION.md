# Hermes Integration Guide

This branch adapts Anthropic's Financial Services plugins for use with **Hermes Agent** and **Claude Code** on the local machine.

## Key Differences from Original

| Original | This Branch |
|----------|-------------|
| MCP: FactSet, S&P, Daloopa, Morningstar, LSEG, PitchBook | Local AKShare + Tushare Pro |
| Microsoft 365 for Excel/PPT | python-pptx / openpyxl |
| Paid commercial data subscriptions | Free data (Sina source preferred) |

## Data Sources

### AKShare (Primary — Free, No Account)
- **A-stock quotes**: `stock_zh_a_spot()` (Sina source — works)
- **Index quotes**: `stock_zh_index_spot()` (Sina source — works)
- **K-line history**: `stock_zh_a_hist()` (works)
- **HK stocks**: `stock_hk_spot_em()` (works)
- **US stocks**: `stock_us_spot_em()` (works)
- **Sector/Industry**: `stock_board_industry_name_em()` / `stock_board_industry_cons_em()` (works)

### Tushare Pro (Backup — Free account, token configured)
- Money flow (individual + market-wide)
- Financial indicators (latest quarterly report)
- Dragon & Tiger list (needs 100+ credits)

### Blocked Sources
The following AKShare EM (东方财富) endpoints are network-blocked:
- `stock_zh_a_spot_em()` — use `stock_zh_a_spot()` instead
- `stock_zh_index_spot_em()` — use `stock_zh_index_spot()` instead
- Sector money flow, market cap rankings, IPO listings from EM

## Quick Data Script

`scripts/financial_data_mcp.py` is a CLI tool for ad-hoc data queries:

```bash
python3 scripts/financial_data_mcp.py stock_realtime sh600519
python3 scripts/financial_data_mcp.py index_realtime sh000001
python3 scripts/financial_data_mcp.py stock_kline sh600519 D 30
python3 scripts/financial_data_mcp.py moneyflow_indiv 600519.SH
python3 scripts/financial_data_mcp.py moneyflow_daily
python3 scripts/financial_data_mcp.py financial_report 600519.SH
python3 scripts/financial_data_mcp.py hk_realtime 00700
python3 scripts/financial_data_mcp.py us_realtime AAPL
```

## Claude Code Local MCP Configuration

To make these data sources available as MCP tools in Claude Code, create or edit `~/.claude/settings.local.json`:

```json
{
  "mcpServers": {
    "akshare-finance": {
      "type": "command",
      "command": "python3",
      "args": ["/Users/rock/financial-services/scripts/financial_data_mcp.py"],
      "env": {}
    }
  }
}
```

Then in Claude Code, the data queries become MCP tools available via `/mcp:akshare-finance stock_realtime sh600519`.

## Hermes Skills

The following skills from this repo have been adapted for Hermes agent (available as akshare-finance skill):
- Comps Analysis (comparable company analysis)
- Deal Sourcing (PE deal sourcing pipeline)
- IC Memo (investment committee memo drafting)
- DCF Model (discounted cash flow valuation)

Run `hermes skill view akshare-finance` to see the full skill.
