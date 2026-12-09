# OpenRouter Public Token Usage Charts

This repository publishes nine static charts: three from OpenRouter's official public rankings
dataset (recent daily usage, full-history usage from 2025-01-01, and monthly growth rates),
plus three from the Ramp AI Index (aggregate weekly token spend, weekly spend market share,
and historical blended token prices), and an equal-weight normalized token-volume comparison
between OpenRouter and Ramp. Two additional charts show normalized A100, H100, and B200 GPU
rental prices and compare a weighted GPU rental-price blend with Ramp's blended token price.
GitHub Actions refreshes the GitHub Pages site every day at **06:30 UTC**. A local Windows task
also extracts the latest GPU prices from the synced SharePoint workbook at **07:00 London time**;
its push triggers a second publish before the separate Power Automate email runs at 08:00.

OpenRouter and Ramp charts use public aggregate feeds. The GPU rental-price history is an
approved published snapshot extracted from the source workbook's `HC` sheet. The OpenRouter API
key remains in GitHub Actions secrets. Email addresses and Microsoft credentials do not belong
in this repository. Ramp tokenomics represent businesses using Ramp Token Spend Management and
are not the entire AI market. Publishing fails rather than silently serving frozen data if GPU
prices are more than two days old or Ramp's public feeds are more than 28 days old.

## GitHub setup

1. Create a **public** GitHub repository named `openrouter-daily-chart` without adding a
   README, license, or `.gitignore`.
2. Push this project to its `main` branch.
3. Open **Settings > Secrets and variables > Actions > New repository secret**.
4. Create `OPENROUTER_API_KEY` using a valid OpenRouter API key.
5. Open **Settings > Pages** and set the source to **GitHub Actions**.
6. Open **Actions > Publish OpenRouter Daily Chart > Run workflow** for the initial publish.

The resulting addresses will be:

- Page: `https://GITHUB_USERNAME.github.io/openrouter-daily-chart/`
- Recent image: `https://GITHUB_USERNAME.github.io/openrouter-daily-chart/daily_usage.png`
- Full-history image: `https://GITHUB_USERNAME.github.io/openrouter-daily-chart/long_term_usage.png`
- Monthly-growth image: `https://GITHUB_USERNAME.github.io/openrouter-daily-chart/monthly_growth.png`
- Ramp weekly-spend image: `https://GITHUB_USERNAME.github.io/openrouter-daily-chart/ramp_weekly_token_spend.png`
- Ramp spend-share image: `https://GITHUB_USERNAME.github.io/openrouter-daily-chart/ramp_weekly_spend_share.png`
- Ramp token-price image: `https://GITHUB_USERNAME.github.io/openrouter-daily-chart/ramp_token_prices.png`
- Normalized volume-comparison image: `https://GITHUB_USERNAME.github.io/openrouter-daily-chart/ramp_openrouter_token_volume_comparison.png`
- Normalized GPU rental-price image: `https://GITHUB_USERNAME.github.io/openrouter-daily-chart/gpu_rental_prices_normalized.png`
- GPU/token price-comparison image: `https://GITHUB_USERNAME.github.io/openrouter-daily-chart/gpu_rental_token_price_comparison.png`

## Power Automate setup

Create a scheduled cloud flow named `OpenRouter Daily Usage Email`.

### Recurrence

- Frequency: `Day`
- Interval: `1`
- Time zone: `(UTC+00:00) Dublin, Edinburgh, Lisbon, London`
- At these hours: `8`
- At these minutes: `0`

### Office 365 Outlook - Send an email (V2)

Enter the internal recipients directly in Power Automate, separated by semicolons. Do not
store recipient addresses in this public repository.

Suggested subject:

```text
AI Token Usage, Spend and Pricing
```

Use this HTML body after replacing `GITHUB_USERNAME`:

```html
<p>Hello,</p>
<p>Please find below the latest OpenRouter usage, Ramp token-economics, and GPU rental-price charts.</p>

<h3>Recent daily usage</h3>
<p>
  <a href="https://GITHUB_USERNAME.github.io/openrouter-daily-chart/">
    <img
      src="https://GITHUB_USERNAME.github.io/openrouter-daily-chart/daily_usage.png?v=@{formatDateTime(convertTimeZone(utcNow(),'UTC','GMT Standard Time'),'yyyyMMdd')}"
      alt="OpenRouter daily token usage chart"
      style="display:block;width:100%;max-width:1100px;height:auto;border:0;"
    >
  </a>
</p>

<h3>Full available history</h3>
<p>
  <a href="https://GITHUB_USERNAME.github.io/openrouter-daily-chart/">
    <img
      src="https://GITHUB_USERNAME.github.io/openrouter-daily-chart/long_term_usage.png?v=@{formatDateTime(convertTimeZone(utcNow(),'UTC','GMT Standard Time'),'yyyyMMdd')}"
      alt="OpenRouter full-history token usage chart"
      style="display:block;width:100%;max-width:1100px;height:auto;border:0;"
    >
  </a>
</p>

<h3>Monthly growth</h3>
<p>
  <a href="https://GITHUB_USERNAME.github.io/openrouter-daily-chart/">
    <img
      src="https://GITHUB_USERNAME.github.io/openrouter-daily-chart/monthly_growth.png?v=@{formatDateTime(convertTimeZone(utcNow(),'UTC','GMT Standard Time'),'yyyyMMdd')}"
      alt="OpenRouter monthly token usage growth chart"
      style="display:block;width:100%;max-width:1100px;height:auto;border:0;"
    >
  </a>
</p>

<h3>Ramp aggregate weekly token spend</h3>
<p>
  <a href="https://GITHUB_USERNAME.github.io/openrouter-daily-chart/">
    <img
      src="https://GITHUB_USERNAME.github.io/openrouter-daily-chart/ramp_weekly_token_spend.png?v=@{formatDateTime(convertTimeZone(utcNow(),'UTC','GMT Standard Time'),'yyyyMMdd')}"
      alt="Ramp aggregate weekly token spend index"
      style="display:block;width:100%;max-width:1100px;height:auto;border:0;"
    >
  </a>
</p>

<h3>Ramp weekly token spend market share</h3>
<p>
  <a href="https://GITHUB_USERNAME.github.io/openrouter-daily-chart/">
    <img
      src="https://GITHUB_USERNAME.github.io/openrouter-daily-chart/ramp_weekly_spend_share.png?v=@{formatDateTime(convertTimeZone(utcNow(),'UTC','GMT Standard Time'),'yyyyMMdd')}"
      alt="Ramp weekly token spend market share"
      style="display:block;width:100%;max-width:1100px;height:auto;border:0;"
    >
  </a>
</p>

<h3>Ramp historical blended token prices</h3>
<p>
  <a href="https://GITHUB_USERNAME.github.io/openrouter-daily-chart/">
    <img
      src="https://GITHUB_USERNAME.github.io/openrouter-daily-chart/ramp_token_prices.png?v=@{formatDateTime(convertTimeZone(utcNow(),'UTC','GMT Standard Time'),'yyyyMMdd')}"
      alt="Ramp historical blended token prices"
      style="display:block;width:100%;max-width:1100px;height:auto;border:0;"
    >
  </a>
</p>

<h3>Normalized token volume: OpenRouter versus Ramp</h3>
<p style="color:#5f6368;font-size:13px;">
  Weekly token volumes rebased to 100 in the first common complete week, with a blended index giving OpenRouter and Ramp 50% weight each.
</p>
<p>
  <a href="https://GITHUB_USERNAME.github.io/openrouter-daily-chart/">
    <img
      src="https://GITHUB_USERNAME.github.io/openrouter-daily-chart/ramp_openrouter_token_volume_comparison.png?v=@{formatDateTime(convertTimeZone(utcNow(),'UTC','GMT Standard Time'),'yyyyMMdd')}"
      alt="Normalized OpenRouter and Ramp token volume comparison"
      style="display:block;width:100%;max-width:1100px;height:auto;border:0;"
    >
  </a>
</p>

<h3>Normalized GPU rental prices</h3>
<p style="color:#5f6368;font-size:13px;">
  A100, H100, and B200 rental prices rebased to 1.0 on 1 January 2026.
</p>
<p>
  <a href="https://GITHUB_USERNAME.github.io/openrouter-daily-chart/">
    <img
      src="https://GITHUB_USERNAME.github.io/openrouter-daily-chart/gpu_rental_prices_normalized.png?v=@{formatDateTime(convertTimeZone(utcNow(),'UTC','GMT Standard Time'),'yyyyMMdd')}"
      alt="Normalized A100, H100, and B200 GPU rental prices"
      style="display:block;width:100%;max-width:1100px;height:auto;border:0;"
    >
  </a>
</p>

<h3>Blended GPU rental price versus Ramp token price</h3>
<p style="color:#5f6368;font-size:13px;">
  GPU blend weights are B200 10/17 (58.82%), H100 5/17 (29.41%), and A100 2/17 (11.76%). Ramp's blended token price is displayed on the secondary axis.
</p>
<p>
  <a href="https://GITHUB_USERNAME.github.io/openrouter-daily-chart/">
    <img
      src="https://GITHUB_USERNAME.github.io/openrouter-daily-chart/gpu_rental_token_price_comparison.png?v=@{formatDateTime(convertTimeZone(utcNow(),'UTC','GMT Standard Time'),'yyyyMMdd')}"
      alt="Blended GPU rental price and Ramp token price comparison"
      style="display:block;width:100%;max-width:1100px;height:auto;border:0;"
    >
  </a>
</p>

<p><a href="https://GITHUB_USERNAME.github.io/openrouter-daily-chart/">Open the full report</a></p>
<p style="font-size:12px;color:#666;">Sources: OpenRouter Data API public rankings dataset, Ramp AI Index, and the GPU Rental Prices workbook HC sheet. Ramp tokenomics cover businesses using Ramp Token Spend Management and are not representative of the entire AI market.</p>
```

Send one test email only to the owner before adding the other recipients. If your tenant blocks
external images by default, the full-report link remains available.

## Local test

Refresh the committed GPU-price snapshot from the source workbook before publishing new data:

```powershell
python scripts/update_gpu_rental_data.py "C:\path\to\GPU Rental Prices.xlsm"
```

For the synced Tenax SharePoint workbook, refresh and publish it in one command:

```powershell
python scripts/sync_gpu_rental_data.py --push
```

Install the daily 07:00 local-time task once from PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/install_gpu_rental_sync_task.ps1
```

The task reads only the `HC` sheet, commits only `data/gpu_rental_prices.csv`, and pushes `main`.
The computer must be logged in with OneDrive running; missed executions start at the next login.

## Weekly Ramp reliability audit

Install the Monday 07:30 local-time Windows task once from PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/install_weekly_ramp_codex_audit_task.ps1
```

The task collects current evidence from Ramp's website, its live `token-data` and legacy
`chart-data` endpoints, and the public report. It then runs the local Codex harness in read-only
mode to audit the endpoint, maker-level schema, duplicate/invalid records, date alignment,
freshness, and the protections in `generate_chart.py`. Successful runs are silent. A mismatch or
execution failure produces a Windows message and a non-zero Task Scheduler result. Logs and the
latest structured result are stored under `%LOCALAPPDATA%\OpenRouterDailyChart\RampAudit`.

Then generate the report:

```powershell
$env:OPENROUTER_API_KEY = Read-Host "OpenRouter API key"
python generate_chart.py
```

Generated Pages files are placed under `docs/` and excluded from Git because the workflow
publishes them as an ephemeral Pages artifact.
