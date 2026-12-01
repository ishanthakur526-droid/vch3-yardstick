# Yardstick

**What each stock decision on an EPC project was worth, and what procurement should do next Monday.**

Lumino Industries brought a problem called "1,700 Poles" to Vibe Coders Hackathon 3 in Kolkata. A fixed supply plan kept sending material to a site that used far less, and the surplus sat idle in a yard. I built the first Yardstick solo in a day on their real Kanpur records, and it [finished in the top 10](https://calaiclub.com/vch3#:~:text=Ishan%20Thakur).

The judges' sharpest note was fair: an ERP report already shows where idle stock sits. So I rebuilt Yardstick around what an ERP can't tell you. What would each stock decision have been worth, and what should procurement do about it next Monday?

**[Open the live app →](https://yardstick-epc.streamlit.app/)** It opens on Lumino's Kanpur project: 44 months, 16 items, 6 godowns and more than 230,000 stock movements.

<img src="docs/home.png" alt="Yardstick's Home screen on Kanpur: average idle poles fall from 29,572 to 17,551 as two decisions switch on, with the site kept supplied" width="760">

## What it found on Kanpur

Idle stock on a project comes from two decisions the company controls: how much to buy, and how much to hand contractors ahead of use. Yardstick switches them on one at a time and scores every step the same way.

| Decision switched on | Average idle poles | vs what happened |
|---|--:|--:|
| None: what really happened | 29,572 | |
| Order on a forecast of site use | 30,497 | +3% |
| + Never buy past the BOQ | 23,688 | −20% |
| + Contractors hold at most 2 weeks of use | **17,551** | **−41%** |

With both decisions on, the site stays supplied. Look at the second row: a better forecast on its own saves nothing. The saving comes from the two decisions. (Kanpur's data has no BOQ, so what the project really bought stands in for it, labelled as a stand-in on screen.)

**Every item, not just poles.** With both decisions on, 13 of the 16 items keep the site supplied with a median **50% less idle stock**. The other three would have run short, so they don't count.

**What the stock report misses**
- **38% of idle poles were with contractors**, outside the godowns a stock report counts.
- **7 of 8 parts-per-set ratios in the master data disagree with what the site used.** Ring lugs went at about 23 times the stated rate, and 3 of the 7 look like a unit mix-up.
- **1,779 poles went to the closing store** at wind-down. 10 of the 16 items ended up there.

**What procurement gets.** Pick a Monday and Yardstick builds that week's action pack in Excel from the stock position at the time. Transfers between godowns come before any new order. Every order carries an order-by date. Contractor issues beyond the cover rule are held. A BOM fix sheet goes to tendering to approve line by line, and every line says why. For 3 February 2025, the month idle poles peaked, the pack reads 14 transfers, 1 order and 16 contractor holds: don't buy, move what you have, stop issuing ahead. For a new BOQ, **Requisition** returns the buy list with the last day to order each item.

## Hackathon day vs v2

| | Hackathon day, 21 Nov 2026 | v2, Dec 2026 |
|---|---|---|
| **The question** | Could a planner that sees only the past have beaten what happened? | What was each decision worth, and what should procurement do next Monday? |
| **The headline** | Poles −48%, if two assumptions held | Poles −41%, from two decisions Lumino controls, each scored |
| **What you take away** | Screens, plus the plan and a buy list in Excel | A weekly action pack and a BOM fix sheet for tendering |
| **Data** | Kanpur only | Any project's ERP export, matched column by column |
| **Checks** | 47 tests | 253 tests and two independent reviews |

The headline got smaller and truer. The day's −48% quietly assumed a known BOQ and contractors who drew only what the site used. v2 turns both assumptions into decisions, scores each one, and sets contractor cover at a realistic two weeks.

The build as judged is frozen on `main` (tag [`vch3-submission`](https://github.com/ishanthakur526-droid/vch3-yardstick/tree/vch3-submission)) and still runs [here](https://vch3-yardstick-mvluj7jtvsgdnkqbw8kuqh.streamlit.app/).

## How it works

```mermaid
flowchart LR
    A["ERP stores export<br/>any project"] --> B["Monthly ledger<br/>godowns + contractors"]
    B --> C["Replay month by month<br/>sees only the past"]
    C --> D["Score each decision<br/>idle stock vs shortage"]
    D --> E["Monday's action pack<br/>transfers, orders, holds, BOM fixes"]
```

- **A replay, not a report.** Yardstick rebuilds the project month by month from its stores records. Each month the planner sees only the months before it and decides what to order, hold or move between godowns.
- **Two levers, one at a time.** A cap that never buys past the BOQ, and a contractor pool that may hold a set number of weeks of forecast use. The gap between two bars is what one decision is worth.
- **One scoring rule.** Average and peak idle stock, in godowns and with contractors, against the share of demand left unsupplied. A plan that leaves more than 1% of demand unmet does not count, however much it saves.
- **The same code writes Monday's list.** The function that scores the past is the one that turns the current stock position into transfers, orders and holds.

## Why the numbers hold up

- **No look-ahead, and the tests prove it.** Every planning feature has a test that scrambles the future and checks that no earlier decision moves.
- **Defaults were fixed before any result was seen:** 2 weeks of contractor cover, a 6-month forecast window, a safety margin of about a 99% service level, and 9 months of history before the planner takes over.
- **Every number is computed by code**, and the screen says how. No AI model sits in the numbers.
- **The forecast leans high on purpose**, so the site stays supplied. 508 of 512 scored item-months were fully supplied.
- **253 tests** on scenarios with known answers, a made-up sample project, a small project shaped nothing like Kanpur, hostile uploads, and every screen run headless. CI runs the suite on every push.
- **Two independent reviews** by a separate AI reviewer, one of the lever maths and one of security.

## Run it on your own project

The **Your data** screen takes any project's stores records. Download the template, upload one Excel workbook or the CSV files from your ERP, and Yardstick recognises each table and column from its name. Your own system's headers are fine, and every guess can be changed. A Pass / Warn / Fail check then shows what was read, and every row left out and why, before anything is built. Uploads stay in that browser session and are never stored. Nothing in the code is tied to Kanpur.

Without data, the app runs on a made-up sample project. To run it locally:

```
pip install -r requirements-dev.txt
streamlit run app.py
pytest
```

## Under the hood

Python 3.12, pandas and NumPy, Streamlit, Plotly, openpyxl and XlsxWriter. Every dependency is pinned, all logic lives in `core/`, and the screens in `ui/` hold none.

| Module | Job |
|---|---|
| `core/ingest.py`, `core/upload.py` | Any project's stores extract into monthly tables, read safely |
| `core/ledger.py` | The monthly ledger: godown stock and stock with contractors |
| `core/planner.py` | The replay: `decide` at the start of each month, `simulate` across the project |
| `core/levers.py` | The waterfall and the all-items summary |
| `core/actions.py`, `core/pack.py` | Monday's list and the weekly action pack |
| `core/misses.py`, `core/sets.py`, `core/bomfix.py` | What the stock report misses, and the BOM fix sheet |
| `core/synth.py` | The made-up sample project that CI runs on |

**Versions.** `v2.0.1` every table and chart text readable in full · `v2.0` the release · `v2.0-rc` hardening and the security review · `v1.4` the Your data screen · `v1.3` the action pack and BOM fix sheet · `v1.2` the two levers · `v1.1` any project's data · `vch3-submission` the hackathon day.

Built with Claude Code as my engineering pair. I ran the conversations with Lumino's team and directed the build. Claude wrote and tested the code.

## Data and licence

Lumino's raw records are never in this repository or on the app's host. The app reads one bundle from a host secret: monthly totals per item and godown, plus the item list and the set ratios. The Kanpur data belongs to Lumino Industries Limited and is shown with their agreement.

Copyright © 2026 Ishan Thakur. All rights reserved. The code is public to read. Using, copying or deploying it needs written permission.
