#!/usr/bin/env python3
"""
Trust-Edge AI Startup Team — Full 24/7 Cloud Runner (GitHub Actions + GitHub Pages + iPhone ntfy)
------------------------------------------------------------------------------------------------
ZERO laptop needed | ZERO credit card | $0/month forever!

Runs:
  - Full rotating mode (--mode=full): Executes all 8 agents (research, evaluator, tech, coder,
    business, pitch, creative, qa) + CEO synthesis using your 4 Gemini API keys from GitHub Secrets.
  - Pulse mode (--mode=pulse, default on 30-min cron): Runs ONE rotating agent per cycle + live
    readiness update so you stay WAY under free-tier API quotas & GitHub Action minutes while
    continuously refining your 29 Dec 2026 pitch deck 24/7!

Outputs:
  - docs/index.html      -> Gorgeous dark iPhone 13 Live Dashboard (served free on GitHub Pages)
  - 24x7_STATE.json      -> Persistent cloud state across all 24/7 runs
  - 24x7_HISTORY.md      -> Rolling 24h activity log
  - ntfy.sh push alert   -> Instant lock-screen notification on your iPhone 13!

Secrets come strictly from environment variables (NEVER hardcoded).
"""

from __future__ import annotations
import argparse
import datetime as dt
import html
import json
import os
import urllib.error
import urllib.request

KEYS = [
    k.strip() for k in [
        os.environ.get("GEMINI_KEY_1", ""),
        os.environ.get("GEMINI_KEY_2", ""),
        os.environ.get("GEMINI_KEY_3", ""),
        os.environ.get("GEMINI_KEY_4", ""),
        os.environ.get("GEMINI_KEY_PRIMARY", ""),
        os.environ.get("GEMINI_KEY_BACKUP", ""),
    ] if k.strip()
]
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "").strip()
STATE_FILE = "24x7_STATE.json"
HISTORY_FILE = "24x7_HISTORY.md"
DASHBOARD_FILE = os.path.join("docs", "index.html")
PITCH_UTC = dt.datetime(2026, 12, 29, 3, 30, 0, tzinfo=dt.timezone.utc)  # 09:00 IST

SHARED_BLOCK = """
PROJECT FACTS (Trust-Edge V3 design study)
- Vaccine cold-chain carrier concept. Target range 2-8 C.
- Pentagonal shell: flax composite with white BaSO4 coating. At least 15 mm EPP around a double-wall stainless vacuum vessel with thin reflective sheets.
- Full-bore opening 222 mm. Removable phase-change insert: CrodaTherm 5 + expanded graphite, 3.71 kg at an assumed 175 kJ/kg.
- Cavity 165 mm dia x 235 mm, 5.02 L gross, removable liner and vial trays.
- 70 mm insulated plug, quarter-turn bayonet, twin seals.
- Monitoring: vial-side probe, outside air sensor, Hall lid switch, freeze indicator, proposed PUF-enabled controller. Solar tile and LTO cell power electronics only, not cooling. NB-IoT + satellite messaging is a plan only.
- Research ideas only: water + zeolite recharge station; TiNiCuCo elastocaloric cooling.
- Stage: concept and 3D model. Heat loads are assumed and not recalculated for the wider neck.
- Team: up to 4 members, led by Hari Haran. Category: Student Innovator / Aspiring Entrepreneur, 18+.

RULES
- Use only these facts and verified public info. If something is unknown, write MISSING: <what>.
- Never invent numbers, test results, users, partners, patents or certificates.
- Tag each number [FILE], [WEB: link] or [ESTIMATE: method].
- Never state a cold hold time or say the carrier is safe for vaccines. It is untested.
- Write plain English that a student can say aloud. Keep under 350 words.
"""

AGENTS = [
    ("research", "Research Analyst",
     "List key sourced facts on: (1) vaccine cold-chain problems in India/Tamil Nadu, (2) last-mile carriers & users, (3) existing carriers & prices, (4) WHO PQS & Indian requirements. Mark anything unverified as MISSING: <what>."),
    ("evaluator", "NSA 6.0 Judge",
     "Score strictly: Innovation /45, Scalability /25, Economic Impact /20, Inclusivity & Diversity /10. Give score, evidence, what loses marks, and one fix possible before 29 Dec. Then list 10 hard panel questions with honest answers."),
    ("tech", "Engineering Lead",
     "List top 5 technical risks (freezing, Ø222 mm wide-neck heat leak, vacuum vessel strength, total weight, static e-ink badge). Design the smallest honest POC before 29 Dec using cheap parts + water vials (never real vaccines) + what it does NOT prove."),
    ("coder", "Embedded Developer",
     "Write Arduino-compatible firmware for DS18B20 temperature logging (CSV over Serial, flags < 2 C or > 8 C, handles disconnected sensor). Include wiring, complete code, 3 test cases, and state clearly it is untested on hardware."),
    ("business", "Business & Finance Lead",
     "Give paying customer vs end user, business model, prototype cost breakdown [ESTIMATE], expected unit price [ESTIMATE], economic impact, 12-month 4-milestone roadmap, and funding ask + use. Show arithmetic clearly."),
    ("pitch", "Pitch Lead",
     "Write 8 slides (Problem, Users, Solution, How it works, What is new, Proof & stage, Market & business model, Team & roadmap) with max 3 short bullets + visual each, then a 3-minute script split across the team."),
    ("creative", "Creative Director",
     "Write 5 image prompts (hero shot, exploded view, rural health worker concept, vial trays close-up, system diagram) + 4 video shot prompts (8 s each). Repeat: 'white pentagonal carrier with rounded corners, dark rim and foot collars, solar tile on the lid, recessed side grips. No logos, no real people, no text inside images. Concept render.'"),
    ("qa", "QA & Security Auditor",
     "Audit all outputs: every number tagged? No cold hold time or vaccine safety claim? No invented users, tests, partners, or patents? Stage stated honestly? No API keys, ID numbers, or phone numbers? Return PASS, or FAIL with exact fixes."),
]


def call_gemini(api_key: str, model: str, prompt: str) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=35) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()


def run_llm(prompt: str, key_offset: int = 0) -> tuple[str, str]:
    if not KEYS:
        return "no-key", "MISSING: Add GEMINI_KEY_1..4 in GitHub Repository Secrets to enable live AI runs."
    rotated = KEYS[key_offset % len(KEYS):] + KEYS[:key_offset % len(KEYS)]
    # Primary: Gemini 4 Helium; Backup: Gemini 3.5 Flash Lite so 24/7 cron never dies
    last_err = "unknown"
    for model in ("gemini-4-helium", "gemini-3.5-flash-lite"):
        for idx, k in enumerate(rotated):
            try:
                return f"{model} (key#{idx + 1})", call_gemini(k, model, prompt)
            except (urllib.error.URLError, urllib.error.HTTPError, KeyError, TimeoutError) as e:
                last_err = f"{model} key#{idx + 1}: {e}"
    return "fallback-offline", f"All Gemini keys temporarily busy ({last_err}). Will retry on next 30-min cycle."


def load_state() -> dict:
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {
        "run_count": 0,
        "next_agent_idx": 0,
        "last_run_ist": "Never",
        "last_agent": "none",
        "last_model": "none",
        "outputs": {},
        "logs": [],
    }


def save_state(state: dict) -> None:
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def render_history_md(state: dict) -> None:
    lines = ["# Trust-Edge 24/7 Cloud Activity Log (Laptop OFF)\n"]
    for item in state.get("logs", [])[:48]:
        lines.append(f"### Run #{item['run']} · {item['at_ist']} · `{item['agent']}` · `{item['model']}`")
        lines.append(f"> {item['snippet']}\n")
        lines.append("---\n")
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def render_iphone_dashboard(state: dict, hours_left: int) -> None:
    os.makedirs("docs", exist_ok=True)
    esc = lambda s: html.escape(str(s or ""))

    agent_cards = []
    for name, role, _ in AGENTS:
        rec = state.get("outputs", {}).get(name)
        if rec:
            badge = f"<span class='ok'>✓ {esc(rec['at_ist'])}</span>"
            body = f"<pre>{esc(rec['text'])}</pre>"
            model_tag = f"<span class='tag'>{esc(rec['model'])}</span>"
        else:
            badge = "<span class='pending'>Pending next cycle</span>"
            body = "<p class='muted'>Waiting for scheduled 24/7 rotation or full run.</p>"
            model_tag = ""
        agent_cards.append(
            f"<details class='card' {'open' if name == state.get('last_agent') else ''}>"
            f"<summary><b>{esc(name)}</b> · {esc(role)} {badge}</summary>"
            f"{model_tag}{body}</details>"
        )

    log_rows = "".join(
        f"<div class='log'><div class='lmeta'><b>#{esc(l['run'])}</b> · {esc(l['at_ist'])} · "
        f"<span class='accent'>{esc(l['agent'])}</span> · {esc(l['model'])}</div>"
        f"<div class='ltxt'>{esc(l['snippet'])}</div></div>"
        for l in state.get("logs", [])[:24]
    ) or "<p class='muted'>No runs logged yet.</p>"

    page = f"""<!DOCTYPE html><html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta http-equiv="refresh" content="60">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Trust-Edge">
<title>Trust-Edge 24/7 Live</title>
<style>
*{{box-sizing:border-box}}
body{{margin:0;padding:14px 14px 48px;font-family:-apple-system,BlinkMacSystemFont,'SF Pro Text',sans-serif;background:#071017;color:#eef4f8}}
.hero{{background:linear-gradient(135deg,#132535,#0c1923);border:1px solid #244056;border-radius:18px;padding:18px;margin-bottom:14px}}
h1{{margin:0 0 4px;font-size:21px;color:#ff6a2b}}
h2{{margin:18px 0 10px;font-size:15px;color:#8cdbd9}}
.sub{{font-size:12px;color:#9bb2c4}}
.pills{{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0 4px}}
.pill{{background:#1c3549;border:1px solid #2f516c;border-radius:999px;padding:5px 11px;font-size:12px;font-weight:600}}
.live{{color:#35e0a1;border-color:#207d5c}}
.card{{background:#0f1d28;border:1px solid #20374a;border-radius:14px;padding:12px 14px;margin-bottom:10px}}
summary{{cursor:pointer;list-style:none;display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:14px;flex-wrap:wrap}}
.ok{{color:#35e0a1;font-size:11px;font-weight:600}}
.pending{{color:#f7b955;font-size:11px}}
.tag{{display:inline-block;margin:8px 0 4px;padding:2px 8px;border-radius:6px;background:#1d3548;font-size:11px;color:#9fd3e8}}
pre{{margin:6px 0 0;white-space:pre-wrap;word-break:break-word;font-size:13px;line-height:1.45;font-family:inherit;color:#e6eef4}}
.log{{background:#0c1720;border:1px solid #1a2d3d;border-radius:12px;padding:10px 12px;margin-bottom:8px}}
.lmeta{{font-size:11px;color:#8ea6b9;margin-bottom:4px}}
.accent{{color:#ff884d;font-weight:700}}
.ltxt{{font-size:12.5px;color:#dce6ee;line-height:1.38}}
.muted{{color:#8da3b5;font-size:12px}}
</style></head><body>
<div class="hero">
  <h1>Trust-Edge 24/7 Cloud Live</h1>
  <div class="sub">$0/month · Zero Laptop · Auto-refreshes every 60s</div>
  <div class="pills">
    <span class="pill live">● LIVE</span>
    <span class="pill">{hours_left}h to NSA 6.0</span>
    <span class="pill">{esc(state.get('run_count', 0))} total runs</span>
    <span class="pill">Last: {esc(state.get('last_agent', 'none'))}</span>
  </div>
  <div class="sub" style="margin-top:8px">Updated: {esc(state.get('last_run_ist', 'Never'))}</div>
</div>
<h2>8-Agent Startup Team Outputs</h2>
{''.join(agent_cards)}
<h2>24-Hour Activity Timeline</h2>
{log_rows}
<div class="sub" style="text-align:center;margin-top:18px">Trust-Edge V3 · Screening outputs only — never claim vaccine safety without physical tests.</div>
</body></html>"""

    with open(DASHBOARD_FILE, "w", encoding="utf-8") as f:
        f.write(page)


def push_ntfy(title: str, body: str) -> None:
    if not NTFY_TOPIC:
        return
    try:
        req = urllib.request.Request(
            f"https://ntfy.sh/{NTFY_TOPIC}",
            data=body[:900].encode("utf-8"),
            headers={"Title": title, "Priority": "default", "Tags": "robot,rocket", "Content-Type": "text/plain; charset=utf-8"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            print(f"ntfy push HTTP {resp.status}")
    except Exception as e:
        print(f"ntfy warning: {e}")


def run_one_agent(state: dict, idx: int, hours_left: int, ist_str: str) -> tuple[str, str, str]:
    name, role, task = AGENTS[idx]
    prior_context = ""
    if name == "qa" and state.get("outputs"):
        prior_context = "\n\nPRIOR AGENT OUTPUTS TO AUDIT:\n" + "\n\n".join(
            f"[{k}]: {v['text'][:600]}" for k, v in state["outputs"].items() if k != "qa"
        )
    elif name in ("evaluator", "pitch", "business") and state.get("outputs", {}).get("research"):
        prior_context = "\n\nRESEARCH NOTES:\n" + state["outputs"]["research"]["text"][:800]

    prompt = (
        f"You are `{name}` ({role}) on the Trust-Edge student startup team preparing for National Startup Awards 6.0 on 29 Dec 2026.\n"
        f"Time: {ist_str} | Hours left to pitch: {hours_left}h\n\n"
        f"TASK:\n{task}{prior_context}\n{SHARED_BLOCK}"
    )
    model_used, text = run_llm(prompt, key_offset=state["run_count"] + idx)
    state["run_count"] = int(state.get("run_count", 0)) + 1
    state["last_run_ist"] = ist_str
    state["last_agent"] = name
    state["last_model"] = model_used
    state.setdefault("outputs", {})[name] = {"at_ist": ist_str, "model": model_used, "text": text}
    snippet = " ".join(text.replace("\n", " ").split())[:220]
    state.setdefault("logs", []).insert(0, {
        "run": state["run_count"], "at_ist": ist_str, "agent": name, "model": model_used, "snippet": snippet,
    })
    state["logs"] = state["logs"][:48]
    return name, model_used, text


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["pulse", "full", "render-only"], default="pulse")
    args = parser.parse_args()

    now_utc = dt.datetime.now(dt.timezone.utc)
    ist_str = (now_utc + dt.timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d %I:%M %p IST")
    hours_left = max(0, round((PITCH_UTC - now_utc).total_seconds() / 3600))

    state = load_state()
    if args.mode == "render-only":
        render_history_md(state)
        render_iphone_dashboard(state, hours_left)
        print("Rendered dashboard only.")
        return

    if args.mode == "full":
        for i in range(len(AGENTS)):
            n, m, _ = run_one_agent(state, i, hours_left, ist_str)
            print(f"FULL [{i+1}/{len(AGENTS)}] {n} -> {m}")
        title = f"Trust-Edge FULL 8-Agent Run Complete ({hours_left}h left)"
        body = f"All 8 agents refreshed at {ist_str}. Open your GitHub Pages live dashboard on iPhone 13!"
    else:
        idx = int(state.get("next_agent_idx", 0)) % len(AGENTS)
        name, model_used, text = run_one_agent(state, idx, hours_left, ist_str)
        state["next_agent_idx"] = (idx + 1) % len(AGENTS)
        title = f"Trust-Edge [{name}] Run #{state['run_count']} ({hours_left}h left)"
        body = f"Model: {model_used}\n\n{text}"

    save_state(state)
    render_history_md(state)
    render_iphone_dashboard(state, hours_left)
    push_ntfy(title, body)
    print(f"DONE | mode={args.mode} | runs={state['run_count']} | hours_left={hours_left}")


if __name__ == "__main__":
    main()
