#!/usr/bin/env python3
"""
Trust-Edge AI Startup Team — Galaxy Mission-Control 24/7 Cloud Runner
---------------------------------------------------------------------
Deadline: 28 December 2026, 5:00 PM IST (before NSA 6.0 pitch on 29 Dec 2026)
- Runs on GitHub Actions every 30 min (laptop OFF, $0/month, no credit card!)
- Sends a 24-hour Executive Digest + per-run alerts via ntfy.sh to iPhone 13
- Generates a 60fps Animated Galaxy Mission-Control dashboard at docs/index.html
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
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "").strip()
GH_MODELS_TOKEN = (
    os.environ.get("GH_MODELS_TOKEN", "").strip()
    or os.environ.get("GITHUB_TOKEN", "").strip()
)
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "").strip()
STATE_FILE = "24x7_STATE.json"
HISTORY_FILE = "24x7_HISTORY.md"
DASHBOARD_FILE = os.path.join("docs", "index.html")

# Exact user deadline: 28 December 2026, 5:00 PM IST = 2026-12-28 11:30:00 UTC
DEADLINE_UTC = dt.datetime(2026, 12, 28, 11, 30, 0, tzinfo=dt.timezone.utc)
DEADLINE_LABEL = "28 Dec 2026 · 5:00 PM IST"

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
    ("research", "Research Analyst", "#38bdf8",
     "Find sourced facts on vaccine cold-chain problems in India/TN, last-mile carriers & prices, and WHO PQS requirements.",
     "List key sourced facts on: (1) vaccine cold-chain problems in India/Tamil Nadu, (2) last-mile carriers & users, (3) existing carriers & prices, (4) WHO PQS & Indian requirements. Mark anything unverified as MISSING: <what>."),
    ("evaluator", "NSA 6.0 Judge", "#a78bfa",
     "Score strictly out of 100 against official NSA 6.0 criteria and prepare 10 hard panel Q&As.",
     "Score strictly: Innovation /45, Scalability /25, Economic Impact /20, Inclusivity & Diversity /10. Give score, evidence, what loses marks, and one fix possible before 28 Dec 5 PM. Then list 10 hard panel questions with honest answers."),
    ("tech", "Engineering Lead", "#2dd4bf",
     "Audit top 5 engineering risks (Ø222 mm wide neck, freezing, buckling, weight) and design an honest POC.",
     "List top 5 technical risks (freezing, Ø222 mm wide-neck heat leak, vacuum vessel strength, total weight, static e-ink badge). Design the smallest honest POC before 28 Dec 5 PM using cheap parts + water vials (never real vaccines) + what it does NOT prove."),
    ("coder", "Embedded Developer", "#34d399",
     "Write Arduino DS18B20 CSV temperature logger firmware, wiring, and 3 test cases.",
     "Write Arduino-compatible firmware for DS18B20 temperature logging (CSV over Serial, flags < 2 C or > 8 C, handles disconnected sensor). Include wiring, complete code, 3 test cases, and state clearly it is untested on hardware."),
    ("business", "Business & Finance", "#fbbf24",
     "Build customer model, prototype cost estimates, unit price, roadmap, and funding ask.",
     "Give paying customer vs end user, business model, prototype cost breakdown [ESTIMATE], expected unit price [ESTIMATE], economic impact, 12-month 4-milestone roadmap, and funding ask + use. Show arithmetic clearly."),
    ("pitch", "Pitch Lead", "#fb923c",
     "Write the 8-slide deck structure and timed 3-minute speaking script split across the team.",
     "Write 8 slides (Problem, Users, Solution, How it works, What is new, Proof & stage, Market & business model, Team & roadmap) with max 3 short bullets + visual each, then a 3-minute script split across the team."),
    ("creative", "Creative Director", "#f472b6",
     "Create 5 concept render image prompts and 4 eight-second video shot prompts.",
     "Write 5 image prompts (hero shot, exploded view, rural health worker concept, vial trays close-up, system diagram) + 4 video shot prompts (8 s each). Repeat: 'white pentagonal carrier with rounded corners, dark rim and foot collars, solar tile on the lid, recessed side grips. No logos, no real people, no text inside images. Concept render.'"),
    ("qa", "QA & Security Auditor", "#f87171",
     "Audit all agent outputs for unsupported claims, missing tags, safety violations, and secret leaks.",
     "Audit all outputs: every number tagged? No cold hold time or vaccine safety claim? No invented users, tests, partners, or patents? Stage stated honestly? No API keys, ID numbers, or phone numbers? Return PASS, or FAIL with exact fixes."),
]


def call_gemini(api_key: str, model: str, prompt: str, timeout_s: int = 18) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()


def call_openai_responses(api_key: str, model: str, prompt: str) -> str:
    url = "https://api.openai.com/v1/responses"
    body = json.dumps({"model": model, "input": prompt}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        if data.get("output_text"):
            return str(data["output_text"]).strip()
        for item in data.get("output", []):
            for part in item.get("content", []):
                if part.get("type") == "output_text" and part.get("text"):
                    return str(part["text"]).strip()
        raise KeyError("No output_text in Responses API reply")


def call_openai_compat(base_url: str, api_key: str, model: str, prompt: str) -> str:
    url = base_url.rstrip("/") + "/chat/completions"
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3,
    }).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=35) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"].strip()


def run_llm(prompt: str, key_offset: int = 0, prefer_gpt: bool = False) -> tuple[str, str]:
    last_err = "unknown"

    def try_gpt() -> tuple[str, str] | None:
        nonlocal last_err
        # 1) Direct OpenAI API key: try GPT-6.3 Astra (Responses API) first, then mini fallbacks
        if OPENAI_API_KEY:
            try:
                return "openai/gpt-6.3-astra", call_openai_responses(OPENAI_API_KEY, "gpt-6.3-astra", prompt)
            except Exception as e:
                last_err = f"openai/gpt-6.3-astra: {e}"
            for m in ("gpt-4o-mini", "gpt-4.1-mini"):
                try:
                    return f"openai/{m}", call_openai_compat("https://api.openai.com/v1", OPENAI_API_KEY, m, prompt)
                except Exception as e:
                    last_err = f"openai/{m}: {e}"
        # 2) FREE GitHub Models GPT (included in GitHub Actions with models: read!)
        if GH_MODELS_TOKEN:
            for m in ("openai/gpt-4o-mini", "openai/gpt-4.1-mini"):
                try:
                    return f"gh-models/{m}", call_openai_compat("https://models.github.ai/inference", GH_MODELS_TOKEN, m, prompt)
                except Exception as e:
                    last_err = f"gh-models/{m}: {e}"
        return None

    def try_gemini() -> tuple[str, str] | None:
        nonlocal last_err
        if not KEYS:
            return None
        rotated = KEYS[key_offset % len(KEYS):] + KEYS[:key_offset % len(KEYS)]
        # Fast path: try Gemini 3.5 Flash Lite first (~2-5s) if Helium is slow/overloaded,
        # or try 1 fast Helium probe (10s) then immediate Flash Lite across all keys!
        try:
            return f"gemini-4-helium (key#1)", call_gemini(rotated[0], "gemini-4-helium", prompt, timeout_s=10)
        except Exception as e:
            last_err = f"gemini-4-helium: {e}"
        for idx, k in enumerate(rotated):
            try:
                return f"gemini-3.5-flash-lite (key#{idx + 1})", call_gemini(k, "gemini-3.5-flash-lite", prompt, timeout_s=20)
            except Exception as e:
                last_err = f"gemini-3.5-flash-lite key#{idx + 1}: {e}"
        return None

    order = (try_gpt, try_gemini) if prefer_gpt else (try_gemini, try_gpt)
    for fn in order:
        res = fn()
        if res:
            return res

    if not KEYS and not OPENAI_API_KEY and not GH_MODELS_TOKEN:
        return "no-key", "MISSING: Add GEMINI_KEY_1..4 (and/or OPENAI_API_KEY) in GitHub Repository Secrets."
    return "fallback-offline", f"All Gemini & GPT providers temporarily busy ({last_err}). Will retry on next 30-min cycle."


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
        "last_daily_digest_iso": "",
        "deadline_iso": DEADLINE_UTC.isoformat(),
        "deadline_label": DEADLINE_LABEL,
        "outputs": {},
        "logs": [],
        "daily_digests": [],
    }


def save_state(state: dict) -> None:
    state["deadline_iso"] = DEADLINE_UTC.isoformat()
    state["deadline_label"] = DEADLINE_LABEL
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def render_history_md(state: dict) -> None:
    lines = [
        "# Trust-Edge 24/7 Cloud Activity Log",
        f"**Deadline:** {DEADLINE_LABEL}\n",
    ]
    for item in state.get("logs", [])[:48]:
        lines.append(f"### Run #{item['run']} · {item['at_ist']} · `{item['agent']}` · `{item['model']}`")
        lines.append(f"> {item['snippet']}\n")
        lines.append("---\n")
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def push_ntfy(title: str, body: str, tags: str = "robot,rocket", click_url: str = "https://hari241125.github.io/trust-edge-24x7/") -> None:
    if not NTFY_TOPIC:
        return
    try:
        # Pure ASCII header safety
        safe_title = title.encode("ascii", "ignore").decode("ascii").strip() or "Trust-Edge 24/7"
        req = urllib.request.Request(
            f"https://ntfy.sh/{NTFY_TOPIC}",
            data=body[:900].encode("utf-8"),
            headers={
                "Title": safe_title,
                "Priority": "default",
                "Tags": tags,
                "Click": click_url,
                "Content-Type": "text/plain; charset=utf-8",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            print(f"ntfy push HTTP {resp.status}")
    except Exception as e:
        print(f"ntfy warning: {e}")


def render_galaxy_dashboard(state: dict) -> None:
    os.makedirs("docs", exist_ok=True)
    # Embed sanitized initial JSON directly inside the HTML so it loads instantaneously with zero flash
    initial_json = json.dumps({
        "deadline_iso": DEADLINE_UTC.isoformat(),
        "deadline_label": DEADLINE_LABEL,
        "run_count": state.get("run_count", 0),
        "next_agent_idx": int(state.get("next_agent_idx", 0)) % len(AGENTS),
        "last_run_ist": state.get("last_run_ist", "Never"),
        "last_agent": state.get("last_agent", "none"),
        "last_model": state.get("last_model", "none"),
        "outputs": state.get("outputs", {}),
        "logs": state.get("logs", [])[:30],
        "daily_digests": state.get("daily_digests", [])[:7],
        "agents": [
            {"id": a[0], "role": a[1], "color": a[2], "mission": a[3]}
            for a in AGENTS
        ],
    }, ensure_ascii=False).replace("</", "<\\/")

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="Trust-Edge">
<meta name="theme-color" content="#040712">
<title>Trust-Edge · Galaxy Mission Control</title>
<style>
  :root {{
    --bg: #040712;
    --panel: rgba(11, 19, 38, 0.72);
    --border: rgba(120, 170, 255, 0.18);
    --text: #eef5ff;
    --muted: #93a8c7;
    --accent: #ff7a3d;
    --cyan: #38bdf8;
    --emerald: #34d399;
    --violet: #a78bfa;
    --amber: #fbbf24;
  }}
  * {{ box-sizing: border-box; -webkit-tap-highlight-color: transparent; }}
  html, body {{
    margin: 0; padding: 0; min-height: 100%;
    background: var(--bg); color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Segoe UI', Roboto, sans-serif;
    overflow-x: hidden;
  }}
  #galaxy {{
    position: fixed; inset: 0; width: 100%; height: 100%;
    z-index: 0; pointer-events: none;
  }}
  .shell {{
    position: relative; z-index: 1;
    max-width: 680px; margin: 0 auto;
    padding: max(14px, env(safe-area-inset-top)) 14px max(46px, env(safe-area-inset-bottom));
  }}
  .glass {{
    background: var(--panel);
    backdrop-filter: blur(18px) saturate(140%);
    -webkit-backdrop-filter: blur(18px) saturate(140%);
    border: 1px solid var(--border);
    border-radius: 20px;
    box-shadow: 0 12px 40px rgba(0, 0, 0, 0.45), inset 0 1px 0 rgba(255,255,255,0.06);
  }}
  .hero {{ padding: 18px 16px; margin-bottom: 14px; position: relative; overflow: hidden; }}
  .hero::after {{
    content: ""; position: absolute; inset: -1px; border-radius: 20px; pointer-events: none;
    background: linear-gradient(125deg, rgba(56,189,248,0.22), transparent 35%, rgba(167,139,250,0.2) 70%, rgba(255,122,61,0.22));
    mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
    -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
    -webkit-mask-composite: xor; mask-composite: exclude; padding: 1px;
  }}
  .top-row {{ display: flex; justify-content: space-between; align-items: center; gap: 10px; }}
  .brand h1 {{
    margin: 0; font-size: 22px; font-weight: 800; letter-spacing: -0.02em;
    background: linear-gradient(90deg, #fff, #7dd3fc 50%, #ff9a62);
    -webkit-background-clip: text; background-clip: text; color: transparent;
  }}
  .brand .sub {{ font-size: 12px; color: var(--muted); margin-top: 2px; }}
  .live-pill {{
    display: inline-flex; align-items: center; gap: 6px;
    padding: 5px 11px; border-radius: 999px; font-size: 11px; font-weight: 700;
    background: rgba(52, 211, 153, 0.14); border: 1px solid rgba(52, 211, 153, 0.4); color: var(--emerald);
    white-space: nowrap;
  }}
  .dot {{
    width: 7px; height: 7px; border-radius: 50%; background: var(--emerald);
    box-shadow: 0 0 10px var(--emerald); animation: pulse 1.8s ease-in-out infinite;
  }}
  @keyframes pulse {{ 0%,100% {{ transform: scale(1); opacity: 1; }} 50% {{ transform: scale(1.45); opacity: 0.45; }} }}

  .countdown {{
    display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin: 14px 0 12px;
  }}
  .cbox {{
    background: rgba(5, 10, 24, 0.65); border: 1px solid rgba(125,211,252,0.16);
    border-radius: 14px; padding: 10px 6px; text-align: center;
  }}
  .cnum {{ font-size: 22px; font-weight: 800; font-variant-numeric: tabular-nums; color: #fff; }}
  .clbl {{ font-size: 10px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.08em; margin-top: 2px; }}

  .bar-wrap {{
    height: 10px; border-radius: 999px; background: rgba(255,255,255,0.08);
    overflow: hidden; position: relative; margin: 10px 0 6px;
  }}
  .bar-fill {{
    height: 100%; border-radius: 999px; width: 0%;
    background: linear-gradient(90deg, #38bdf8, #a78bfa, #ff7a3d, #34d399);
    background-size: 240% 100%;
    transition: width 1.1s cubic-bezier(.22,1,.36,1);
    animation: shimmer 3.5s linear infinite;
    box-shadow: 0 0 18px rgba(56,189,248,0.55);
  }}
  @keyframes shimmer {{ 0% {{ background-position: 0% 50%; }} 100% {{ background-position: 240% 50%; }} }}
  .prog-meta {{ display: flex; justify-content: space-between; font-size: 12px; color: var(--muted); }}

  .orbit-card {{ padding: 10px 10px 12px; margin-bottom: 14px; text-align: center; }}
  #orbitCanvas {{ width: 100%; height: 290px; display: block; border-radius: 14px; touch-action: manipulation; }}
  .orbit-tip {{ font-size: 11px; color: var(--muted); margin-top: 6px; }}

  .actions {{ display: flex; gap: 8px; flex-wrap: wrap; margin-top: 10px; }}
  .btn {{
    flex: 1; min-width: 120px; border: 0; border-radius: 12px; padding: 11px 14px;
    font-size: 12.5px; font-weight: 700; color: #fff; cursor: pointer; text-align: center;
    text-decoration: none; transition: transform .18s ease, box-shadow .18s ease;
  }}
  .btn:active {{ transform: scale(0.96); }}
  .btn-warp {{ background: linear-gradient(135deg, #6366f1, #ec4899); box-shadow: 0 6px 20px rgba(168,85,247,0.35); }}
  .btn-run {{ background: linear-gradient(135deg, #ff7a3d, #f59e0b); box-shadow: 0 6px 20px rgba(255,122,61,0.32); }}
  .btn-alt {{ background: rgba(56,189,248,0.16); border: 1px solid rgba(56,189,248,0.4); color: #bae6fd; }}

  .next-card {{
    padding: 15px 16px; margin-bottom: 14px; position: relative; overflow: hidden;
    border-color: rgba(251, 191, 36, 0.35);
    background: linear-gradient(135deg, rgba(25,20,50,0.82), rgba(14,25,44,0.82));
  }}
  .next-eyebrow {{ font-size: 10.5px; font-weight: 800; letter-spacing: 0.12em; color: var(--amber); text-transform: uppercase; }}
  .next-title {{ font-size: 17px; font-weight: 800; margin: 4px 0; }}
  .next-desc {{ font-size: 12.5px; color: #cbd8eb; line-height: 1.45; }}

  h2.sec {{
    font-size: 13px; text-transform: uppercase; letter-spacing: 0.1em;
    color: #93c5fd; margin: 18px 4px 10px; display: flex; align-items: center; gap: 8px;
  }}

  /* Full Visual Flow Pipeline */
  .flow {{ display: flex; flex-direction: column; gap: 8px; margin-bottom: 14px; }}
  .fstep {{
    display: grid; grid-template-columns: 36px 1fr auto; align-items: center; gap: 10px;
    padding: 12px 13px; border-radius: 15px; background: var(--panel);
    border: 1px solid var(--border); position: relative;
    transition: transform .2s ease, border-color .3s ease;
  }}
  .fstep.done {{ border-color: rgba(52,211,153,0.42); }}
  .fstep.next {{
    border-color: rgba(251,191,36,0.65);
    box-shadow: 0 0 22px rgba(251,191,36,0.18);
    animation: nextGlow 2.4s ease-in-out infinite;
  }}
  @keyframes nextGlow {{
    0%,100% {{ box-shadow: 0 0 12px rgba(251,191,36,0.14); }}
    50% {{ box-shadow: 0 0 28px rgba(251,191,36,0.34); }}
  }}
  .fnum {{
    width: 34px; height: 34px; border-radius: 50%; display: grid; place-items: center;
    font-weight: 800; font-size: 13px; background: rgba(255,255,255,0.06); color: #fff;
  }}
  .fstep.done .fnum {{ background: rgba(52,211,153,0.2); color: var(--emerald); }}
  .fstep.next .fnum {{ background: rgba(251,191,36,0.22); color: var(--amber); }}
  .finfo b {{ font-size: 14px; display: block; }}
  .finfo span {{ font-size: 11.5px; color: var(--muted); }}
  .badge {{
    font-size: 10px; font-weight: 800; padding: 4px 8px; border-radius: 999px;
    letter-spacing: 0.05em; text-transform: uppercase; white-space: nowrap;
  }}
  .b-done {{ background: rgba(52,211,153,0.16); color: var(--emerald); }}
  .b-next {{ background: rgba(251,191,36,0.2); color: var(--amber); }}
  .b-wait {{ background: rgba(148,163,184,0.14); color: #94a3b8; }}

  details.acard {{
    background: var(--panel); border: 1px solid var(--border); border-radius: 16px;
    padding: 12px 14px; margin-bottom: 10px;
  }}
  details.acard[open] {{ border-color: rgba(56,189,248,0.45); }}
  details.acard summary {{
    list-style: none; cursor: pointer; display: flex; justify-content: space-between;
    align-items: center; gap: 8px; font-size: 14px; font-weight: 700;
  }}
  details.acard summary::-webkit-details-marker {{ display: none; }}
  .mtag {{
    display: inline-block; margin: 10px 0 4px; padding: 3px 8px; border-radius: 6px;
    font-size: 10.5px; background: rgba(56,189,248,0.14); color: #7dd3fc;
  }}
  pre.out {{
    margin: 6px 0 0; padding: 11px; border-radius: 12px;
    background: rgba(2, 6, 16, 0.78); border: 1px solid rgba(255,255,255,0.06);
    white-space: pre-wrap; word-break: break-word; font-size: 12.5px; line-height: 1.48;
    color: #e2eeff; font-family: inherit; max-height: 55vh; overflow-y: auto;
  }}
  .copy-btn {{
    margin-top: 8px; padding: 6px 12px; border-radius: 8px; font-size: 11px; font-weight: 700;
    background: rgba(255,255,255,0.08); color: #dbeafe; border: 1px solid rgba(255,255,255,0.14);
    cursor: pointer;
  }}

  .log-item {{
    padding: 11px 13px; border-radius: 14px; background: rgba(8, 15, 30, 0.72);
    border: 1px solid rgba(120,170,255,0.12); margin-bottom: 8px;
  }}
  .lmeta {{ font-size: 11px; color: var(--muted); margin-bottom: 4px; }}
  .lmeta b {{ color: #7dd3fc; }}
  .ltxt {{ font-size: 12.5px; color: #dbe8f8; line-height: 1.4; }}
  .foot {{ text-align: center; font-size: 11px; color: var(--muted); margin-top: 22px; line-height: 1.5; }}

  @media (prefers-reduced-motion: reduce) {{
    .dot, .bar-fill, .fstep.next {{ animation: none !important; }}
  }}
</style>
</head>
<body>
<canvas id="galaxy" aria-hidden="true"></canvas>
<div class="shell">

  <section class="glass hero">
    <div class="top-row">
      <div class="brand">
        <h1>Trust-Edge Galaxy HQ</h1>
        <div class="sub">24/7 Cloud Startup Team · Deadline: <b id="dlLabel">{html.escape(DEADLINE_LABEL)}</b></div>
      </div>
      <div class="live-pill"><span class="dot"></span>LIVE 24/7</div>
    </div>

    <div class="countdown" aria-label="Countdown to deadline">
      <div class="cbox"><div class="cnum" id="cdD">--</div><div class="clbl">Days</div></div>
      <div class="cbox"><div class="cnum" id="cdH">--</div><div class="clbl">Hours</div></div>
      <div class="cbox"><div class="cnum" id="cdM">--</div><div class="clbl">Min</div></div>
      <div class="cbox"><div class="cnum" id="cdS">--</div><div class="clbl">Sec</div></div>
    </div>

    <div class="bar-wrap"><div class="bar-fill" id="pBar"></div></div>
    <div class="prog-meta">
      <span id="pText">0 / 8 Agents Complete</span>
      <span id="runMeta">0 total runs</span>
    </div>

    <div class="actions">
      <button class="btn btn-warp" id="warpBtn">✦ Galaxy Finish Burst</button>
      <a class="btn btn-alt" href="trust_edge_3d.html?v=2">🧊 3D Concept</a>
      <a class="btn btn-alt" href="final_pitch_pack.html">📄 PDF Report</a>
      <a class="btn btn-run" href="https://github.com/hari241125/trust-edge-24x7/actions" target="_blank" rel="noopener">▶ Trigger Full Run</a>
      <button class="btn btn-alt" id="refreshBtn">↻ Sync Live</button>
    </div>
  </section>

  <section class="glass orbit-card">
    <canvas id="orbitCanvas" aria-label="Interactive orbital agent galaxy"></canvas>
    <div class="orbit-tip">Glowing beams = finished tasks · Pulsing gold ring = next agent · Tap any planet to open its output</div>
  </section>

  <section class="glass next-card" id="nextCard">
    <div class="next-eyebrow">⚡ What Your Agent Will Do Next</div>
    <div class="next-title" id="nextTitle">Loading queue...</div>
    <div class="next-desc" id="nextDesc"></div>
    <div class="sub" style="margin-top:8px" id="nextTiming">Auto-runs every 30 min · 24h Executive Digest pushed to iPhone ntfy</div>
  </section>

  <h2 class="sec">Full 8-Agent Mission Flow</h2>
  <div class="flow" id="flowList"></div>

  <h2 class="sec">24-Hour Executive Briefings</h2>
  <div id="digestList"></div>

  <h2 class="sec">Agent Deliverables (Tap to Open)</h2>
  <div id="outputsList"></div>

  <h2 class="sec">Live 24-Hour Activity Timeline</h2>
  <div id="timelineList"></div>

  <div class="foot">
    Last synced: <span id="syncTime">--</span><br>
    Trust-Edge V3 · Screening outputs only — physical chamber testing required before vaccine claims.
  </div>
</div>

<script>
const INITIAL_STATE = {initial_json};
let STATE = INITIAL_STATE;
const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

const esc = (s) => String(s || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');

function renderUI() {{
  const agents = STATE.agents || [];
  const outputs = STATE.outputs || {{}};
  const doneCount = agents.filter(a => outputs[a.id]).length;
  const pct = agents.length ? Math.round((doneCount / agents.length) * 100) : 0;
  document.getElementById('pBar').style.width = pct + '%';
  document.getElementById('pText').textContent = doneCount + ' / ' + agents.length + ' Agents Complete (' + pct + '%)';
  document.getElementById('runMeta').textContent = (STATE.run_count || 0) + ' total runs · Last: ' + (STATE.last_run_ist || 'Never');
  document.getElementById('syncTime').textContent = new Date().toLocaleTimeString('en-IN', {{ hour12: true }});

  const nextIdx = (STATE.next_agent_idx || 0) % Math.max(1, agents.length);
  const nextAg = agents[nextIdx] || {{ id: 'research', role: 'Research Analyst', mission: '' }};
  document.getElementById('nextTitle').textContent = (doneCount === agents.length ? '🔄 Refresh Cycle: ' : 'Step ' + (nextIdx + 1) + ': ') + nextAg.id.toUpperCase() + ' — ' + nextAg.role;
  document.getElementById('nextDesc').textContent = nextAg.mission;

  // Flow pipeline
  document.getElementById('flowList').innerHTML = agents.map((a, i) => {{
    const isDone = Boolean(outputs[a.id]);
    const isNext = i === nextIdx;
    const cls = isNext ? 'next' : (isDone ? 'done' : '');
    const badge = isNext ? '<span class="badge b-next">NEXT UP</span>' : (isDone ? '<span class="badge b-done">✓ DONE</span>' : '<span class="badge b-wait">QUEUED</span>');
    return `<div class="fstep ${{cls}}" data-agent="${{esc(a.id)}}" style="cursor:pointer">
      <div class="fnum" style="border:1px solid ${{a.color}}66">${{isDone ? '✓' : (i + 1)}}</div>
      <div class="finfo"><b>${{esc(a.id)}} · ${{esc(a.role)}}</b><span>${{esc(a.mission)}}</span></div>
      ${{badge}}
    </div>`;
  }}).join('');
  document.querySelectorAll('.fstep').forEach(el => {{
    el.onclick = () => focusAgentCard(el.dataset.agent);
  }});

  // Daily digests
  const digs = STATE.daily_digests || [];
  document.getElementById('digestList').innerHTML = digs.length
    ? digs.map(d => `<div class="log-item"><div class="lmeta"><b>24h Digest · ${{esc(d.at_ist)}}</b> · ${{esc(d.done)}}/8 done · ${{esc(d.hours_left)}}h left</div><div class="ltxt">${{esc(d.summary)}}</div></div>`).join('')
    : '<div class="log-item"><div class="ltxt" style="color:var(--muted)">Daily 24-hour executive summary sends automatically to your iPhone 13 ntfy app and appears here after the first full cycle.</div></div>';

  // Outputs accordion
  document.getElementById('outputsList').innerHTML = agents.map(a => {{
    const rec = outputs[a.id];
    const openAttr = a.id === STATE.last_agent ? ' open' : '';
    if (!rec) {{
      return `<details class="acard" id="card-${{esc(a.id)}}"${{openAttr}}>
        <summary><span><span style="color:${{a.color}}">●</span> ${{esc(a.id)}} · ${{esc(a.role)}}</span><span class="badge b-wait">PENDING</span></summary>
        <p class="sub" style="margin:10px 0 2px">Scheduled next in rotation: ${{esc(a.mission)}}</p>
      </details>`;
    }}
    return `<details class="acard" id="card-${{esc(a.id)}}"${{openAttr}}>
      <summary><span><span style="color:${{a.color}}">●</span> ${{esc(a.id)}} · ${{esc(a.role)}} <span class="mtag" style="margin:0 0 0 4px">v${{esc(rec.version || 1)}}</span></span><span class="badge b-done">✓ ${{esc(rec.at_ist)}}</span></summary>
      <span class="mtag">${{esc(rec.model)}}</span>
      <pre class="out">${{esc(rec.text)}}</pre>
      <button class="copy-btn" data-copy="${{esc(a.id)}}">Copy Deliverable</button>
    </details>`;
  }}).join('');
  document.querySelectorAll('.copy-btn').forEach(btn => {{
    btn.onclick = () => {{
      const rec = outputs[btn.dataset.copy];
      if (!rec) return;
      navigator.clipboard?.writeText(rec.text);
      btn.textContent = '✓ Copied!';
      setTimeout(() => btn.textContent = 'Copy Deliverable', 1500);
    }};
  }});

  // Timeline
  const logs = STATE.logs || [];
  document.getElementById('timelineList').innerHTML = logs.length
    ? logs.map(l => `<div class="log-item"><div class="lmeta"><b>#${{esc(l.run)}}</b> · ${{esc(l.at_ist)}} · <b style="color:#ff9a62">${{esc(l.agent)}}</b> · ${{esc(l.model)}}</div><div class="ltxt">${{esc(l.snippet)}}</div></div>`).join('')
    : '<div class="log-item"><div class="ltxt" style="color:var(--muted)">Waiting for first scheduled run...</div></div>';

  if (doneCount === agents.length && agents.length > 0 && !window._autoBursted) {{
    window._autoBursted = true;
    setTimeout(triggerSupernova, 900);
  }}
}}

function focusAgentCard(id) {{
  const el = document.getElementById('card-' + id);
  if (!el) return;
  el.open = true;
  el.scrollIntoView({{ behavior: reduceMotion ? 'auto' : 'smooth', block: 'center' }});
  triggerSupernova();
}}

// Live 1-second Countdown to 28 Dec 2026 5:00 PM IST
function tickCountdown() {{
  const target = new Date(STATE.deadline_iso).getTime();
  const diff = Math.max(0, target - Date.now());
  const d = Math.floor(diff / 86400000);
  const h = Math.floor((diff % 86400000) / 3600000);
  const m = Math.floor((diff % 3600000) / 60000);
  const s = Math.floor((diff % 60000) / 1000);
  document.getElementById('cdD').textContent = String(d).padStart(2, '0');
  document.getElementById('cdH').textContent = String(h).padStart(2, '0');
  document.getElementById('cdM').textContent = String(m).padStart(2, '0');
  document.getElementById('cdS').textContent = String(s).padStart(2, '0');
}}
setInterval(tickCountdown, 1000);
tickCountdown();

// Smooth background sync from 24x7_STATE.json (no jarring full-page reload!)
async function syncLiveState() {{
  try {{
    const res = await fetch('../24x7_STATE.json?t=' + Date.now(), {{ cache: 'no-store' }});
    if (!res.ok) return;
    const fresh = await res.json();
    STATE = {{ ...STATE, ...fresh, agents: STATE.agents }};
    renderUI();
  }} catch (e) {{ /* local file preview */ }}
}}
setInterval(syncLiveState, 30000);
document.getElementById('refreshBtn').onclick = () => {{ syncLiveState(); triggerSupernova(); }};

// =========================================================================
// 1. DEEP-SPACE GALAXY BACKGROUND CANVAS (Stars, Nebulae, Shooting Stars, Supernova)
// =========================================================================
const gCanvas = document.getElementById('galaxy');
const gCtx = gCanvas.getContext('2d');
let gw = 0, gh = 0, dpr = Math.min(2, window.devicePixelRatio || 1);
const stars = [], comets = [], burst = [];

function resizeGalaxy() {{
  gw = window.innerWidth; gh = window.innerHeight;
  gCanvas.width = gw * dpr; gCanvas.height = gh * dpr;
  gCtx.setTransform(dpr, 0, 0, dpr, 0, 0);
}}
resizeGalaxy();
window.addEventListener('resize', resizeGalaxy);

for (let i = 0; i < 160; i++) {{
  stars.push({{
    x: Math.random(), y: Math.random(),
    r: Math.random() * 1.8 + 0.3,
    spd: Math.random() * 0.00018 + 0.00004,
    ph: Math.random() * Math.PI * 2,
    hue: ['#ffffff', '#bae6fd', '#ddd6fe', '#fde68a'][i % 4],
  }});
}}

function triggerSupernova() {{
  const cx = gw / 2, cy = Math.min(gh * 0.32, 260);
  const colors = ['#38bdf8', '#a78bfa', '#ff7a3d', '#34d399', '#fbbf24', '#f472b6', '#ffffff'];
  for (let i = 0; i < 75; i++) {{
    const ang = Math.random() * Math.PI * 2;
    const spd = Math.random() * 5.2 + 1.4;
    burst.push({{
      x: cx, y: cy, vx: Math.cos(ang) * spd, vy: Math.sin(ang) * spd,
      life: 1, decay: Math.random() * 0.018 + 0.012,
      r: Math.random() * 3.2 + 1.2,
      color: colors[i % colors.length],
    }});
  }}
}}
document.getElementById('warpBtn').onclick = triggerSupernova;

let gt = 0;
function drawGalaxy() {{
  gt += 0.012;
  gCtx.fillStyle = '#040712';
  gCtx.fillRect(0, 0, gw, gh);

  // Drifting nebula glows
  const nebulae = [
    [gw * (0.2 + Math.sin(gt * 0.3) * 0.08), gh * 0.22, 280, 'rgba(56,189,248,0.16)'],
    [gw * (0.82 + Math.cos(gt * 0.25) * 0.06), gh * 0.48, 320, 'rgba(139,92,246,0.16)'],
    [gw * 0.5, gh * (0.84 + Math.sin(gt * 0.2) * 0.05), 300, 'rgba(255,122,61,0.11)'],
  ];
  for (const [nx, ny, nr, col] of nebulae) {{
    const rg = gCtx.createRadialGradient(nx, ny, 0, nx, ny, nr);
    rg.addColorStop(0, col); rg.addColorStop(1, 'transparent');
    gCtx.fillStyle = rg; gCtx.beginPath(); gCtx.arc(nx, ny, nr, 0, Math.PI * 2); gCtx.fill();
  }}

  // Twinkling stars
  for (const s of stars) {{
    if (!reduceMotion) s.y = (s.y + s.spd) % 1;
    const tw = 0.45 + 0.55 * Math.sin(gt * 2.2 + s.ph);
    gCtx.globalAlpha = tw;
    gCtx.fillStyle = s.hue;
    gCtx.beginPath();
    gCtx.arc(s.x * gw, s.y * gh, s.r, 0, Math.PI * 2);
    gCtx.fill();
  }}
  gCtx.globalAlpha = 1;

  // Occasional shooting stars
  if (!reduceMotion && Math.random() < 0.015) {{
    comets.push({{ x: Math.random() * gw * 0.8, y: Math.random() * gh * 0.4, vx: 6 + Math.random() * 4, vy: 3 + Math.random() * 2, life: 1 }});
  }}
  for (let i = comets.length - 1; i >= 0; i--) {{
    const c = comets[i];
    c.x += c.vx; c.y += c.vy; c.life -= 0.025;
    if (c.life <= 0) {{ comets.splice(i, 1); continue; }}
    const lg = gCtx.createLinearGradient(c.x, c.y, c.x - c.vx * 10, c.y - c.vy * 10);
    lg.addColorStop(0, `rgba(255,255,255,${{c.life}})`);
    lg.addColorStop(1, 'transparent');
    gCtx.strokeStyle = lg; gCtx.lineWidth = 2;
    gCtx.beginPath(); gCtx.moveTo(c.x, c.y); gCtx.lineTo(c.x - c.vx * 10, c.y - c.vy * 10); gCtx.stroke();
  }}

  // Supernova celebration burst
  for (let i = burst.length - 1; i >= 0; i--) {{
    const p = burst[i];
    p.x += p.vx; p.y += p.vy; p.vx *= 0.97; p.vy *= 0.97; p.life -= p.decay;
    if (p.life <= 0) {{ burst.splice(i, 1); continue; }}
    gCtx.globalAlpha = p.life;
    gCtx.fillStyle = p.color;
    gCtx.beginPath(); gCtx.arc(p.x, p.y, p.r * p.life, 0, Math.PI * 2); gCtx.fill();
  }}
  gCtx.globalAlpha = 1;
  if (!reduceMotion) requestAnimationFrame(drawGalaxy);
}}
drawGalaxy();

// =========================================================================
// 2. INTERACTIVE ORBITAL AGENT CONSTELLATION (CEO Sun + 8 Orbiting Planets)
// =========================================================================
const oCanvas = document.getElementById('orbitCanvas');
const oCtx = oCanvas.getContext('2d');
let planetHits = [];

function resizeOrbit() {{
  const rect = oCanvas.getBoundingClientRect();
  oCanvas.width = rect.width * dpr; oCanvas.height = rect.height * dpr;
  oCtx.setTransform(dpr, 0, 0, dpr, 0, 0);
}}
resizeOrbit();
window.addEventListener('resize', resizeOrbit);

let ot = 0;
function drawOrbit() {{
  const rect = oCanvas.getBoundingClientRect();
  const w = rect.width, h = rect.height;
  const cx = w / 2, cy = h / 2;
  const rInner = Math.min(w, h) * 0.25;
  const rOuter = Math.min(w, h) * 0.40;
  ot += reduceMotion ? 0 : 0.008;

  oCtx.clearRect(0, 0, w, h);

  // Orbit rings
  [rInner, rOuter].forEach((r, idx) => {{
    oCtx.strokeStyle = idx === 0 ? 'rgba(56,189,248,0.22)' : 'rgba(167,139,250,0.20)';
    oCtx.lineWidth = 1;
    oCtx.setLineDash([4, 6]);
    oCtx.beginPath(); oCtx.arc(cx, cy, r, 0, Math.PI * 2); oCtx.stroke();
  }});
  oCtx.setLineDash([]);

  const agents = STATE.agents || [];
  const outputs = STATE.outputs || {{}};
  const nextIdx = (STATE.next_agent_idx || 0) % Math.max(1, agents.length);
  planetHits = [];

  // Beams & orbiting agent planets
  agents.forEach((a, i) => {{
    const isInner = i % 2 === 0;
    const rad = isInner ? rInner : rOuter;
    const speed = isInner ? 0.55 : -0.35;
    const angle = (i / agents.length) * Math.PI * 2 + ot * speed;
    const px = cx + Math.cos(angle) * rad;
    const py = cy + Math.sin(angle) * rad;
    const isDone = Boolean(outputs[a.id]);
    const isNext = i === nextIdx;

    // Energy beam to CEO core
    if (isDone || isNext) {{
      const bg = oCtx.createLinearGradient(cx, cy, px, py);
      bg.addColorStop(0, isNext ? 'rgba(251,191,36,0.75)' : a.color + 'cc');
      bg.addColorStop(1, 'transparent');
      oCtx.strokeStyle = bg;
      oCtx.lineWidth = isNext ? 2.4 : 1.5;
      oCtx.beginPath(); oCtx.moveTo(cx, cy); oCtx.lineTo(px, py); oCtx.stroke();
    }}

    // Halo ring
    if (isNext) {{
      const pulseR = 16 + Math.sin(ot * 6) * 5;
      oCtx.strokeStyle = '#fbbf24';
      oCtx.lineWidth = 2;
      oCtx.beginPath(); oCtx.arc(px, py, pulseR, 0, Math.PI * 2); oCtx.stroke();
    }}

    // Planet body
    const pg = oCtx.createRadialGradient(px - 3, py - 3, 2, px, py, 13);
    pg.addColorStop(0, '#fff');
    pg.addColorStop(0.35, isDone ? a.color : (isNext ? '#fbbf24' : '#475569'));
    pg.addColorStop(1, 'rgba(0,0,0,0.6)');
    oCtx.fillStyle = pg;
    oCtx.beginPath(); oCtx.arc(px, py, isNext ? 12 : (isDone ? 10 : 8), 0, Math.PI * 2); oCtx.fill();

    // Label
    oCtx.font = '700 10.5px -apple-system, sans-serif';
    oCtx.fillStyle = isNext ? '#fde68a' : (isDone ? '#e2f4ff' : '#94a3b8');
    oCtx.textAlign = 'center';
    oCtx.fillText(a.id, px, py + 22);

    planetHits.push({{ id: a.id, x: px, y: py, r: 22 }});
  }});

  // Central pulsing CEO core star
  const glow = oCtx.createRadialGradient(cx, cy, 4, cx, cy, 38 + Math.sin(ot * 4) * 5);
  glow.addColorStop(0, '#ffffff');
  glow.addColorStop(0.28, '#ff7a3d');
  glow.addColorStop(0.65, 'rgba(139,92,246,0.35)');
  glow.addColorStop(1, 'transparent');
  oCtx.fillStyle = glow;
  oCtx.beginPath(); oCtx.arc(cx, cy, 42, 0, Math.PI * 2); oCtx.fill();

  oCtx.font = '800 11px -apple-system, sans-serif';
  oCtx.fillStyle = '#fff';
  oCtx.textAlign = 'center';
  oCtx.textBaseline = 'middle';
  oCtx.fillText('CEO', cx, cy);

  if (!reduceMotion) requestAnimationFrame(drawOrbit);
}}
drawOrbit();

oCanvas.addEventListener('click', (e) => {{
  const r = oCanvas.getBoundingClientRect();
  const mx = e.clientX - r.left, my = e.clientY - r.top;
  const hit = planetHits.find(p => Math.hypot(p.x - mx, p.y - my) <= p.r);
  if (hit) focusAgentCard(hit.id);
}});

renderUI();
</script>
</body>
</html>"""
    with open(DASHBOARD_FILE, "w", encoding="utf-8") as f:
        f.write(page)


def maybe_send_daily_digest(state: dict, now_utc: dt.datetime, ist_str: str, hours_left: int) -> None:
    last_iso = state.get("last_daily_digest_iso", "")
    should_send = not last_iso
    if last_iso:
        try:
            elapsed_h = (now_utc - dt.datetime.fromisoformat(last_iso)).total_seconds() / 3600
            should_send = elapsed_h >= 24.0
        except Exception:
            should_send = True
    if not should_send:
        return
    done_ids = [a[0] for a in AGENTS if a[0] in state.get("outputs", {})]
    missing_ids = [a[0] for a in AGENTS if a[0] not in state.get("outputs", {})]
    next_ag = AGENTS[int(state.get("next_agent_idx", 0)) % len(AGENTS)][0]
    summary = (
        f"24h Digest ({hours_left}h to 28 Dec 5 PM IST): "
        f"{len(done_ids)}/8 done ({', '.join(done_ids) or 'none'}). "
        f"Remaining: {', '.join(missing_ids) or 'all refreshed!'}. "
        f"Next up: {next_ag}."
    )
    state["last_daily_digest_iso"] = now_utc.isoformat()
    state.setdefault("daily_digests", []).insert(0, {
        "at_ist": ist_str, "done": len(done_ids), "hours_left": hours_left, "summary": summary,
    })
    state["daily_digests"] = state["daily_digests"][:14]
    push_ntfy(f"Trust-Edge 24h Digest ({len(done_ids)}/8 done)", summary, tags="calendar,star")


FINAL_HTML_FILE = os.path.join("docs", "final_pitch_pack.html")
FINAL_MD_FILE = "TRUST_EDGE_FINAL_SUBMISSION.md"


def generate_final_bundle(state: dict, ist_str: str) -> None:
    outputs = state.get("outputs", {})
    md_parts = [
        "# Trust-Edge V3 — Final National Startup Awards 6.0 Pitch Pack",
        f"- **Generated:** {ist_str}",
        f"- **Deadline:** {DEADLINE_LABEL}",
        f"- **Total Cloud Runs:** {state.get('run_count', 0)}",
        "",
        "> **Disclaimer:** Concept & design study only. Heat loads are NOT recalculated for the wider Ø222 mm neck. Never claim a verified cold hold time or vaccine safety without physical chamber tests.",
        "",
    ]
    html_sections = []
    model_rows_md = ["| Agent | Role | Version | AI Model Used | Updated (IST) |", "| :--- | :--- | :--- | :--- | :--- |"]
    model_rows_html = []
    for name, role, color, mission, _ in AGENTS:
        rec = outputs.get(name, {})
        ver = rec.get("version", 1)
        mdl = rec.get("model", "pending")
        at = rec.get("at_ist", "pending")
        text = rec.get("text", "MISSING: Not generated yet.")
        model_rows_md.append(f"| `{name}` | {role} | v{ver} | `{mdl}` | {at} |")
        model_rows_html.append(
            f"<tr><td><b>{html.escape(name)}</b></td><td>{html.escape(role)}</td>"
            f"<td>v{ver}</td><td><code>{html.escape(mdl)}</code></td><td>{html.escape(at)}</td></tr>"
        )
        md_parts.append(f"---\n\n## {name.upper()} — {role} (v{ver} · Model: `{mdl}` · {at})\n\n{text}\n")
        html_sections.append(
            f"<section class='sec'><div class='sh'><span class='dot' style='background:{color}'></span>"
            f"<h2>{html.escape(name.upper())} · {html.escape(role)}</h2>"
            f"<span class='ver'>v{ver} · {html.escape(mdl)}</span></div>"
            f"<div style='font-size:11px;color:#64748b;margin:-4px 0 8px'>Generated by <code>{html.escape(mdl)}</code> · {html.escape(at)}</div>"
            f"<pre>{html.escape(text)}</pre></section>"
        )

    md_parts.insert(6, "## Models & Final Output Attribution\n\n" + "\n".join(model_rows_md) + "\n")

    # Per-model archive section (every distinct model that produced results!)
    by_model = state.get("by_model", {})
    if by_model:
        md_parts.append("\n---\n\n# Final Results Grouped by AI Model\n")
        for mf, ag_map in by_model.items():
            md_parts.append(f"\n## Model: `{mf}` ({len(ag_map)} agent output(s))\n")
            cards_m = []
            for aname, arec in ag_map.items():
                md_parts.append(f"### `{aname}` (v{arec.get('version', 1)} · {arec.get('at_ist', '')})\n\n{arec.get('text', '')}\n")
                cards_m.append(
                    f"<div style='margin:8px 0;padding:10px;border:1px solid #e2e8f0;border-radius:10px'>"
                    f"<b>{html.escape(aname)}</b> <span style='font-size:11px;color:#64748b'>v{arec.get('version', 1)} · {html.escape(arec.get('at_ist', ''))}</span>"
                    f"<pre style='margin-top:6px'>{html.escape(arec.get('text', ''))}</pre></div>"
                )
            html_sections.append(
                f"<section class='sec'><h2 style='margin:0 0 8px;font-size:15px'>Model Archive: <code>{html.escape(mf)}</code></h2>"
                f"{''.join(cards_m)}</section>"
            )

    with open(FINAL_MD_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(md_parts))

    final_html = f"""<!DOCTYPE html><html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Trust-Edge V3 · Final Pitch Pack (NSA 6.0)</title>
<style>
body{{margin:0;padding:24px;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;color:#111827;background:#f8fafc;line-height:1.5}}
.wrap{{max-width:860px;margin:0 auto}}
.hdr{{background:#0f172a;color:#fff;padding:22px 26px;border-radius:16px;margin-bottom:20px}}
.hdr h1{{margin:0 0 6px;font-size:24px;color:#fb923c}}.hdr p{{margin:0;font-size:13px;color:#cbd5e1}}
.actions{{margin-top:14px;display:flex;gap:10px;flex-wrap:wrap}}
.btn{{border:0;border-radius:10px;padding:9px 14px;font-weight:700;font-size:13px;cursor:pointer;text-decoration:none;display:inline-block}}
.bp{{background:#fb923c;color:#111}}.bs{{background:#334155;color:#fff}}
.warn{{background:#fef3c7;border:1px solid #f59e0b;color:#78350f;padding:12px 16px;border-radius:12px;font-size:12.5px;margin-bottom:18px}}
.sec{{background:#fff;border:1px solid #e2e8f0;border-radius:14px;padding:18px 20px;margin-bottom:14px;page-break-inside:avoid}}
.sh{{display:flex;align-items:center;gap:10px;margin-bottom:10px}}.dot{{width:10px;height:10px;border-radius:50%}}
.sh h2{{margin:0;font-size:16px;flex:1}}.ver{{font-size:11px;font-weight:700;background:#e2e8f0;padding:3px 9px;border-radius:999px}}
pre{{margin:0;white-space:pre-wrap;word-break:break-word;font-family:inherit;font-size:13px;line-height:1.5;color:#1f2937}}
@media print{{body{{background:#fff;padding:0}}.actions{{display:none}}.hdr{{background:#111 !important;-webkit-print-color-adjust:exact;print-color-adjust:exact}}}}
</style></head><body><div class="wrap">
<div class="hdr"><h1>Trust-Edge V3 · Final Pitch Pack (NSA 6.0)</h1>
<p>Self-improved across {state.get('run_count', 0)} cloud runs · Generated {html.escape(ist_str)} · Deadline: {html.escape(DEADLINE_LABEL)}</p>
<div class="actions"><button class="btn bp" onclick="window.print()">Print / Save as PDF</button><a class="btn bs" href="index.html">← Galaxy HQ</a><a class="btn bs" href="trust_edge_3d.html?v=2">🧊 3D Concept</a></div></div>
<div class="warn"><b>Honest Stage Notice:</b> Concept &amp; 3D design study only. Heat loads are not recalculated for the Ø222 mm wide neck. Never claim a verified cold hold time or vaccine safety without physical chamber tests.</div>
<section class="sec"><h2 style="margin:0 0 10px;font-size:15px">Models &amp; Final Output Attribution</h2><div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;font-size:12px"><thead><tr style="text-align:left;border-bottom:2px solid #e2e8f0"><th style="padding:6px">Agent</th><th style="padding:6px">Role</th><th style="padding:6px">Version</th><th style="padding:6px">AI Model Used</th><th style="padding:6px">Updated (IST)</th></tr></thead><tbody>{''.join(model_rows_html)}</tbody></table></div></section>
{''.join(html_sections)}
</div></body></html>"""
    os.makedirs("docs", exist_ok=True)
    with open(FINAL_HTML_FILE, "w", encoding="utf-8") as f:
        f.write(final_html)


def run_one_agent(state: dict, idx: int, hours_left: int, ist_str: str) -> tuple[str, str, str]:
    name, role, _, _, task = AGENTS[idx]
    prev_rec = state.get("outputs", {}).get(name)
    prev_ver = int(prev_rec.get("version", 1)) if prev_rec else 0
    new_ver = prev_ver + 1

    # Self-improvement context: own previous draft + latest QA audit + latest judge critique!
    context_parts = []
    if prev_rec and prev_rec.get("text"):
        context_parts.append(
            f"\n\nYOUR PREVIOUS OUTPUT (v{prev_ver}) — UPGRADE THIS TO v{new_ver}:\n"
            f"{prev_rec['text'][:1800]}\n"
            "INSTRUCTION: Do NOT discard strong verified facts. Keep everything accurate and improve ONLY clarity, depth, structure, and weak points. End with one line: `CHANGELOG: <what improved over v" + str(prev_ver) + ">`."
        )
    if name == "qa" and state.get("outputs"):
        context_parts.append("\n\nLATEST AGENT OUTPUTS TO AUDIT:\n" + "\n\n".join(
            f"[{k} v{v.get('version', 1)}]: {v['text'][:550]}" for k, v in state["outputs"].items() if k != "qa"
        ))
    else:
        qa_rec = state.get("outputs", {}).get("qa")
        if qa_rec and qa_rec.get("text"):
            context_parts.append(f"\n\nLATEST QA FEEDBACK (fix any issues affecting `{name}`):\n{qa_rec['text'][:700]}")
        if name in ("pitch", "business", "tech") and state.get("outputs", {}).get("evaluator"):
            context_parts.append(f"\n\nLATEST JUDGE CRITIQUE (strengthen weak marks):\n{state['outputs']['evaluator']['text'][:650]}")
        if name in ("evaluator", "pitch", "business") and state.get("outputs", {}).get("research"):
            context_parts.append(f"\n\nRESEARCH NOTES:\n{state['outputs']['research']['text'][:650]}")

    prompt = (
        f"You are `{name}` ({role}) on the Trust-Edge student startup team. "
        f"Output version: v{new_ver}. Internal finish deadline: {DEADLINE_LABEL} ({hours_left}h remaining) before the NSA 6.0 pitch on 29 Dec 2026.\n"
        f"Time: {ist_str}\n\nTASK:\n{task}{''.join(context_parts)}\n{SHARED_BLOCK}"
    )
    # Let GPT lead evaluator, business & pitch; Gemini leads research, tech, coder, creative & qa (with mutual fallback!)
    prefer_gpt = name in ("evaluator", "business", "pitch")
    model_used, text = run_llm(prompt, key_offset=state["run_count"] + idx, prefer_gpt=prefer_gpt)
    state["run_count"] = int(state.get("run_count", 0)) + 1
    state["last_run_ist"] = ist_str
    state["last_agent"] = name
    state["last_model"] = model_used
    state.setdefault("outputs", {})[name] = {
        "at_ist": ist_str, "model": model_used, "version": new_ver, "text": text,
    }
    # Preserve the latest output produced by EVERY distinct model family across runs!
    model_family = model_used.split(" (")[0].strip()
    state.setdefault("by_model", {}).setdefault(model_family, {})[name] = {
        "at_ist": ist_str, "model": model_used, "version": new_ver, "text": text,
    }
    snippet = " ".join(text.replace("\n", " ").split())[:220]
    state.setdefault("logs", []).insert(0, {
        "run": state["run_count"], "at_ist": ist_str, "agent": f"{name} v{new_ver}", "model": model_used, "snippet": snippet,
    })
    state["logs"] = state["logs"][:48]
    return name, model_used, text


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["pulse", "full", "render-only"], default="pulse")
    args = parser.parse_args()

    now_utc = dt.datetime.now(dt.timezone.utc)
    ist_str = (now_utc + dt.timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d %I:%M %p IST")
    hours_left = max(0, round((DEADLINE_UTC - now_utc).total_seconds() / 3600))

    state = load_state()
    if args.mode == "render-only":
        render_history_md(state)
        render_galaxy_dashboard(state)
        generate_final_bundle(state, ist_str)
        print("Rendered Galaxy Mission-Control dashboard + Final Pitch Pack.")
        return

    if state.get("finalized") and args.mode == "pulse":
        print("Deadline reached and final bundle already generated; standing by.")
        return

    if args.mode == "full":
        for i in range(len(AGENTS)):
            n, m, _ = run_one_agent(state, i, hours_left, ist_str)
            save_state(state)
            render_history_md(state)
            render_galaxy_dashboard(state)
            print(f"FULL [{i+1}/{len(AGENTS)}] {n} -> {m}", flush=True)
        title = f"Trust-Edge FULL 8-Agent Galaxy Complete ({hours_left}h to 28 Dec 5 PM)"
        body = f"All 8 agents finished at {ist_str}. Open your live Galaxy dashboard!"
    else:
        idx = int(state.get("next_agent_idx", 0)) % len(AGENTS)
        name, model_used, text = run_one_agent(state, idx, hours_left, ist_str)
        state["next_agent_idx"] = (idx + 1) % len(AGENTS)
        next_name = AGENTS[state["next_agent_idx"]][0]
        title = f"Trust-Edge [{name}] Done -> Next: {next_name} ({hours_left}h left)"
        body = f"Model: {model_used}\n\n{text}"

    maybe_send_daily_digest(state, now_utc, ist_str, hours_left)
    generate_final_bundle(state, ist_str)
    if hours_left == 0 and not state.get("finalized"):
        state["finalized"] = True
        push_ntfy(
            "DEADLINE REACHED - Trust-Edge Final Pitch Pack Ready!",
            "Open your printable final report: https://hari241125.github.io/trust-edge-24x7/final_pitch_pack.html",
            tags="tada,rocket",
            click_url="https://hari241125.github.io/trust-edge-24x7/final_pitch_pack.html",
        )
    save_state(state)
    render_history_md(state)
    render_galaxy_dashboard(state)
    push_ntfy(title, body)
    print(f"DONE | mode={args.mode} | runs={state['run_count']} | hours_left={hours_left}")


if __name__ == "__main__":
    main()
