# Discord Activities & Tutorials Guide Agent

A LangGraph agent that helps developers build **Discord Activities** and follow the official **Discord developer tutorials**. It answers from the official [Discord API Docs](https://github.com/discord/discord-api-docs) using RAG, and it knows the current date and time.

Everything runs locally with **Ollama** (`qwen3:4b-instruct` as the LLM, `nomic-embed-text` for embeddings) inside Google Colab.

**Tools**
- `search_discord_docs(query)`: RAG over the Activities guides (`developers/activities/**/*.mdx`) and Tutorials (`developers/tutorials/*.mdx`)
- `get_time(timezone)`: the current date and time
- `check_discord_status()`: Discord's live status from the public discordstatus.com API (Bonus 3)

**Bonuses done:** all three. See [Bonus](#bonus) at the end.

## Files

| File | What it is |
|---|---|
| `discord_agent.ipynb` | All the code: loading, cleaning, chunking, embedding, Chroma, tools, agent, traces |
| `agent_graph.png` | Picture of the agent's graph (deliverable 6) |
| `retrieval_results.md` | Full context returned by the vector DB for each sample question (deliverable 5) |
| `agent_traces.md` | Full agent traces: tools called, arguments, final answers (deliverable 7) |
| `app.py` | Streamlit chat app for the same agent (Bonus 2) |
| `streamlit_app_1.png`, `streamlit_app_2.png` | Screenshots of the running Streamlit app (Bonus 2) |

## How to run

1. Open `discord_agent.ipynb` in Google Colab (CPU or T4 GPU runtime).
2. Run all cells. The notebook installs Ollama, pulls `qwen3:4b-instruct` and `nomic-embed-text`, and clones the docs:
   ```bash
   git clone --depth 1 https://github.com/discord/discord-api-docs.git
   ```
3. Python packages: `langgraph langchain-ollama langchain-chroma numpy` (Bonus 1 adds `sentence-transformers pillow`, Bonus 2 adds `streamlit`)
4. The Streamlit app runs with `streamlit run app.py` from the same folder (it reuses `chroma_db/` built by the notebook). In Colab, the notebook opens it through a public Cloudflare Tunnel link.

**Corpus:** 18 `.mdx` files (14 Activities guides including `development-guides/`, 4 Tutorials), 187,152 characters.

---

## 1. Chunking method, and why

**Heading-based (structure-aware) chunking with a size cap.**

1. Each page is split at its `## ` headings, so one chunk = one section = one topic (the same idea as section 14 of the agents lab).
2. Sections longer than **2000 characters (about 500 tokens)** are split again at `### ` sub-headings.
3. If a piece is still too long, paragraphs are packed together up to 2000 characters. **A fenced code block is never cut in half.**
4. Every chunk starts with a context line `[Page title > Section heading]`, so it still makes sense when it is retrieved on its own. Metadata keeps `source`, `title` and `section`.

Result: **186 chunks** from 18 files (smallest 71, largest about 2070 characters).

**Why:** the Discord docs are already organised by headings, so splitting at headings keeps each chunk on one topic. Fixed-size chunks would cut steps, sentences and code blocks in the middle and mix unrelated topics. The size cap matters because some tutorial sections are up to 10,000 characters long, and one huge chunk mixes many topics and gives a weak embedding. Keeping code blocks whole matters because a broken code example is useless: for example, the `.env` block of the Linked Roles tutorial must come back complete.

## 2. Chunk cleaning, and why

The docs are **MDX** (Markdown + JSX for the Mintlify website), so the raw text contains a lot of website markup that is not documentation. Cleaning reduced the corpus from **187,152 to 164,561 characters**.

| What | What we do | Why |
|---|---|---|
| YAML frontmatter (`---` `title:` `description:` `---`) | Removed. The `title` is kept and added to every chunk | Metadata, not content. The title gives each chunk context |
| JSX `import` lines (`import {LinkButton} from '/snippets/...'`, icons) | Removed | Website code. Adds noise to embeddings |
| Mintlify JSX components (`<Card>`, `<CardGroup>`, `<Accordion>`, `<Steps>`, `<Step>`, icons, `<ManualAnchor>`) | Tags removed, **text inside kept**. `Card` / `Accordion` / `Step` titles kept as bold lines | The tags are layout. Their text and titles are content |
| `<Info>` / `<Warning>` | Replaced by `Note:` / `Warning:` | Keeps the meaning of the callout without the tag |
| Leftover HTML tags (`<div>`, `<p>`, `<h1>`, `<img>`) | Removed | Layout only |
| Relative links `[text](/developers/...)` | Replaced by the link text. Full `https://` links kept | The path means nothing outside the website and wastes tokens. The link text carries the meaning |
| Images `![alt](/images/...)` | Replaced by `[Image: alt text]` | The picture cannot be embedded as text, but its description can |
| Horizontal rules `---` and component indentation | Removed | Noise |
| **Fenced code blocks** | **Left untouched** | Code contains real `import` lines and placeholders like `<YOUR CLIENT ID>` that must survive |

## 3. Embedding model

**`nomic-embed-text`** (768 dimensions), run locally with Ollama.
Free, no API key, good on English technical text, supports long inputs (our chunks are at most about 500 tokens), and it is the model used in the agents lab.

## 4. Vector DB and distance metric

**Chroma** (`langchain-chroma`), persisted to `chroma_db/`, collection `discord_docs`.

**Distance metric: cosine** (`hnsw:space = "cosine"`). Chroma's default is `l2`, so we changed it on purpose. Cosine compares the direction of two vectors (their meaning) and ignores their length, which is what text embedding models are trained for. Scores below are **cosine distance: lower = more similar**.

## 5. Sample questions and the context the vector DB returned

Top results (k = 3 here; the agent's tool uses k = 4). The full text of every chunk is in [`retrieval_results.md`](retrieval_results.md).

**"My embedded web app inside Discord gets blocked by the browser's Content Security Policy ... how do I fix it?"**
| Distance | Source > Section |
|---|---|
| 0.283 | `activities/development-guides/networking.mdx > Security Considerations` |
| 0.294 | `activities/building-an-activity.mdx > Step 5: Authorizing & authenticating users` |
| 0.296 | `activities/development-guides/user-actions.mdx > Open External Link` |

**"What is the Gateway Close Event code for Invalid Shard, and can you reconnect?"**
| Distance | Source > Section |
|---|---|
| 0.397 | `activities/development-guides/multiplayer-experience.mdx > Preventing unwanted activity sessions` |
| 0.410 | `tutorials/hosting-on-cloudflare-workers.mdx > Code deep dive` |
| 0.423 | `activities/development-guides/networking.mdx > Security Considerations` |

All three are unrelated and have high distances. Gateway close codes are documented in the Gateway **topics** pages, which are **not** part of the Activities/Tutorials corpus (a text search of the 18 files finds neither "Invalid Shard" nor "4010"). The correct behaviour is to say the docs don't cover it, not to invent a code.

**"What are Linked Roles in Discord?"**
| Distance | Source > Section |
|---|---|
| 0.195 | `tutorials/configuring-app-metadata-for-linked-roles.mdx > Introduction` |
| 0.262 | `tutorials/configuring-app-metadata-for-linked-roles.mdx > Trying it out` |
| 0.293 | `tutorials/configuring-app-metadata-for-linked-roles.mdx > Running your app` |

**"Give me the .env variables needed for the Linked Roles tutorial"**
| Distance | Source > Section |
|---|---|
| 0.310 | `tutorials/configuring-app-metadata-for-linked-roles.mdx > Running your app` (contains the full `.env` block) |
| 0.322 | `tutorials/configuring-app-metadata-for-linked-roles.mdx > Introduction` |
| 0.328 | `tutorials/configuring-app-metadata-for-linked-roles.mdx > Running your app` |

"What's today's date?" and "Hi, what can you help me with?" do not need the docs, so the agent does not search for them.

## 6. The agent

A **ReAct agent in LangGraph** (based on sections 9 and 15 of the agents lab):

![Agent graph](agent_graph.png)

- **`agent` node**: `qwen3:4b-instruct` with both tools bound and a system prompt. It either answers or asks for a tool.
- **`tools` node** (`ToolNode`): runs the requested tool calls (`search_discord_docs`, `get_time`, and `check_discord_status` from Bonus 3).
- **`tools_condition`**: tool calls go to `tools`, otherwise to `END`. The `tools -> agent` edge is the loop, so the agent can call several tools for one question.
- **`InMemorySaver` checkpointer**: short-term memory per `thread_id`, so Turn 2 of the Linked Roles conversation understands "that tutorial".

**System prompt rules:** search the docs for any Discord question (the model is told its own Discord knowledge is unreliable); answer only from the returned text and name the source; if the docs don't contain the answer, say *"This is not covered in the Activities/Tutorials docs I can search."*; call `get_time` when the answer depends on today's date; call both tools when needed; no tools for greetings.

**Safety check in the `agent` node:** the 4B model sometimes skipped a tool it needed. It answered Gateway questions from memory (inventing "4001"), and once guessed the date as "2023-10-05". So, if the model answers without tools, the node checks once: if it said "not covered" without having searched in this turn, or the question mentions today/date/current time and `get_time` has not run, the model is reminded to call the missing tool and tries again. The model still chooses the tool arguments itself.

## 7. Agent traces

Each conversation uses its own `thread_id`. The two Linked Roles turns share one thread so the agent remembers Turn 1. Full traces with arguments and complete answers: [`agent_traces.md`](agent_traces.md).

| Needs | Question | Tools called (arguments) | Final answer (summary) |
|---|---|---|---|
| Docs only | CSP blocks my embedded app's requests to my backend | `search_discord_docs(query="Embedded App SDK Content Security Policy external API fetches")` | Activities are sandboxed behind the Discord proxy, so direct requests to external domains fail with `blocked:csp`. Fix: add a **URL Mapping** in the Developer Portal and use the Embedded App SDK's **`patchUrlMappings`** (example code). Source: `networking.mdx > Using External Resources` |
| Docs only | Gateway Close Event code for Invalid Shard | `search_discord_docs(query="Gateway Close Event code Invalid Shard reconnection")` | "This is not covered in the Activities/Tutorials docs I can search." (correct: no code is invented) |
| Time only | What's today's date? | `get_time(timezone="UTC")` | Today's date is Thursday, 10 December 2026. |
| Both tools, Turn 1 | What are Linked Roles in Discord? | `search_discord_docs(query="Linked Roles in Discord")` | Roles that require users to connect a 3rd-party service and meet criteria; apps define role connection metadata and an OAuth2 flow with the `role_connections.write` scope. |
| Both tools, Turn 2 | `.env` variables for that tutorial, with a date header | `search_discord_docs(query=".env variables for linked roles tutorial")` and `get_time(timezone="UTC")`. "That tutorial" was resolved from Turn 1 through the thread's memory | `# Date: Thursday, 10 December 2026` + `DISCORD_CLIENT_ID`, `DISCORD_CLIENT_SECRET`, `DISCORD_TOKEN`, `DISCORD_REDIRECT_URI`, `COOKIE_SECRET` |
| No tool | Hi, what can you help me with? | none | Describes what it can help with (Discord apps, Activities, the Embedded App SDK, tutorials like Linked Roles, Discord's status, today's date). |
| Bonus 3 | Is Discord down right now? Are there any ongoing incidents? | `check_discord_status()` | Discord is up, all major services operational, no ongoing incidents. |

**Observations**
- Before the system-prompt rules and the safety check, the 4B model answered 3 of 6 questions from memory, without tools, and got them wrong. That matches the lab's warning that small models are fragile at choosing tools.
- The answers can still add small details that are not in the retrieved text. A bigger model (e.g. `qwen3:14b`) would follow the "only from the docs" rule more strictly.

---

## Bonus

### Bonus 1: Multimodal (CLIP) image embeddings

- The 18 `.mdx` files reference images as `![alt](/images/...)`. These are collected from `discord-api-docs/images/`, without duplicates and without SVG files (SVG is vector code, not a picture CLIP can read): **40 images** (PNG, WebP, GIF, JPG).
- Each image keeps metadata: its path, its alt text, and the page and section it appears in.
- **Embedding model:** `clip-ViT-B-32` (via `sentence-transformers`). CLIP puts **images and text in the same 512-dimension space**, so a text question can find a screenshot. The **pictures themselves** are embedded, not only their alt text.
- **Vector DB:** a second Chroma collection, `discord_images` (in `chroma_images/`), with the **cosine** metric, kept separate from the text chunks because the two models' vectors are not comparable.
- **Search:** the text query is embedded with CLIP's text encoder, and the nearest images are returned and displayed.

| Text query | Top images (cosine distance) |
|---|---|
| "URL mapping settings in the developer portal" | Activity Settings screenshots (0.702, 0.702), **Configuring your URL Mapping** (0.708) |
| "OAuth2 consent screen" | **Configure OAuth2** (0.700), Redirect URI in Activity Settings (0.702), Enabling Activities in Settings (0.713) |
| "Linked role verification setup" | **Connected** (0.688), **Consent Dialog** (0.690), **Connect accounts** (0.695), all from the Linked Roles tutorial |

CLIP's text-to-image distances are always high (about 0.69–0.71), because text and pictures never match as closely as text and text. What matters is the ranking: the returned screenshots fit the queries.

### Bonus 2: Streamlit application

`app.py` is a chat web app for the same agent (same 3 tools, system prompt and safety check). It loads the existing `chroma_db/` instead of embedding the docs again. It has conversation memory per browser session, a **"Tools used"** panel under each answer showing every tool call and its arguments, sample questions in the sidebar, and a **New conversation** button. In Colab it runs with `streamlit run app.py` and is opened through a public **Cloudflare Tunnel** (`*.trycloudflare.com`) link.

![Streamlit app, Linked Roles](streamlit_app_1.png)
![Streamlit app, .env with today's date](streamlit_app_2.png)

In the app, Turn 1 called `search_discord_docs({'query': 'Linked Roles in Discord'})`. Turn 2 called **both** `search_discord_docs({'query': '.env variables for linked roles tutorial'})` and `get_time({'timezone': 'UTC'})`, and answered with the 5 variables under `# Date: Thursday, 10 December 2026`.

### Bonus 3: Live public API tool

`check_discord_status()` calls Discord's public status API (`https://discordstatus.com/api/v2/summary.json`, no key needed) and returns the overall status, the status of each top-level service (API, Gateway, Voice, Media Proxy, ...) and any ongoing incidents. Network errors are returned as text instead of crashing the agent. The system prompt tells the agent to use it when the user asks whether Discord is down.

Trace for **"Is Discord down right now? Are there any ongoing incidents?"**: tool called `check_discord_status()` (no arguments), result "All Systems Operational", 11 services operational, 0 incidents. Final answer: Discord is up with no ongoing incidents, and all major services are operational.
