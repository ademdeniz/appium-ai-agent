# appium-ai-agent

> An AI-powered mobile test agent that uses Claude's Model Context Protocol (MCP) to reason about test failures, generate Appium scripts, and stream live results to a React dashboard — turning hours of manual triage into minutes of autonomous diagnosis.

![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110-green?logo=fastapi)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react)
![Appium](https://img.shields.io/badge/Appium-2.x-6E4AE8?logo=appium)
![Claude MCP](https://img.shields.io/badge/Claude-MCP-FF6B35)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

---

## What it does

Mobile test failures are slow to diagnose — logs are verbose, screenshots are buried, and root-cause analysis requires deep context about the app. This agent closes that gap.

When a test fails, the agent:
1. **Captures** the Appium session state, device logs, and screenshot
2. **Sends** that context to Claude via MCP with a structured tool interface
3. **Reasons** about the failure — is it a selector issue, a timing problem, a real bug?
4. **Proposes** a fix or generates a corrected test step
5. **Streams** the entire reasoning process live to a React dashboard via SSE

The result: engineers see *why* a test failed and *what to do about it* — without digging through Appium logs manually.

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    React Dashboard                       │
│          (live SSE stream of agent reasoning)            │
└───────────────────────┬─────────────────────────────────┘
                        │ SSE
┌───────────────────────▼─────────────────────────────────┐
│                   FastAPI Backend                        │
│         /run-agent   /stream   /sessions                 │
└────────────┬──────────────────────────┬─────────────────┘
             │ MCP                      │ Appium WebDriver
┌────────────▼──────────┐    ┌──────────▼────────────────┐
│     Claude (claude-   │    │    iOS Simulator /         │
│     sonnet / opus)    │    │    Physical Device         │
│                       │    │                            │
│  Tools exposed:       │    │  - Launch app              │
│  - get_screen_state   │    │  - Find elements           │
│  - get_device_logs    │    │  - Tap / type / scroll     │
│  - take_screenshot    │    │  - Assert state            │
│  - run_appium_action  │    │                            │
└───────────────────────┘    └────────────────────────────┘
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| AI / Reasoning | Claude via Anthropic MCP |
| Mobile Automation | Appium 2.x (XCUITest driver) |
| Backend | FastAPI + asyncio |
| Streaming | Server-Sent Events (SSE) |
| Frontend | React 18 + Vite |
| Device | iOS Simulator / BrowserStack |

---

## Demo

> *(Screenshot of dashboard showing live agent reasoning stream)*

```
[agent] Analyzing failure: element not found — 'Login' button
[agent] Checking screen state... found 3 visible buttons
[agent] XPath selector appears stale after modal transition
[agent] Suggested fix: switch to accessibilityId="login-button"
[agent] Confidence: high — identical pattern seen in 2 prior sessions
```

---

## Getting Started

### Prerequisites

- Python 3.11+
- Node.js 18+
- Xcode + iOS Simulator (or BrowserStack credentials)
- Appium 2.x (`npm install -g appium`)
- Anthropic API key

### Setup

```bash
# Clone the repo
git clone https://github.com/ademdeniz/appium-ai-agent.git
cd appium-ai-agent

# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # add your ANTHROPIC_API_KEY

# Frontend
cd ../frontend
npm install

# Start everything
# Terminal 1: Appium server
appium

# Terminal 2: FastAPI backend
cd backend && uvicorn main:app --reload

# Terminal 3: React frontend
cd frontend && npm run dev
```

Open `http://localhost:5173` and run your first test session.

---

## Project Structure

```
appium-ai-agent/
├── backend/
│   ├── main.py              # FastAPI app, SSE endpoint
│   ├── agent.py             # MCP client + Claude reasoning loop
│   ├── appium_tools.py      # MCP tool implementations
│   ├── session_store.py     # In-memory session tracking
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── components/
│   │   │   ├── AgentStream.jsx   # SSE consumer + live log view
│   │   │   ├── SessionList.jsx
│   │   │   └── ScreenshotPanel.jsx
│   └── package.json
├── tests/
│   └── sample_test.py       # Example Appium test to run against agent
├── docs/
│   └── DESIGN.md            # Architecture decisions + tradeoffs
└── README.md
```

---

## Built On a Production Framework

This project is the open-source layer sitting on top of a production Appium 2 framework I built and maintain at my current company. That framework powers real iOS and Android test automation across multiple CI environments and includes:

- Java + TestNG + Appium 2 (XCUITest + UIAutomator2), Page Object Model
- Device config files per platform/OS version and BrowserStack cloud runner
- Per-persona account credential management for multi-account test coverage
- Emulator/simulator lifecycle scripts for local and CI runs
- Gradle build with flags for cloud vs. local device selection and account switching

The AI agent (this repo) plugs into that existing framework. It can invoke tests, capture session state, and stream Claude's reasoning back to the dashboard — without modifying the test code itself. Everything here is production-proven, not a toy project built for show.

---

## Why I Built This

Mobile test failures are one of the highest-friction parts of a QA engineer's day. After years working in iOS automation with Appium, I kept running into the same problem: a test fails in CI, the error is `NoSuchElementException`, and figuring out *why* requires pulling screenshots, reading XCUITest logs, and cross-referencing with recent app changes — often 20-30 minutes for a single failure.

I built this to explore whether an LLM with the right tools and context could do that triage autonomously. The answer is: mostly yes, and it's fast. Claude's ability to reason about structured state (element trees, logs, prior session history) and propose targeted fixes is surprisingly effective.

The secondary goal was learning MCP. This project gave me hands-on experience designing a tool interface that a model can reliably use — the biggest challenge was prompt engineering around tool call reliability and handling ambiguous screen states.

---

## What's Next

- [ ] Add BrowserStack integration for cloud device testing
- [ ] Persist sessions to SQLite for cross-run trend analysis
- [ ] Slack/webhook notifications when agent identifies a recurring failure pattern
- [ ] Support Android via UIAutomator2 driver

---

## Author

**Adem Garic** — SDET / QA Engineer
4+ years in mobile test automation (iOS, Appium, Selenium, BrowserStack)
[LinkedIn](https://linkedin.com/in/ademgaric) · [GitHub](https://github.com/ademdeniz)
