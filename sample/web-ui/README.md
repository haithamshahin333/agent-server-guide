# web-ui: a React chat page for the Agent Server

Layer 3 of [Start here: the three layers](../../docs/00-layers.md). One React component
(`src/Chat.jsx`) uses the `useStream` hook from `@langchain/react` to create a thread, submit runs,
follow the stream and render the messages of any messages-based graph in
[`../my-agent`](../my-agent).

The browser never talks to the Agent Server directly. It calls `/agent/*` on its own origin, and
the Vite dev server (`vite.config.js`) forwards those calls and adds `x-api-key` on the Node side.
That proxy stands in for the backend-for-frontend your production app needs. `LANGGRAPH_API_KEY` has
no `VITE_` prefix, so Vite never puts it in the browser bundle.

## Run it

```bash
# terminal 1: the Agent Server (layer 2)
cd ../my-agent && uv sync && cp .env.example .env   # add OPENAI_API_KEY for the agent graph
uv run langgraph dev

# terminal 2: the UI (layer 3)
cd ../web-ui
npm install
cp .env.example .env        # leave LANGGRAPH_API_KEY empty for langgraph dev
npm run dev                 # open http://localhost:5173
```

Add `?assistant=echo` to the URL to chat with the model-free `echo` graph instead of `agent`.
For a deployed server, set `AGENT_SERVER_URL` and `LANGGRAPH_API_KEY` in `.env`.

| File | What it shows |
| --- | --- |
| `src/Chat.jsx` | `useStream` options (`apiUrl`, `assistantId`, `threadId`, `onThreadId`), `submit`, `stop`, `messages`, `isLoading`, `error` |
| `vite.config.js` | The BFF proxy: path rewrite and server-side key injection |
| `.env.example` | The two server-side settings |

`npm run dev` is a development server. For production, build the static files (`npm run build`) and
serve them from a backend that authenticates the user, then forwards `/agent/*` with the key. The
routes such a backend must forward are listed under "Behind a proxy" in the
[`useStream` transports doc](https://github.com/langchain-ai/langgraphjs/blob/main/libs/sdk-react/docs/transports.md).
