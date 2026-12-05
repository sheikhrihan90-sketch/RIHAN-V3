# -*- coding: utf-8 -*-
"""
RIHAN Mock Match Loop
--------------------
Standalone, local/test-only match lifecycle simulator.
It does not connect to Free Fire or any external game service.
"""
import asyncio
import os
import time
from aiohttp import web

STATE = {
    "running": False,
    "match_count": 0,
    "status": "Stopped",
    "last_result": "No simulated matches yet",
    "started_at": None,
    "errors": 0,
}
_lock = asyncio.Lock()
_task = None
_stop_event = asyncio.Event()


async def simulate_one_match():
    """Simulate a match lifecycle without any game/network integration."""
    STATE["status"] = "Simulating match"
    await asyncio.sleep(8)  # mock match duration
    STATE["match_count"] += 1
    STATE["last_result"] = f"Mock match #{STATE['match_count']} completed"
    STATE["status"] = "Completed; preparing next mock match"


async def match_loop():
    while not _stop_event.is_set():
        try:
            await simulate_one_match()
            # Small pause between simulated matches.
            try:
                await asyncio.wait_for(_stop_event.wait(), timeout=2)
            except asyncio.TimeoutError:
                pass
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            STATE["errors"] += 1
            STATE["last_result"] = f"Simulation error: {type(exc).__name__}"
            STATE["status"] = "Retrying after simulated error"
            try:
                await asyncio.wait_for(_stop_event.wait(), timeout=3)
            except asyncio.TimeoutError:
                pass
    STATE["running"] = False
    STATE["status"] = "Stopped"


async def start(request):
    global _task
    async with _lock:
        if not STATE["running"]:
            _stop_event.clear()
            STATE["running"] = True
            STATE["status"] = "Starting"
            STATE["started_at"] = int(time.time())
            _task = asyncio.create_task(match_loop())
    return web.json_response({"ok": True, "state": STATE})


async def stop(request):
    _stop_event.set()
    STATE["status"] = "Stopping"
    return web.json_response({"ok": True, "state": STATE})


async def status(request):
    return web.json_response({"ok": True, "state": STATE})


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>RIHAN Mock Match Loop</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#090909;color:#f5f5f5;font:16px Arial,sans-serif}
main{max-width:760px;margin:40px auto;padding:22px}.panel{background:#171717;border:1px solid #333;border-radius:16px;padding:22px}
h1{color:#ff3434;margin-top:0}.muted{color:#aaa}.stats{display:grid;grid-template-columns:repeat(2,1fr);gap:12px;margin:20px 0}
.stat{background:#222;padding:16px;border-radius:12px}.num{font-size:28px;font-weight:bold;color:#ff4545}
button{border:0;border-radius:9px;padding:12px 22px;font-weight:bold;cursor:pointer;margin:5px}
.start{background:#16a34a;color:white}.stop{background:#dc2626;color:white}
#status{font-weight:bold;color:#fca5a5}small{color:#aaa}
</style></head><body><main><section class="panel">
<h1>RIHAN — Unlimited Mock Match Loop</h1>
<p class="muted">Test simulator only. No connection to Free Fire or any external game service.</p>
<div class="stats">
<div class="stat">Completed mock matches<div class="num" id="count">0</div></div>
<div class="stat">Simulation errors<div class="num" id="errors">0</div></div>
</div>
<p>State: <span id="status">Loading…</span></p><p id="last" class="muted">—</p>
<button class="start" onclick="act('/start')">Start Loop</button>
<button class="stop" onclick="act('/stop')">Stop Loop</button>
<p><small>Runs continuously until Stop is pressed or the hosting process restarts. Match duration is simulated (8 seconds).</small></p>
</section></main>
<script>
async function refresh(){try{let r=await fetch('/api/status');let j=await r.json();let s=j.state;
document.getElementById('count').textContent=s.match_count;
document.getElementById('errors').textContent=s.errors;
document.getElementById('status').textContent=s.status;
document.getElementById('last').textContent=s.last_result;
}catch(e){document.getElementById('status').textContent='Server unavailable';}}
async function act(path){await fetch(path,{method:'POST'});refresh();}
refresh();setInterval(refresh,1500);
</script></body></html>"""


async def home(request):
    return web.Response(text=PAGE, content_type="text/html")


def create_app():
    app = web.Application()
    app.router.add_get("/", home)
    app.router.add_post("/start", start)
    app.router.add_post("/stop", stop)
    app.router.add_get("/api/status", status)
    return app


if __name__ == "__main__":
    web.run_app(create_app(), host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
