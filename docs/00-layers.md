# Start here: the three layers of an agent application

## Why this matters

Most people meet the Agent Server with a question like this: *"I wrote an agent. Now how does
anything use it?"* The rest of this guide answers that question in depth, from configuration
keys to Helm values. This module gives you the map first. It assumes you know nothing about
agents, the Agent Server, or the SDKs.

Every agent application has three layers. Each layer has one job, one set of tools, and one
boundary with the next layer:

| Layer | Its job | What you use | The boundary to the next layer |
| --- | --- | --- | --- |
| **1. The agent** | Decide what to do and do it: the model, the tools, your business logic | LangChain `create_agent`, Deep Agents, LangGraph | `langgraph.json` tells the server where your agent is |
| **2. The Agent Server** | Make the agent callable: an API, saved conversations, streaming, a queue, recovery | `langgraph dev` locally; the server image in production | HTTP and Server-Sent Events (SSE) |
| **3. The clients** | Call the agent from a UI, a backend, a schedule, or another agent | The Python and JS SDKs, the React `useStream` hook | (none: this is the edge of your system) |

![The three layers. On the left, clients (web UI, backend service, schedules and webhooks, other agents) send HTTP requests to the Agent Server and receive events over SSE. Inside the Agent Server, run APIs feed a task queue, the queue feeds durable execution on workers, and your agent (layer 1) runs inside durable execution. Durable state in PostgreSQL and Redis sits below. Streaming and run controls carry events back to the clients.](img/layers-01-stack.svg)

Keep this picture in mind. Your code is the white box in the middle. Everything around it is
either provided by the server (layer 2) or calls the server (layer 3). The sections below go
through the layers in order, using the same agent from [`sample/my-agent`](../sample/my-agent)
all the way through. Every command was run while writing; output marked *captured* is real.

---

## Layer 1: build the agent

### What an agent is

An **agent** is a model in a loop with tools. The model reads the conversation and decides the
next step: call a tool, or answer. A **tool** is an ordinary function that the model is allowed to
call, and the tools are where your business logic lives: look up an order, query a database, call
an internal API. The loop continues until the model answers. Everything the agent knows during a
conversation is in its **state**, which at minimum is the list of messages.

![Anatomy of an agent. Messages go in to the model. The model either calls a tool, whose result comes back to the model, or produces the answer, which goes out. State holds the messages plus your own keys and is saved after every step. On the right, three ways to build it: create_agent, create_deep_agent and StateGraph, which all produce a compiled graph.](img/layers-02-agent.svg)

You can build this loop three ways. Pick the simplest one that fits; see
[module 03](./03-existing-project.md) if you already have agent code.

| Builder | Use it when | Package |
| --- | --- | --- |
| `create_agent` | You want a model with tools and maybe middleware (approval steps, retries). Most agents start here. | `langchain` |
| `create_deep_agent` | The task is long and open-ended: the agent should plan, write files, and hand work to subagents. | `deepagents` |
| `StateGraph` | You want to control every step yourself: fixed workflows, branches, custom state. | `langgraph` |

All three produce the same thing: a **compiled graph**. That is the only thing the server needs
from you. "LangGraph" in this guide means that packaging format, not a limit on how you build.

### The agent in the sample

This is the `agent` graph from `sample/my-agent/src/my_agent/agent.py`, shortened:

```python
from langchain.agents import create_agent

def get_weather(city: str) -> str:
    """Return the current weather for a city."""
    return f"It is always sunny in {city}."

def add(a: float, b: float) -> float:
    """Add two numbers."""
    return a + b

def make_agent(config):
    return create_agent(
        model="openai:gpt-4o-mini",
        tools=[get_weather, add],
        system_prompt="You are a concise assistant. Use tools when they help.",
    )
```

The two tools stand in for your business logic. The function signature and docstring are what
the model sees, so they matter as much as the code inside.

### An agent runs without any server

This point matters most in layer 1: **you do not need a server to run an agent**. A compiled graph
is a Python object, and you can call it directly. That is how you develop and unit-test it:

```python
from my_agent.agent import make_agent

agent = make_agent({"configurable": {}})
out = agent.invoke({"messages": [{"role": "user", "content": "What is the weather in Paris, and what is 2+3?"}]})

for m in out["messages"]:
    calls = [c["name"] for c in getattr(m, "tool_calls", [])]
    print(f"{m.type:5} ->", m.content, calls or "")
```

Captured, one line per message in the result:

```text
human -> What is the weather in Paris, and what is 2+3?
ai    ->  ['get_weather', 'add']
tool  -> It is always sunny in Paris.
tool  -> 5.0
ai    -> The weather in Paris is always sunny. The result of 2 + 3 is 5.
```

The model asked for both tools, received their results, and answered. You need a server for the
things a single in-process call cannot give you: other programs calling the agent over a network,
conversations that survive a restart, many users at once, streaming to a browser, runs that keep
going after the caller disconnects. That is layer 2.

### Set up the folder with the LangGraph CLI

To be served, the agent has to live in a project folder the server understands. The LangGraph
command line interface (CLI) creates one for you from a template:

```bash
uvx --from langgraph-cli@latest langgraph new ./my-agent --template agent-python
```

The templates available in CLI 0.5.2 (captured from `langgraph new --help`) are
`deep-agent-python`, `deep-agent-js`, `agent-python`, `new-langgraph-project-python` and
`new-langgraph-project-js`. Whichever you choose, you get the same three pieces:

![A project folder. Inside my-agent: src/my_agent/agent.py (your graph and tools), pyproject.toml plus uv.lock (dependencies), and .env (keys and settings, never committed). langgraph.json in the middle points to each of them through its graphs, dependencies and env keys. On the right, three CLI commands read langgraph.json: langgraph dev, langgraph build and langgraph up.](img/layers-03-project.svg)

`langgraph.json` is the contract between layer 1 and layer 2. The sample's file, trimmed:

```json
{
  "dependencies": ["."],
  "graphs": {
    "echo": "./src/my_agent/echo.py:graph",
    "agent": "./src/my_agent/agent.py:make_agent"
  },
  "env": ".env"
}
```

Each entry under `graphs` gives a **graph ID** (`agent`) and the Python path to the graph or to a
function that builds it. Clients use that graph ID to call the agent. The sample also has `echo`, a
graph that repeats your message back without a model, so you can try every later step without a
provider key. [Module 02](./02-new-project.md) builds this folder step by step, and
[module 04](./04-langgraph-json.md) covers every key.

### Decide these things in layer 1

These choices are cheap now and expensive later:

- **Keep a `messages` key in your state.** UI hooks and chat apps render `messages`. A graph without
  it works over the API, but a chat UI has nothing to show.
- **Make the module safe to import.** The server imports every graph at startup. Do not open
  connections or read required keys at import time. Build the agent inside a factory function, as
  `make_agent` does, so one missing key cannot stop the whole server.
- **Prefer `async` code in tools and nodes**, or at least avoid long blocking calls. The server runs
  many runs in one process ([module 03](./03-existing-project.md) explains the risk).
- **Read secrets from the environment**, never from code. Locally they come from `.env`; in
  production from Kubernetes Secrets or the deployment settings.
- **Declare per-run settings as a `context_schema`** (which model, which tenant) instead of
  hard-coding them. The server can then store them per assistant ([module 01](./01-concepts.md)).
- **Do not create a checkpointer or store yourself.** The server injects its own. That is how
  conversations persist in layer 2.

---

## Layer 2: serve it with the Agent Server

### Why not wrap the agent in a web framework yourself?

You could put `agent.invoke` behind a FastAPI route in ten lines. That gives you one request and
one response. It does not give you anything a real application needs next:

![On the left, what you write: a graph, its tools, and langgraph.json. On the right, what the Agent Server gives you: threads, streaming over SSE, background runs on a durable queue, double-texting control, human in the loop, crons and webhooks, crash recovery from the last checkpoint, versioned assistants, a long-term store, auth hooks, health and metrics endpoints, and MCP and A2A endpoints.](img/layers-04-server.svg)

Each of those boxes is a real piece of engineering: a database schema for conversations, a queue
with retries, a pub/sub channel for streaming, rules for what happens when a user sends a second
message while the first is still running. The **Agent Server** is LangChain's implementation of all
of it. You give it your graph through `langgraph.json`; it gives back a standard REST API with
65 operations ([module 05](./05-api-surface.md) maps them all).

### The four nouns the server adds

The API is organized around four objects. You need them to read any client code:

![Server objects. A graph registered in langgraph.json is configured as an assistant (graph plus context, versioned). An assistant executes on a thread, which is one conversation. Run 1 and Run 2 are two executions on the same thread, and each step saves a checkpoint (c0 to c5). Checkpoints are read with GET /threads/{id}/state and /history.](img/layers-05-objects.svg)

| Object | What it is | Example |
| --- | --- | --- |
| **Assistant** | A graph plus its settings. Every graph gets a default assistant named after its graph ID. | `agent`, or "agent with model X for tenant Y" |
| **Thread** | One conversation. The server saves its state, so the next message continues it. | One chat session with one user |
| **Run** | One execution of an assistant on a thread, usually one user turn. Streamed, waited on, or in the background. | "What is the weather in Paris?" |
| **Checkpoint** | The saved state after each step of a run. This is what makes resume, history, and crash recovery possible. | The messages after the tool call |

A run without a thread is a **stateless run**: it executes and keeps nothing afterwards.
[Module 01](./01-concepts.md) explains each object with captured calls.

### What happens to one request

This is the path of one streamed message through the server. You do not write any of it; it
explains what the server is doing between your client and your graph:

```mermaid
sequenceDiagram
    participant C as Client (layer 3)
    participant A as API container
    participant Q as Queue worker
    participant G as Your graph (layer 1)
    participant DB as PostgreSQL + Redis
    C->>A: POST /threads/{id}/runs/stream
    A->>DB: save run as pending, signal a worker
    DB-->>Q: wake up, claim the run
    Q->>DB: load thread state (last checkpoint)
    Q->>G: execute with that state
    G-->>Q: each step: model call, tool call
    Q->>DB: save a checkpoint after each step, publish events
    DB-->>A: events
    A-->>C: SSE events (updates, tokens)
    Q->>DB: mark run success
```

Two things follow from this. First, your graph is **stateless between runs**: everything it
remembers comes from the thread's checkpoint, which the server loads and saves. Second, the API
and the workers are separate roles. Locally they run in one process; in production they scale
separately ([module 06](./06-runtime-and-tuning.md)).

### Running it: the same folder at three sizes

The same folder and the same `langgraph.json` run at every stage. Only the infrastructure changes:

| Stage | Command | What runs | Needs |
| --- | --- | --- | --- |
| Develop | `langgraph dev` | A development server with hot reload on port 2024, keeping its data in local files | Nothing but Python |
| Pre-flight | `langgraph build` or `langgraph dockerfile`, then Docker Compose | The real server image, with PostgreSQL and Redis | Docker, a license or LangSmith key |
| Production | The Helm chart, or LangSmith Deployments | API and worker pods on Kubernetes | Kubernetes, PostgreSQL, Redis, a license key |

Start the development server in the sample:

```bash
cd sample/my-agent
uv sync
cp .env.example .env        # add OPENAI_API_KEY for the agent graph; echo needs no key
uv run langgraph dev
```

Captured, the lines that matter:

```text
- 🚀 API: http://127.0.0.1:2024
- 📚 API Docs: http://127.0.0.1:2024/docs
```

Your agent is now an HTTP service. Open `/docs` to see every operation. The deployment modules
take the same folder to production: [module 07](./07-standalone-helm-deploy.md) for the Helm
chart, [module 08](./08-langsmith-deployments-self-hosted.md) for LangSmith Deployments. The
[Quickstart](./00-quickstart.md) does the whole journey, including the image, in one sitting.

### Things to know about layer 2 before you plan

- **The server owns persistence.** In production it needs a PostgreSQL database and a Redis
  database per deployment. `langgraph dev` keeps its data in local files under `.langgraph_api/`
  (a SQLite database on 0.20.7), which survive a restart but are not for production.
- **The container image needs a license key** (or, for development, a LangSmith API key).
  `langgraph dev` needs neither. [Module 00](./00-orientation.md) covers licensing.
- **The API is open by default.** On `langgraph dev`, anyone who can reach the port can call it.
  A deployed server accepts an API key, and you can add your own authentication (an `auth` entry in
  `langgraph.json`, [module 04](./04-langgraph-json.md)) to decide which user may see which thread.

---

## Layer 3: call it from clients

### The SDK is a typed wrapper over the API

Everything a client does is an HTTP call, so the smallest client is `curl`. This is a stateless
run of the `echo` graph:

```bash
curl -s -X POST http://127.0.0.1:2024/runs/wait \
  -H 'Content-Type: application/json' \
  -d '{"assistant_id":"echo","input":{"messages":[{"role":"user","content":"hi from curl"}]}}'
```

Captured, the messages in the response:

```text
[('human', 'hi from curl'), ('ai', 'echo: hi from curl')]
```

The **SDKs** wrap these calls so you do not build URLs, parse SSE, or track thread IDs by hand.
There are three, for three kinds of callers:

![Three ways clients reach the Agent Server. A: a browser running React useStream calls your backend (BFF) on the same origin; the backend checks the user, adds the key, and calls the Agent Server. The key never reaches the browser; locally the Vite dev proxy plays the BFF. B: a backend, worker or CLI uses langgraph_sdk.get_client or new Client() from @langchain/langgraph-sdk and calls the server directly with x-api-key. C: another agent uses RemoteGraph as a node, or the server's /mcp and A2A endpoints.](img/layers-06-clients.svg)

| Caller | Use | Install |
| --- | --- | --- |
| A Python backend, job, or script | `langgraph_sdk.get_client` (async) or `get_sync_client` | `uv add langgraph-sdk` |
| A Node or TypeScript backend | `Client` | `npm install @langchain/langgraph-sdk` |
| A React UI | The `useStream` hook | `npm install @langchain/react @langchain/core` |
| Another LangGraph agent | `RemoteGraph`, which makes a deployed graph usable as a node | Ships with `langgraph` |

Vue, Svelte and Angular have the same hook in `@langchain/vue`, `@langchain/svelte` and
`@langchain/angular`.

### From a Python backend

A few lines create a thread, stream one turn of the `agent` graph, and read back what the server
saved:

```python
from langgraph_sdk import get_sync_client

client = get_sync_client(url="http://127.0.0.1:2024")
thread = client.threads.create()

for chunk in client.runs.stream(
    thread["thread_id"],
    "agent",                         # the graph ID from langgraph.json
    input={"messages": [{"role": "user", "content": "What is the weather in Paris?"}]},
    stream_mode="updates",           # one event per finished step
):
    if chunk.event == "updates":     # data is {node_name: what that node returned}
        for node, update in chunk.data.items():
            for m in update.get("messages", []):
                calls = [c["name"] for c in m.get("tool_calls", [])]
                print(f"{node:6} {m['type']:4}", m["content"], calls or "")

state = client.threads.get_state(thread["thread_id"])
print("messages saved on the thread:", len(state["values"]["messages"]))
```

Captured, one line per message in each `updates` event (node name, message type, content, tool
calls), then the saved state:

```text
model  ai    ['get_weather']
tools  tool It is always sunny in Paris.
model  ai   The weather in Paris is sunny.
messages saved on the thread: 4
```

Compare this with the in-process call in layer 1. The agent is the same; the difference is that
the conversation now lives on the server. Send a second message with the same `thread_id` and the
agent sees the first. Restart the client and the thread is still there.
[`sample/clients/`](../sample/clients) has longer Python and JS versions, and
[module 05](./05-api-surface.md) covers every operation.

### From a browser: `useStream` behind a backend-for-frontend

[`sample/web-ui/`](../sample/web-ui) is a complete chat page in one React component. The hook
manages the thread, submits runs, follows the stream, and keeps `stream.messages` up to date:

```jsx
import { useStream } from "@langchain/react";

const stream = useStream({
  apiUrl: `${window.location.origin}/agent`,   // your own backend, not the Agent Server
  assistantId: "agent",
  threadId,                                      // null starts a new thread
  onThreadId: setThreadId,                       // remember it, so a reload rejoins
});

stream.submit({ messages: [{ type: "human", content: text }] });
stream.messages.map((m) => <li key={m.id}>{m.text}</li>);
```

Note the `apiUrl`. The browser never calls the Agent Server directly. It calls its own origin at
`/agent/*`, and a **backend-for-frontend** (BFF) forwards the request. The BFF is where the API key
lives and where you check who the user is. In the sample, the Vite development server plays the
BFF: `vite.config.js` proxies `/agent` to the Agent Server and adds `x-api-key` on the Node side,
so the key is never in the browser bundle. In production your own backend does the same job.

Run it against the dev server from layer 2:

```bash
cd sample/web-ui
npm install
cp .env.example .env        # LANGGRAPH_API_KEY stays empty for langgraph dev
npm run dev                 # http://localhost:5173
```

Captured in a browser, after asking "What is the weather in Paris, and what is 2+3?":

![The sample chat page: the human message, an AI message that calls get_weather and add, two tool messages with the results, and the final AI answer, with the thread ID shown in the header.](img/layers-08-web-ui.png)

Reloading the page kept all five messages: the hook stored the thread ID, and on reload it read
the thread back from the server. That is layer 2's persistence, visible in layer 3. During this
session the page called three routes through the proxy: `POST /threads`,
`POST /threads/{id}/runs/stream`, and `GET /threads/{id}/stream`.

### Things to decide in layer 3

- **Never put an API key in browser code.** Use a BFF, or put your own authentication in front of
  the server and pass the user's token with `defaultHeaders` or a custom `fetch`.
- **Your application decides which thread belongs to which user.** Store the mapping in your own
  database, or add thread metadata and a custom `auth` handler so the server filters threads per
  user ([module 04](./04-langgraph-json.md)).
- **Choose a `stream_mode`.** `updates` gives one event per step, `messages-tuple` gives tokens as
  the model writes them, `values` gives the whole state each step. `useStream` handles this for you.
- **Plan for interrupts.** If the agent pauses for human approval, the UI has to show the question
  and resume the run. `useStream` exposes the interrupt and a way to answer it.
- **A dropped connection does not stop the run** unless the client asked for that with
  `on_disconnect="cancel"`. The run keeps going on the server, and a client can join it again
  (`useStream` does this on reload). In the hook, `stream.stop()` cancels the run and
  `stream.disconnect()` only stops listening.

---

## The whole path, once more

Trace the message from the screenshot through all three layers:

1. **Layer 3.** `useStream` sends `POST /agent/threads/{id}/runs/stream`. The BFF adds the key and
   forwards it to the Agent Server.
2. **Layer 2.** The API saves a pending run and signals a worker. The worker loads the thread's last
   checkpoint and starts your graph.
3. **Layer 1.** The model asks for `get_weather` and `add`, the tools run your code, and the model
   answers. After each step the server saves a checkpoint.
4. **Back up through layer 2.** Each step's events go out over SSE.
5. **Back in layer 3.** `useStream` appends each message as its event arrives.

Each layer has a package, which helps when you read documentation or a dependency file:

![Which package belongs to which layer. Layer 1, Build: langgraph, langchain, deepagents. Layer 2, Serve: langgraph-api (the server), langgraph-cli, and the langgraph-cloud Helm chart. Layer 3, Call: langgraph-sdk for Python, @langchain/langgraph-sdk, and @langchain/react. Across all three: LangSmith, optional, for traces from every layer and Deployments to run layer 2 for you.](img/layers-07-packages.svg)

## Where to go next

| If you want to… | Read |
| --- | --- |
| See all three layers plus the production image in twenty minutes | [Quickstart](./00-quickstart.md) |
| Plan the infrastructure and choose a deployment path | [00 Orientation](./00-orientation.md) |
| Learn the server's objects properly | [01 Concepts](./01-concepts.md) |
| Build layer 1 from an empty folder, or wrap code you already have | [02](./02-new-project.md), [03](./03-existing-project.md) |
| Configure the contract between layers 1 and 2 | [04 `langgraph.json`](./04-langgraph-json.md) |
| Use every API operation from layer 3 | [05 API surface](./05-api-surface.md) |
| Run layer 2 in production | [06](./06-runtime-and-tuning.md), [07](./07-standalone-helm-deploy.md), [08](./08-langsmith-deployments-self-hosted.md) |

## Checkpoint

You are ready for the rest of the guide if you can answer these without looking back:

1. Your agent works when you call `agent.invoke` in a script. Name two things you cannot get without
   a server. (Any two of: network access for other programs, conversations that survive restarts,
   streaming to a browser, background runs, many users at once, crash recovery.)
2. Which file connects layer 1 to layer 2, and what does its `graphs` key hold? (`langgraph.json`;
   a graph ID mapped to the Python path of a graph or a factory.)
3. A user sends a second message. How does the agent remember the first? (Both runs use the same
   thread; the server loads the thread's last checkpoint before the second run.)
4. Why does the browser in the sample call `/agent` on its own origin? (So a backend can add the API
   key and check the user. The key never reaches the browser.)

## Gotchas

- **The names overlap.** `langgraph` is the library, `langgraph-cli` the command, `langgraph-api`
  the server, `langgraph-sdk` the client, and `langgraph-cloud` the Helm chart. "Agent Server" is the
  runtime and "LangSmith Deployment" the managed product. The package map above sorts them by layer.
- **`useStream` moved packages.** Current documentation imports it from `@langchain/react`. Older
  examples, including some in this guide's history, import it from `@langchain/langgraph-sdk/react`,
  which is the 1.x location.
- **A graph ID is also an assistant ID.** Each graph gets a default assistant, so `"agent"` works
  wherever an assistant ID is expected. Create more assistants only when you need different
  settings for the same graph.
- **`langgraph dev` is not a small production server.** It keeps state in local files, has no
  authentication, and is not tuned for load. Use it only for development.

## References

- Agent Server overview: https://docs.langchain.com/langsmith/agent-server
- Application structure: https://docs.langchain.com/langsmith/application-structure
- LangGraph CLI: https://docs.langchain.com/langsmith/cli
- Frontend SDKs overview: https://docs.langchain.com/oss/javascript/langchain/frontend/overview
- Build a web frontend for an Agent Server deployment: https://docs.langchain.com/langsmith/javascript/managed-agents-custom-frontend
- `useStream` reference: https://reference.langchain.com/javascript/langchain-react/useStream
- `useStream` behind a proxy (the routes a BFF must forward): https://github.com/langchain-ai/langgraphjs/blob/main/libs/sdk-react/docs/transports.md
- Custom authentication: https://docs.langchain.com/langsmith/custom-auth
- Cancel a run on disconnect: https://docs.langchain.com/langsmith/cancel-run#cancel-on-disconnect
