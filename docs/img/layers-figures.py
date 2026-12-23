"""Generate the layers-*.svg figures for docs/00-layers.md.

Run from anywhere:  python3 docs/img/layers-figures.py
Standard library only. Each SVG carries its own light and dark palette (prefers-color-scheme),
so it renders correctly on GitHub in both themes. Edit the figure functions below, then rerun.
"""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent

STYLE = """
<style>
  .bg{fill:#F2F8FE}
  .panel{fill:#D9EAF9;stroke:#1570D8;stroke-width:2.5}
  .group{fill:#E3F0FB;stroke:#9FCBF0;stroke-width:2}
  .box{fill:#F4F9FE;stroke:#9FCBF0;stroke-width:2}
  .you{fill:#FFFFFF;stroke:#1570D8;stroke-width:2.5}
  .chip{fill:#FFFFFF;stroke:#9FCBF0;stroke-width:1.5}
  .warn{fill:#FFF6E5;stroke:#E0A43A;stroke-width:2}
  .tab{fill:#1570D8}
  .tabtext{fill:#FFFFFF;font-weight:600;font-size:18px}
  .t{fill:#14243B;font-weight:600;font-size:19px}
  .s{fill:#3D5A80;font-size:14.5px}
  .m{fill:#3D5A80;font-size:14px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
  .lbl{fill:#3D5A80;font-size:14px}
  .glabel{fill:#14243B;font-weight:600;font-size:17px}
  .h{fill:#14243B;font-weight:700;font-size:16px;letter-spacing:.04em}
  .ln{fill:none;stroke:#3D556F;stroke-width:2}
  .dash{fill:none;stroke:#3D556F;stroke-width:2;stroke-dasharray:6 6}
  .head{fill:#3D556F}
  text{font-family:Inter,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
  @media (prefers-color-scheme: dark){
    .bg{fill:#0A1322}
    .panel{fill:#0F2340;stroke:#4A9BF5}
    .group{fill:#12294A;stroke:#2F5C90}
    .box{fill:#152E52;stroke:#2F5C90}
    .you{fill:#0A1A30;stroke:#4A9BF5}
    .chip{fill:#0A1A30;stroke:#2F5C90}
    .warn{fill:#2E2410;stroke:#B8862C}
    .tab{fill:#2B7DE0}
    .t,.glabel,.h{fill:#E6F0FB}
    .s,.m,.lbl{fill:#A3BBD8}
    .ln,.dash{stroke:#8CA3BA}
    .head{fill:#8CA3BA}
  }
</style>
<defs>
  <marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto-start-reverse">
    <path class="head" d="M0,0 L10,5 L0,10 z"/>
  </marker>
</defs>
"""


def svg(w: int, h: int, title: str, body: list[str]) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{escape(title)}">\n<title>{escape(title)}</title>\n{STYLE}\n'
        f'<rect class="bg" x="0" y="0" width="{w}" height="{h}" rx="28"/>\n' + "\n".join(body) + "\n</svg>\n"
    )


def text(x, y, s, cls="s", anchor="middle"):
    return f'<text class="{cls}" x="{x}" y="{y}" text-anchor="{anchor}">{escape(s)}</text>'


def box(x, y, w, h, title, sub=(), cls="box", sub_cls="s", rx=16):
    out = [f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}"/>']
    block = (24 if title else 0) + 20 * len(sub)
    ty = y + h / 2 - block / 2 + 17
    if title:
        out.append(text(x + w / 2, ty, title, "t"))
        ty += 24
    for line in sub:
        out.append(text(x + w / 2, ty, line, sub_cls))
        ty += 20
    return "\n".join(out)


def panel(x, y, w, h, tab, cls="panel"):
    tw = int(len(tab) * 9.6 + 40)
    return "\n".join(
        [
            f'<rect class="tab" x="{x}" y="{y - 38}" width="{tw}" height="52" rx="14"/>',
            f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="22"/>',
            text(x + 20, y - 13, tab, "tabtext", "start"),
        ]
    )


def group(x, y, w, h, label, anchor="end"):
    lx = x + w - 20 if anchor == "end" else x + 20
    return "\n".join(
        [f'<rect class="group" x="{x}" y="{y}" width="{w}" height="{h}" rx="18"/>', text(lx, y + 30, label, "glabel", anchor)]
    )


def chip(x, y, s, cls="m"):
    w = int(len(s) * 8.6 + 24)
    return "\n".join(
        [f'<rect class="chip" x="{x}" y="{y}" width="{w}" height="28" rx="14"/>', text(x + w / 2, y + 19, s, cls)]
    )


def arrow(*pts, cls="ln", both=False, label=None, lpos=None, lanchor="middle"):
    d = "M" + " L".join(f"{px},{py}" for px, py in pts)
    start = ' marker-start="url(#a)"' if both else ""
    out = [f'<path class="{cls}" d="{d}" marker-end="url(#a)"{start}/>']
    if label:
        lx, ly = lpos
        out.append(text(lx, ly, label, "lbl", lanchor))
    return "\n".join(out)


def line(*pts, cls="ln"):
    d = "M" + " L".join(f"{px},{py}" for px, py in pts)
    return f'<path class="{cls}" d="{d}"/>'


# ---------------------------------------------------------------- figures


def fig_stack():
    b = []
    b.append(text(155, 64, "LAYER 3 · CLIENTS", "h"))
    clients = [
        ("Web UI", ["React useStream"]),
        ("Backend service", ["Python or JS SDK"]),
        ("Schedules, webhooks", ["crons, run callbacks"]),
        ("Other agents", ["RemoteGraph, MCP, A2A"]),
    ]
    for i, (t, s) in enumerate(clients):
        y = 90 + i * 115
        b.append(box(40, y, 230, 90, t, s))
        b.append(line((270, y + 45), (300, y + 45)))
    b.append(line((300, 135), (300, 480)))
    b.append(chip(92, 565, "HTTP + SSE"))

    b.append(panel(380, 70, 780, 540, "Layer 2 · Agent Server"))
    b.append(box(410, 110, 260, 100, "Run APIs", ["assistants, threads, runs,", "crons, store"]))
    b.append(box(410, 260, 260, 100, "Task queue", ["background runs, retries,", "double-texting"]))
    b.append(box(410, 470, 260, 100, "Streaming", ["and run controls:", "SSE, join, cancel"]))
    b.append(arrow((300, 135), (408, 135), label="requests", lpos=(345, 125)))
    b.append(arrow((408, 520), (302, 520), label="events", lpos=(345, 546)))
    b.append(arrow((540, 210), (540, 258)))

    b.append(group(720, 110, 410, 280, "Durable execution · workers"))
    b.append(box(750, 160, 350, 200, "", [], cls="you", rx=16))
    b.append(text(925, 200, "LAYER 1 · YOUR AGENT", "h"))
    b.append(text(925, 232, "graph · model · tools", "t"))
    b.append(text(925, 258, "your business logic", "s"))
    b.append(chip(843, 290, "langgraph.json"))
    b.append(text(925, 345, "registers it with the server", "s"))
    b.append(arrow((670, 310), (718, 310)))

    b.append(box(720, 470, 410, 100, "Durable state", ["PostgreSQL: threads, checkpoints, store", "Redis: wake-ups, cancel, stream fan-out"]))
    b.append(arrow((925, 392), (925, 468), both=True))
    b.append(arrow((780, 390), (780, 430), (540, 430), (540, 468)))
    return svg(1200, 650, "The three layers: clients call the Agent Server, which runs your agent", b)


def fig_agent():
    b = []
    b.append(panel(40, 70, 620, 380, "Layer 1 · Your agent"))
    b.append(box(70, 120, 150, 110, "Messages", ["in, and the", "answer out"]))
    b.append(arrow((220, 155), (288, 155), label="in", lpos=(254, 145)))
    b.append(arrow((288, 200), (222, 200), label="out", lpos=(254, 222)))
    b.append(box(290, 110, 340, 110, "Model", ["decides the next step:", "call a tool, or answer"]))
    b.append(box(290, 270, 340, 100, "Tools", ["your business logic:", "APIs, databases, code"]))
    b.append(arrow((410, 220), (410, 268), label="tool call", lpos=(400, 250), lanchor="end"))
    b.append(arrow((510, 268), (510, 222), label="result", lpos=(520, 250), lanchor="start"))
    b.append(box(70, 390, 560, 44, "", ["State: messages plus your own keys, saved after every step"], cls="group", rx=12))
    b.append(line((160, 230), (160, 388), cls="dash"))

    b.append(text(830, 70, "THREE WAYS TO BUILD IT", "h"))
    opts = [
        ("create_agent", ["model + tools loop, middleware"]),
        ("create_deep_agent", ["planning, subagents, files"]),
        ("StateGraph", ["your own nodes and edges"]),
    ]
    for i, (t, s) in enumerate(opts):
        b.append(box(700, 95 + i * 105, 260, 85, t, s))
    b.append(text(830, 430, "All three produce a compiled graph.", "s"))
    b.append(text(830, 452, "The server only needs the graph.", "s"))
    return svg(1000, 490, "Anatomy of an agent: a model and tools in a loop over state", b)


def fig_project():
    b = []
    b.append(panel(40, 70, 400, 330, "my-agent/"))
    files = [
        ("src/my_agent/agent.py", "your graph and tools"),
        ("pyproject.toml + uv.lock", "dependencies"),
        (".env", "keys and settings (never committed)"),
    ]
    for i, (f, s) in enumerate(files):
        y = 100 + i * 98
        b.append(f'<rect class="box" x="70" y="{y}" width="340" height="78" rx="14"/>')
        b.append(text(240, y + 33, f, "m"))
        b.append(text(240, y + 57, s, "s"))
    b.append(box(540, 160, 220, 140, "langgraph.json", ["the contract between", "your code and the server"], cls="you"))
    for (sy, ty, k, ly) in [(190, 139, "graphs", 152), (230, 237, "dependencies", 224), (270, 335, "env", 322)]:
        b.append(arrow((538, sy), (412, ty)))
        b.append(text(478, ly, k, "lbl"))
    b.append(text(560, 380, "Scaffold all of it:", "s", "start"))
    b.append(chip(560, 392, "langgraph new"))

    b.append(text(950, 60, "READ BY THE CLI", "h"))
    cmds = [
        ("langgraph dev", ["in-memory server, hot reload, :2024"]),
        ("langgraph build", ["the production image (or dockerfile)"]),
        ("langgraph up", ["the image + Postgres + Redis in Docker"]),
    ]
    for i, (t, s) in enumerate(cmds):
        y = 85 + i * 105
        b.append(box(810, y, 290, 85, t, s))
        b.append(arrow((760, 230), (808, y + 42)))
    return svg(1140, 450, "A project folder: three files, tied together by langgraph.json", b)


def fig_server():
    b = []
    b.append(box(40, 110, 250, 300, "", [], cls="you"))
    b.append(text(165, 150, "YOU WRITE", "h"))
    for i, s in enumerate(["a graph", "its tools", "langgraph.json"]):
        b.append(text(165, 205 + i * 40, s, "t"))
    b.append(text(165, 360, "≈ the code in this repo's", "s"))
    b.append(text(165, 380, "sample/my-agent", "m"))
    b.append(arrow((290, 260), (348, 260)))
    b.append(panel(350, 70, 810, 400, "The Agent Server gives you"))
    tiles = [
        ("Threads", ["conversations that", "survive restarts"]),
        ("Streaming", ["tokens and steps", "over SSE"]),
        ("Background runs", ["a durable queue", "and workers"]),
        ("Double-texting", ["what a second message", "does mid-run"]),
        ("Human in the loop", ["interrupt, then", "resume later"]),
        ("Crons, webhooks", ["scheduled runs,", "completion callbacks"]),
        ("Crash recovery", ["resume from the", "last checkpoint"]),
        ("Assistants", ["versioned configs", "of one graph"]),
        ("Long-term store", ["memory across", "threads"]),
        ("Auth hooks", ["who may call,", "who sees which thread"]),
        ("Health, metrics", ["/ok, /info,", "Prometheus /metrics"]),
        ("MCP and A2A", ["your agent as a tool", "for other agents"]),
    ]
    for i, (t, s) in enumerate(tiles):
        c, r = i % 4, i // 4
        b.append(box(375 + c * 192, 100 + r * 120, 180, 105, t, s))
    return svg(1200, 500, "What you write compared with what the Agent Server provides", b)


def fig_objects():
    b = []
    b.append(box(40, 170, 170, 100, "Graph", ["registered in", "langgraph.json"]))
    b.append(arrow((210, 220), (288, 220), label="configure", lpos=(249, 208)))
    b.append(box(290, 170, 220, 100, "Assistant", ["graph + context,", "versioned"]))
    b.append(panel(590, 70, 560, 340, "Thread  ·  one conversation"))
    b.append(box(620, 110, 230, 80, "Run 1", ["first user message"], cls="you"))
    b.append(box(890, 110, 230, 80, "Run 2", ["second user message"], cls="you"))
    b.append(arrow((510, 200), (560, 200), (560, 150), (618, 150), label="executes on", lpos=(552, 140), lanchor="end"))
    xs = [650, 740, 830, 920, 1010, 1100]
    for i, x in enumerate(xs):
        b.append(f'<circle class="box" cx="{x}" cy="290" r="20"/>')
        b.append(text(x, 296, f"c{i}", "m"))
        if i:
            b.append(arrow((xs[i - 1] + 20, 290), (x - 22, 290)))
    b.append(line((650, 190), (650, 268), cls="dash"))
    b.append(line((830, 190), (830, 268), cls="dash"))
    b.append(line((920, 190), (920, 268), cls="dash"))
    b.append(line((1100, 190), (1100, 268), cls="dash"))
    b.append(text(870, 350, "checkpoints: the saved state after each step", "s"))
    b.append(text(870, 372, "read with GET /threads/{id}/state and /history", "m"))
    b.append(text(275, 340, "Run = an assistant executing once on a thread.", "s"))
    b.append(text(275, 362, "No thread? A stateless run keeps nothing.", "s"))
    return svg(1190, 430, "Server objects: graph, assistant, thread, run and checkpoints", b)


def fig_clients():
    b = []
    b.append(box(900, 70, 260, 390, "Agent Server", ["one API for every", "kind of caller"], cls="you"))
    # row A
    b.append(text(40, 70, "A · BROWSER UI", "h", "start"))
    b.append(box(40, 90, 230, 90, "Browser", ["React useStream"]))
    b.append(arrow((270, 135), (358, 135), label="same origin", lpos=(314, 125)))
    b.append(box(360, 90, 300, 90, "Your backend (BFF)", ["checks the user, adds the key"]))
    b.append(arrow((660, 135), (898, 135), label="x-api-key or token", lpos=(780, 125)))
    b.append(box(40, 192, 620, 34, "", ["The key never reaches the browser. Locally, the Vite dev proxy plays the BFF."], cls="warn", rx=10))
    # row B
    b.append(text(40, 268, "B · SERVICE OR JOB", "h", "start"))
    b.append(box(40, 288, 620, 70, "Backend, worker, CLI", ["langgraph_sdk.get_client  ·  new Client() from @langchain/langgraph-sdk"]))
    b.append(arrow((660, 323), (898, 323), label="x-api-key", lpos=(780, 313)))
    # row C
    b.append(text(40, 392, "C · ANOTHER AGENT", "h", "start"))
    b.append(box(40, 410, 620, 60, "Agent", ["RemoteGraph as a node  ·  the server's /mcp and A2A endpoints"]))
    b.append(arrow((660, 440), (898, 440)))
    return svg(1200, 500, "Three ways clients reach the Agent Server", b)


def fig_packages():
    b = []
    cols = [
        ("Layer 1 · Build", ["langgraph", "langchain", "deepagents"], "you write code with these"),
        ("Layer 2 · Serve", ["langgraph-api", "langgraph-cli", "langgraph-cloud (Helm)"], "the server, its CLI, its chart"),
        ("Layer 3 · Call", ["langgraph-sdk (Python)", "@langchain/langgraph-sdk", "@langchain/react"], "clients and UI hooks"),
    ]
    for i, (tab, pkgs, cap) in enumerate(cols):
        x = 40 + i * 380
        b.append(panel(x, 70, 350, 250, tab))
        for j, p in enumerate(pkgs):
            b.append(f'<rect class="box" x="{x + 25}" y="{100 + j * 58}" width="300" height="44" rx="12"/>')
            b.append(text(x + 175, 128 + j * 58, p, "m"))
        b.append(text(x + 175, 298, cap, "s"))
    b.append(box(40, 350, 1110, 50, "", ["LangSmith (optional): traces from every layer, plus Deployments to run layer 2 for you"], cls="group", rx=14))
    return svg(1190, 430, "Which package belongs to which layer", b)


FIGURES = {
    "layers-01-stack.svg": fig_stack,
    "layers-02-agent.svg": fig_agent,
    "layers-03-project.svg": fig_project,
    "layers-04-server.svg": fig_server,
    "layers-05-objects.svg": fig_objects,
    "layers-06-clients.svg": fig_clients,
    "layers-07-packages.svg": fig_packages,
}

if __name__ == "__main__":
    for name, fn in FIGURES.items():
        (OUT / name).write_text(fn())
        print("wrote", OUT / name)
