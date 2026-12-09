# Open-source code, models, datasets and developer tooling for a Vietnamese multi-agent crisis-command system (observed 9 Dec 2026)

Reading notes for the writer:
- Every GitHub repo below was checked through the GitHub API on 2026-12-09: stars, licence (SPDX), date of last commit on the default branch, and latest release tag and date. The cited source for those numbers is the repo URL. Where GitHub reported "NOASSERTION" I opened the LICENSE file and report what it actually says.
- Hugging Face (HF) figures (licence, likes, downloads, creation date, pipeline type) come from the HF API on the same day. The source is the model or dataset URL.
- Licence flags used: [NC] = non-commercial; [AGPL]/[GPL] = copyleft; [ELv2]/[BSL] = source-available, not OSI open source; [custom] = vendor licence, read before shipping.
- "Search summary" means the fact came from a search digest and the page itself was not opened. Treat those as lower confidence.
- Opinions and recommendations are only in "Inferences".

Bottom-line picks (my recommendation; reasoning is in each section's Inferences):

| Component | 3-day MVP (qualifier 12 Dec) | Production roadmap (final 8 Jan and after) |
|---|---|---|
| Orchestration | LangGraph 1.3 (supervisor-as-tools + `interrupt()` for operator approval), Pydantic models for every agent output | Same, plus Postgres checkpointer and Langfuse traces; Temporal or DBOS only if multi-day workflows appear |
| Tool and UI protocols | Internal tools as one FastMCP server; plain SSE to the dashboard | MCP (spec 2026-07-28) for tools, AG-UI (CopilotKit) for agent-to-UI streaming, A2A v1.0 only to integrate with outside agencies |
| ASR (voice) | faster-whisper + whisper-large-v3-turbo, or PhoWhisper | Benchmark gipformer-68M (MIT), Qwen3-ASR-0.6B (Apache) and PhoWhisper on our own noisy flood-call audio |
| Vision | Ollama `gemma4:e4b` (Apache, image + short audio) on the laptop | Gemma-4-12B or Qwen3.5-9B served by vLLM on a GPU |
| Vietnamese text | Use the LLM for classification, NER, diacritics and teencode | Fine-tune an MIT encoder (phobert-base/large, *not* phobert-base-v2, which is AGPL) on our own labelled data |
| Embeddings and dedup | bge-m3 (MIT) or AITeamVN/Vietnamese_Embedding (Apache), plus pgvector, plus a geo/time window | Add Vietnamese_Reranker, MinHash (datasketch) and imagededup |
| Addresses | `vietnamadminunits` (MIT) for 63→34 province parsing and conversion, and thanglequoc DB (MIT, GIS) | Same, plus a self-hosted Photon (Apache) geocoder on OSM |
| Routing | OSRM (BSD-2) for ETAs and VROOM (BSD-2) for assignment with priorities | Valhalla (MIT) with `exclude_polygons` for flooded roads, plus VROOM and OR-Tools |
| Map | MapLibre GL + deck.gl + a PMTiles Vietnam extract | Martin tile server for PostGIS layers, offline PWA (Serwist) |
| Backend | FastAPI + Postgres (PostGIS + pgvector) + SSE | Add NATS JetStream or Valkey streams, Qwen3Guard moderation, promptfoo in CI |
| Dev harness | CLAUDE.md/AGENTS.md, official plugins (context7, playwright, pyright-lsp, code-review, security-guidance), format/lint and `.env`-protect hooks, gitleaks | Spec Kit or OpenSpec specs per feature, GitHub MCP + Claude Code Action review |

## 1. Agent orchestration frameworks, durable execution and interop protocols (MCP, A2A, AG-UI)

### Takeaway
Every major framework is maintained with near-daily commits. Human-in-the-loop (HITL) interrupts, typed outputs and OpenTelemetry-style tracing are now standard. For a Python/FastAPI student team the safest choice is LangGraph 1.3: a graph with a checkpointer and `interrupt()`/`Command(resume=…)`, MIT licence, Postgres and SQLite checkpointers. Pydantic AI is the strongest typed alternative, with ten durable-execution backends. Google ADK 2.x is the most batteries-included option (graph workflows, tool confirmation, evaluation, A2A). Protocols have settled into three layers: MCP for agent↔tools (spec 2026-07-28, now stateless), A2A v1.0 for agent↔agent (moved to the Agentic AI Foundation), and AG-UI for agent↔user interface.

### Cited Findings

**Framework status (GitHub, 2026-12-09)**
- LangGraph: 46.0k stars, MIT, release 1.3.0 on 2026-12-08, commits daily. The JS version, langgraphjs, has 3.5k stars, MIT — [langchain-ai/langgraph](https://github.com/langchain-ai/langgraph), [langgraphjs](https://github.com/langchain-ai/langgraphjs)
- LangGraph HITL works like this:
  - `interrupt()` pauses the graph, saves state through a checkpointer, and returns the payload to the caller. Resume with `Command(resume=…)` and the same `thread_id`. A checkpointer is required, and a durable database-backed one is recommended for production.
  - On resume the node re-runs from its start, so non-idempotent side effects must come after the interrupt.
  - Interrupt response schemas (Pydantic, TypedDict or dataclass, validated on resume) need `langgraph>=1.2.12`.
  — [LangGraph interrupts docs](https://docs.langchain.com/oss/python/langgraph/interrupts)
- The LangGraph repo ships `checkpoint-postgres`, `checkpoint-sqlite` and `checkpoint-conformance` libraries — [langgraph/libs](https://github.com/langchain-ai/langgraph/tree/main/libs)
- The `langgraph-supervisor-py` library is now ARCHIVED. Its README says LangChain "now recommend[s] using the supervisor pattern directly via tools rather than this library" — [langgraph-supervisor-py](https://github.com/langchain-ai/langgraph-supervisor-py). `langgraph-swarm-py` is still active: 1.6k stars, MIT, release 0.1.0 in Dec 2025 — [repo](https://github.com/langchain-ai/langgraph-swarm-py). The Next.js `agent-chat-ui` for LangGraph is ARCHIVED — [repo](https://github.com/langchain-ai/agent-chat-ui)
- OpenAI Agents SDK (Python): 31.1k stars, MIT, v0.26.2 on 2026-12-01, so still 0.x. The JS version has 4.1k stars, MIT — [openai-agents-python](https://github.com/openai/openai-agents-python), [openai-agents-js](https://github.com/openai/openai-agents-js)
- OpenAI Agents SDK HITL:
  - Set `needs_approval=True` or pass a callable that fails closed. Paused runs appear in `result.interruptions` as `ToolApprovalItem` entries. Decide with `state.approve()` or `state.reject()`.
  - `RunState.to_json()`/`from_json()` persists a paused run. The docs warn that snapshots are not authenticated and that side-effecting tools need idempotency keys.
  - Trace metadata survives a resume. The docs list LiteLLM and Any-LLM adapters for non-OpenAI models.
  — [Agents SDK HITL docs](https://openai.github.io/openai-agents-python/human_in_the_loop/)
- Google ADK versions: adk-python has 22.6k stars, Apache-2.0, v2.16.0 on 2026-12-03. adk-go has 9.1k stars (v2.9.0). adk-js has 1.5k stars — [adk-python](https://github.com/google/adk-python), [adk-go](https://github.com/google/adk-go), [adk-js](https://github.com/google/adk-js). The samples repo now redirects to google/adk-recipes (10.8k stars, Apache) — [adk-recipes](https://github.com/google/adk-recipes)
- Google ADK features, per its docs:
  - Languages: Python, TypeScript, Go, Java and Kotlin.
  - Workflow agents: Sequential, Loop and Parallel. Graph workflows are new in ADK 2.0.
  - HITL: "user choice prompts and action confirmations for tools".
  - Models: Gemini, Claude, OpenAI, Gemma, Ollama, vLLM and LiteLLM.
  - Evaluation, including user and environment simulation. Logging, metrics and traces.
  - A2A and MCP support. Deploys to containers, Cloud Run or GKE.
  — [adk.dev](https://adk.dev/)
- Microsoft Agent Framework repo: MIT, releases python-1.27.0 and dotnet-1.29.0 on 2026-12-08. The GitHub API shows only 249 stars but 2,681 forks. That star count is anomalous and unexplained, so use forks and release cadence as the adoption signal — [microsoft/agent-framework](https://github.com/microsoft/agent-framework)
- Microsoft Agent Framework, per its docs:
  - It is the "direct successor" of Semantic Kernel and AutoGen.
  - Components: agents; a "Harness Agent" with planning, context compaction, tool approval and observability; functional and graph workflows; and state management for long-running and HITL work.
  - Providers: Foundry, Anthropic, Azure OpenAI, OpenAI, Ollama.
  - Go is in public preview.
  — [MS Learn overview, updated 2026-10-28](https://learn.microsoft.com/en-us/agent-framework/overview/agent-framework-overview)
- AutoGen is ARCHIVED; its last release was python-v0.7.5 on 2025-09-30 — [microsoft/autogen](https://github.com/microsoft/autogen). Semantic Kernel is still released: 28.9k stars, MIT, python-1.48.0 — [repo](https://github.com/microsoft/semantic-kernel)
- CrewAI: 61.7k stars, MIT, 1.15.51 on 2026-12-08 — [crewAI](https://github.com/crewAIInc/crewAI). The `@human_feedback` decorator brings HITL into Flows (CrewAI ≥1.8.0). In FastAPI, call `await flow.resume_async()` — [CrewAI docs](https://docs.crewai.com/edge/en/learn/human-feedback-in-flows) (search summary)
- Claude Agent SDK:
  - Python: 8.8k stars, MIT, v0.2.190 on 2026-12-04. TypeScript: 1.9k stars, v0.3.340, with no OSS licence file (Anthropic terms).
  - It exposes the Claude Code toolset (Read/Write/Edit/Bash). Approvals go through `allowed_tools`/`disallowed_tools`, `permission_mode` and a `can_use_tool` callback. It also supports hooks and custom tools as in-process MCP servers.
  — [claude-agent-sdk-python README](https://github.com/anthropics/claude-agent-sdk-python), [TS repo](https://github.com/anthropics/claude-agent-sdk-typescript)
- Pydantic AI: 21.6k stars, MIT, v2.80.0 on 2026-12-09 — [pydantic-ai](https://github.com/pydantic/pydantic-ai). Durable-execution backends:
  - Co-maintained with the vendors: Temporal, DBOS, Prefect, Restate and AWS Lambda.
  - Also supported: Hatchet, Absurd, pgtask, Azure Durable Task and Airflow.
  - Each agent uses one engine. `StepPersistence` snapshots each step without needing an engine.
  — [Pydantic AI durable execution docs](https://pydantic.dev/docs/ai/integrations/durable_execution/overview/)
- LlamaIndex: 53.2k stars, MIT, v0.14.26. Workflows now live in `run-llama/llama-agents` (474 stars, MIT; the old `workflows-py` URL redirects there) — [llama_index](https://github.com/run-llama/llama_index), [llama-agents](https://github.com/run-llama/llama-agents)
- Mastra (TypeScript): 30.1k stars, @mastra/core 1.87.0. LICENSE.md says content under any `ee/` directory has a separate enterprise licence ([custom] for those parts) — [LICENSE.md](https://github.com/mastra-ai/mastra/blob/main/LICENSE.md). HITL uses `suspend()`/`resume()` with a `resumeSchema`, and snapshots persist across restarts — [Mastra HITL docs](https://mastra.ai/docs/workflows/human-in-the-loop) (search summary)
- Agno: 43.4k stars, Apache-2.0, v3.3.2 on 2026-12-08 — [agno](https://github.com/agno-agi/agno). smolagents: 30.7k stars, Apache-2.0, v1.26.0 (May 2026) — [smolagents](https://github.com/huggingface/smolagents)
- Structured-output helpers: instructor (14.2k stars, MIT, v1.18.0) — [567-labs/instructor](https://github.com/567-labs/instructor). LiteLLM (64.8k stars) is MIT except `litellm/enterprise/` — [LICENSE](https://github.com/BerriAI/litellm/blob/main/LICENSE)

**Durable execution**
- Temporal server: 25.0k stars, MIT, v1.32.3 on 2026-12-07. The Python SDK is at 1.38.0, released 2026-12-09 — [temporal](https://github.com/temporalio/temporal), [sdk-python](https://github.com/temporalio/sdk-python)
- DBOS Transact (Python) offers Postgres-backed durable workflows: 1.7k stars, MIT, 3.7.0 — [dbos-transact-py](https://github.com/dbos-inc/dbos-transact-py)
- Restate is [BSL] Business Source License 1.1, not open source — [LICENSE](https://github.com/restatedev/restate/blob/main/LICENSE)

**Interop protocols**
- MCP spec 2026-07-28, main changes:
  - Protocol-level sessions and the `initialize` handshake are gone, making MCP stateless. A new `server/discover` RPC advertises versions and capabilities.
  - Tasks moved to an official extension.
  - Multi Round-Trip Requests (MRTR) replace server-initiated sampling and elicitation.
  - OpenTelemetry trace-context keys go in `_meta`.
  - Roots, Sampling and Logging are deprecated, with a 12-month deprecation policy.
  — [MCP changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog)
- MCP SDKs and servers:
  - python-sdk: 25.1k stars, MIT, v2.3.0. typescript-sdk: v2.5.0.
  - The reference `servers` repo (92.7k stars) is moving from MIT to Apache-2.0.
  - FastMCP is now PrefectHQ/fastmcp: 28.9k stars, Apache-2.0, v4.2.7.
  — [python-sdk](https://github.com/modelcontextprotocol/python-sdk), [servers LICENSE](https://github.com/modelcontextprotocol/servers), [fastmcp](https://github.com/PrefectHQ/fastmcp)
- The Agentic AI Foundation (AAIF, under the Linux Foundation) was formed on 9 Dec 2025 with MCP, goose and AGENTS.md as founding projects — [Linux Foundation](https://linuxfoundation.org/press/linux-foundation-announces-the-formation-of-the-agentic-ai-foundation)
- A2A:
  - v1.0, the first stable spec, shipped in March 2026. It added signed agent cards, multi-tenancy and version negotiation. A2A joined AAIF in Aug 2026 — [AAIF blog](https://aaif.io/blog/a2a-joins-aaif) (search summary)
  - The spec repo has 26.9k stars, Apache-2.0, v1.0.1 (2026-05-28). a2a-python is at v1.4.1 — [a2aproject/A2A](https://github.com/a2aproject/A2A), [a2a-python](https://github.com/a2aproject/a2a-python)
- AG-UI:
  - 22.8k stars, MIT, released 2026-12-08. It is an event-based agent↔user protocol covering streaming, typed shared state, HITL interrupts and generative UI.
  - First-party support: MS Agent Framework, ADK, AWS Strands, Mastra, Pydantic AI, Agno, LlamaIndex, AG2. Partnerships: LangGraph and CrewAI. Community support: Claude Agent SDK and OpenAI Agents SDK.
  - The docs frame MCP as agent↔tools, A2A as agent↔agent, and AG-UI as agent↔user.
  — [AG-UI docs](https://docs.ag-ui.com/introduction), [repo](https://github.com/ag-ui-protocol/ag-ui)
- CopilotKit, the reference AG-UI frontend: 39.2k stars, MIT, v1.92.0 — [CopilotKit](https://github.com/CopilotKit/CopilotKit). The Vercel AI SDK is Apache-2.0 (28.5k stars) — [vercel/ai](https://github.com/vercel/ai)

### Inferences
- **MVP: LangGraph 1.3 in Python.** Use one `StateGraph` with nodes intake → normalise → verify/dedup → triage → route → sitrep, and a supervisor implemented as tool-calling (not the archived library). Start with `SqliteSaver` and switch to `PostgresSaver` later. Put an `interrupt()` before "dispatch" so the operator approves or edits the team assignment; that is the HITL story judges want. Every node returns a Pydantic model, which gives typed and validated outputs.
- **Why not the others for this team:**
  - OpenAI Agents SDK is still 0.x and OpenAI-centric.
  - ADK is excellent but nudges toward Google Cloud.
  - MS Agent Framework is strongest in .NET/Azure.
  - CrewAI's role-play abstraction is less deterministic for dispatch logic.
  - Claude Agent SDK is a coding-agent harness (file and shell tools). It is great for an "ops copilot" but too heavy for per-message triage.
  - Mastra only fits if the backend is TypeScript.
  - Pick one framework, not two.
- **Production:** LangGraph plus the Postgres checkpointer is enough durability for HITL pauses of minutes to hours. Add Temporal (MIT) or DBOS (MIT, Postgres-only, lighter) only if workflows span days or need guaranteed retries of external calls (SMS, Zalo). Avoid Restate (BSL) in a product unless the licence has been reviewed.
- **Protocols:** Wrap geocode, route, DB and weather lookups as one FastMCP server. The runtime agents and Claude Code (during development) can then share the same tools. Stream agent state to the dashboard over AG-UI events, via CopilotKit or raw SSE. Present A2A as the roadmap path for exchanging data with other agencies' agents, not as MVP work. Note that MCP 2026-07-28 is stateless and deprecates Sampling, so new MCP servers should not depend on it.

### Gaps
- The CrewAI and Mastra docs were seen only through search summaries; their exact APIs are not verified.
- The anomalous star count on microsoft/agent-framework is unexplained.
- I found no neutral 2026 benchmark comparing frameworks on latency, cost or reliability.

## 2. Open-source crisis and emergency repos worth reading or forking

### Takeaway
The mature crisis platforms fall into two groups:
- **Copyleft:** Ushahidi (AGPL-3.0), HOT Field-TM (AGPL), KoboToolbox (AGPL).
- **Abandoned:** CogniCity/PetaBencana (GPL-3.0, last commit 2019) and QCRI AIDR (AGPL, last commit 2018).

They are good for studying data models and workflows, but unsafe to fork into a proprietary product. The permissive, active options are Sahana Eden (MIT, release 6.3 in Nov 2026), ODK Central (Apache) and Crisis Cleanup (Apache). "Multi-agent LLM disaster response" repos on GitHub are hackathon-grade (0–7 stars), so there is no reference implementation to lift. The Vietnamese references are Cuuhomientrung (2020, Django, no licence) and thongtincuuho.org (Oct 2025, code not public).

### Cited Findings
- **Ushahidi Platform:**
  - Backend repo: 735 stars, [AGPL] (LICENSE.md is GNU AGPL-3.0), last commit 2026-11-27, release v2025.04.0.
  - The README says it collects SMS, Twitter, RSS and email, then categorises, geo-locates and publishes on a map. The backend is a REST API started with Docker `make start`.
  - The browser client `platform-client-mzima` has 17 stars and release v2026.41.0 (2026-10-08).
  — [ushahidi/platform](https://github.com/ushahidi/platform), [platform-client-mzima](https://github.com/ushahidi/platform-client-mzima)
- **Sahana Eden:** "Rapid Application Development Kit for Humanitarian and Emergency Management". 38 stars, MIT, release 6.3 on 2026-11-10 — [sahana/eden](https://github.com/sahana/eden)
- **CogniCity (PetaBencana, Indonesia):**
  - `cognicity-server`: 3 stars, [GPL] GPL-3.0, last commit 2019-01-10.
  - `cognicity-reports-telegram`: GPL-3.0, 2018.
  - `riskmap` web: GPL-3.0, 2019.
  — [cognicity-server](https://github.com/urbanriskmap/cognicity-server), [cognicity-reports-telegram](https://github.com/urbanriskmap/cognicity-reports-telegram), [riskmap](https://github.com/urbanriskmap/riskmap)
- **AIDR (QCRI):** 106 stars, [AGPL], last commit 2018-11-21, last release 2015 — [qcri-social/AIDR](https://github.com/qcri-social/AIDR)
- **HOT tools:**
  - Tasking Manager: 617 stars, BSD-2, v5.6.2 (2026-10-15).
  - Field Tasking Manager (`hotosm/fmtm` now redirects to `field-tm`): [AGPL] AGPL-3.0-or-later, 2026.4.4.
  — [tasking-manager](https://github.com/hotosm/tasking-manager), [field-tm](https://github.com/hotosm/field-tm)
- **Field data collection:**
  - ODK Central: 234 stars, Apache-2.0, v2026.4.0 (2026-12-04).
  - KoboToolbox `kpi`: [AGPL].
  — [getodk/central](https://github.com/getodk/central), [kobotoolbox/kpi](https://github.com/kobotoolbox/kpi)
- **Crisis Cleanup v4 web:** Vue 3, Apache-2.0, commit on 2026-12-09 — [crisiscleanup-4-web](https://github.com/CrisisCleanup/crisiscleanup-4-web)
- **Cuuhomientrung (2020 central-Vietnam floods):**
  - 222 stars, no licence (all rights reserved), last commit 2024-09-09.
  - Crowdsourced model:
    - Volunteers collect pleas for help, verify them by phone, and update a "households needing rescue" list.
    - Rescue units self-register.
    - Statistics are shown by province, district, commune and village.
    - The stated goal is to stop already-rescued households from circulating on social media.
  - Stack: Django 3.1 admin.
  — [README](https://github.com/Cuuhomientrung/cuuhomientrung), [requirements](https://github.com/Cuuhomientrung/cuuhomientrung/blob/master/requirements/base.txt)
- **thongtincuuho.org:**
  - Built overnight on 7–8 Oct 2025 by Từ Tất Huân and Nguyễn Thị Mai Anh, adapted from Vntraffic.app, for the Thái Nguyên floods (Typhoon Bualoi).
  - It auto-detects comments, extracts and categorises them, and plots them on a map. It had 3,000+ users in under a day.
  - The article does not say whether the code is open source.
  — [VnExpress International](https://e.vnexpress.net/news/tech/vietnam-innovation/it-engineers-develop-real-time-rescue-map-for-flood-hit-regions-in-4-hours-4949301.html). Searching GitHub for "thongtincuuho" returned no repo (GitHub search, 2026-12-09).
- **Other Vietnamese repos:**
  - HIT-OS/SOS-CONNECT: 6 stars, [GPL] GPL-3.0, 2024 — [repo](https://github.com/HIT-OS/SOS-CONNECT)
  - NguyenKhacDanh/HeThongCuuHo_OpenSource: 0 stars, MIT, ASP.NET Core + GIS, Nov 2025 — [repo](https://github.com/NguyenKhacDanh/HeThongCuuHo_OpenSource)
  - Binhnguyen041280/FLOODGUARD-VIETNAM: 1 star, no licence — [repo](https://github.com/Binhnguyen041280/FLOODGUARD-VIETNAM)
- **LLM/agent disaster repos (all small):**
  - 0xhaz/ReliefNet: 0 stars, no licence, last commit 2026-03. Five agents with a coordinator and a fallback chain, 3 commits — [repo](https://github.com/0xhaz/ReliefNet)
  - MHKhan50/climate-disaster-response-agents: 0 stars, "human review of every" output — [repo](https://github.com/MHKhan50/climate-disaster-response-agents)
  - mvnsneha/SwiftAid: 6 stars, RL prioritisation — [repo](https://github.com/mvnsneha/SwiftAid)
  - yijie-04/OpenSOS: 7 stars, 2023 — [repo](https://github.com/yijie-04/OpenSOS-Emergency-Response-AI-Agent)
  - RAPTOR-AI multimodal disaster RAG (arXiv 2602.00030): code at tk-yasuno/multimodal-raptor-colvbert-blip, 1 star, no licence — [repo](https://github.com/tk-yasuno/multimodal-raptor-colvbert-blip), [arXiv](https://arxiv.org/html/2602.00030v1)
- **Awesome lists:** DisasterTechCrew/awesome-disastertech has 51 stars but its last commit was 2022-05-16 (stale). I found no "awesome-crisis-informatics" repo — [repo](https://github.com/DisasterTechCrew/awesome-disastertech)
- **Official warning:** On 1 Dec 2025 Vietnam's Ministry of Science and Technology warned that self-made rescue maps built on unverified data can misdirect rescuers — [Nông nghiệp & Môi trường](https://nongnghiepmoitruong.vn/sai-lech-tu-ban-do-cuu-ho-tu-phat-co-the-gay-nguy-hiem-d787554.html) (search summary)

### Inferences
- Reuse ideas, not code:
  - Take Cuuhomientrung's verification states (reported → called/verified → assigned → rescued/closed, plus the "already rescued, stop sharing" flag) as the backbone of the case model.
  - Take Ushahidi's "post → survey/category → geolocate → publish" pipeline and its multi-channel intake design.
  - Cite both as prior art in the pitch, and explain that the AI agents automate the volunteer phone-verification bottleneck.
- Do not copy AGPL or GPL code (Ushahidi, Field-TM, Kobo, CogniCity, AIDR) into a product you intend to license commercially. The AGPL network clause would force you to open-source the whole service. Reading the code for architecture is fine.
- The official warning about unverified maps is a strong argument for a design with verification, deduplication and a human in the loop.
- No credible open-source multi-agent crisis system exists. That is good for novelty, but it means the team writes the orchestration itself.

### Gaps
- I found no public code for thongtincuuho.org or for the 2024 Typhoon Yagi rescue maps.
- Sahana Eden's README did not render through the API, so its current tech stack is not described here.
- Ushahidi's backend language and version were not verified.

## 3. Datasets (crisis NLP, disaster imagery, Vietnamese)

### Takeaway
The standard crisis-informatics corpora are all [NC] CC BY-NC-SA 4.0: CrisisMMD, HumAID, CrisisBench and MEDIC. They are fine for evaluation, few-shot examples and contest demos, but not for training a commercial model without permission. FloodNet (CDLA-Permissive) is the clearly commercial-friendly imagery set. There is no sizeable human-labelled Vietnamese disaster or rescue-request corpus. The only things found are a small machine-labelled HF set of Facebook "cầu cứu" comments (licence "other"), 100 Typhoon Molave tweets, and ViLexNorm (normalisation, [NC]). The team should build its own Vietnamese evaluation set.

### Cited Findings
- **HumAID:** about 77k labelled tweets from 19 disasters — [arXiv 2504.00046](https://arxiv.org/pdf/2504.00046) (search summary). The HF copy `QCRI/HumAID-all` is [NC] CC BY-NC-SA 4.0, English, 10K–100K rows — [HF](https://huggingface.co/datasets/QCRI/HumAID-all)
- **CrisisMMD (tweet text + image):** HF `QCRI/CrisisMMD` is [NC] CC BY-NC-SA 4.0. Its humanitarian labels are affected_individuals, infrastructure_and_utility_damage, injured_or_dead_people, missing_or_found_people, not_humanitarian, other_relevant_information, and rescue_volunteering_or_donation_effort — [HF](https://huggingface.co/datasets/QCRI/CrisisMMD)
- **CrisisBench:**
  - Consolidates CrisisLex26/6, CrisisNLP, SWDM2013, ISCRAM13, DRD, DSM, CrisisMMD and AIDR data, with mapped labels and duplicates removed.
  - There is a multilingual subset on HF. Licence: [NC] CC BY-NC-SA 4.0.
  — [GitHub README](https://github.com/firojalam/crisis_datasets_benchmarks), [HF](https://huggingface.co/datasets/QCRI/CrisisBench-all-lang)
- **MEDIC:** 71,198 disaster images for multi-task learning, drawn from CrisisMMD, AIDR and DMD. [NC] CC BY-NC-SA 4.0 — [README](https://github.com/firojalam/medic)
- **FloodNet:**
  - 2,343 UAV images of Hurricane Harvey, split 60/20/20, with 10 segmentation classes including building-flooded and road-flooded.
  - Licence: Community Data License Agreement – Permissive 1.0 (commercial-friendly).
  - There are HF mirrors (torchgeo/floodnet and others).
  — [FloodNet README](https://github.com/BinaLab/FloodNet-Supervised_v1.0), [torchgeo/floodnet](https://huggingface.co/datasets/torchgeo/floodnet)
- **xBD:** more than 45,000 km² of polygon-labelled pre- and post-disaster satellite imagery with building-damage labels. The baseline code is under a BSD-3-style licence — [xView2_baseline README](https://github.com/DIUx-xView/xView2_baseline). The dataset licence itself was not verified (see Gaps).
- **Sen1Floods11:**
  - 4,831 chips of 512×512 px covering 120,406 km². Sentinel-1/2 imagery at 10 m resolution. v1.1 is in the GCS bucket `sen1floods11`.
  — [CVPRW 2020 paper](https://openaccess.thecvf.com/content_CVPRW_2020/papers/w11/Bonafilia_Sen1Floods11_A_Georeferenced_Dataset_to_Train_and_Test_Deep_Learning_CVPRW_2020_paper.pdf), [README](https://github.com/cloudtostreet/Sen1Floods11)
  - Licence: an HF mirror tags it CC-BY-4.0, but the official licence was not confirmed — (search summary)
- **Newer HF sets:**
  - `Kingdrone-Junjue/DisasterM3`: a gated disaster VLM benchmark, Oct 2025.
  - `ai-for-good-lab/ai4g-flood-dataset`: 38k downloads.
  - `uav-disaster-dataset/disasterview`: May 2026.
  - Licences of these three were not checked — [HF dataset search](https://huggingface.co/datasets?search=disaster)
- **Vietnamese crisis text:**
  - `dat201204/vietnamese-caucu-comments`: Vietnamese Facebook comments from one natural-disaster thread, machine-labelled as `cau_cuu` (rescue request) or `khong_phai_cau_cuu` (not a rescue request). 1K–10K rows, licence "other". The card calls it a weakly supervised "bootstrap dataset" and recommends human review — [HF](https://huggingface.co/datasets/dat201204/vietnamese-caucu-comments)
  - "Typhoon Molave in Viet Nam 2020 Tweets": 100 tweets on Mendeley Data — [Mendeley](https://data.mendeley.com/datasets/t6r2fj8mgr/2)
- **Vietnamese normalisation corpus:** ViLexNorm has 10,467 human-annotated pairs of Facebook and TikTok comments, [NC] CC BY-NC-SA 4.0, EACL 2024 — [ACL Anthology](https://aclanthology.org/2024.eacl-long.85), [GitHub](https://github.com/ngxtnhi/ViLexNorm) (21 stars)
- **Vietnamese ASR evaluation set:** `VietAudio-team/Vietnamese-asr-leaderboard` pools 9 public sets (vivos, common_voice, vivoice, vimd, lsvsc, vlsp, fosd, gigaspeech2, bud500): about 157,755 rows and 211 h. A Space hosts the leaderboard — [HF dataset card](https://huggingface.co/datasets/VietAudio-team/Vietnamese-asr-leaderboard), [Space](https://huggingface.co/spaces/VietAudio-team/Vietnamese-ASR-Leaderboard)
- **Vietnamese LLM benchmark:** the VMLU repo (ZaloAI-JAIST) has 84 stars, MIT, and its last commit was in 2024. Its public leaderboard snapshot dates from early 2024 — [repo](https://github.com/ZaloAI-Jaist/VMLU), (search summary). VN-MTEB covers Vietnamese embeddings: 41 datasets, 6 tasks, 18 models, EACL 2026 Findings — [arXiv 2507.21500](https://arxiv.org/abs/2507.21500)
- **TREC CrisisFACTS:** the utilities repo has 4 stars, MIT — [crisisfacts/utilities](https://github.com/crisisfacts/utilities)

### Inferences
- **MVP evaluation set:**
  - Take the CrisisMMD/HumAID label taxonomy and translate it into Vietnamese. Add Vietnam-specific fields: số người, người già/trẻ em/bệnh nhân, mực nước, tầng nhà, địa chỉ cũ/mới, số điện thoại.
  - Generate 300–500 synthetic Vietnamese requests with an LLM. Include no-diacritics text, teencode, and mixed old (63-province) and new (34-province) address names.
  - Hand-label them, and add 100 real comments from `vietnamese-caucu-comments` after human relabelling.
  - Use the set for regression tests (promptfoo) and for the precision/recall slide.
- **Research-only data:** keep the [NC] datasets for evaluation and few-shot prompts only. For production, collect consented data from the system's own intake channels (Zalo OA, hotline, web form) and log operator corrections as labels.
- **Imagery:** FloodNet (permissive) can fine-tune or evaluate a flooded-road/building classifier. MEDIC and xBD can be cited as research benchmarks.

### Gaps
- crisisnlp.qcri.org did not resolve (DNS failure), so I did not re-verify official sizes for CrisisMMD, CrisisBench or HumAID.
- I did not verify sizes or licences for CrisisLexT26 or TREC-IS (crisislex.org and trecis.org were not fetched).
- I did not confirm the official licences of xBD and Sen1Floods11.
- I found no human-labelled Vietnamese disaster corpus.

## 4. Vietnamese language stack (ASR, encoders, embeddings, LLMs, normalisation, NER, addresses)

### Takeaway
**ASR:** the commercially safe choices are Whisper-family models (faster-whisper + large-v3-turbo, MIT), PhoWhisper (BSD-3), gipformer-68M (MIT, ONNX, built for Vietnamese) and Qwen3-ASR (Apache, Vietnamese supported, streaming). Several of the strongest Vietnamese-specialised ASR weights are [NC]: ChunkFormer, hynt Zipformer, VietNote weights and the wav2vec2-vi 250h model.

**Encoders:** phobert-base-v2 is [AGPL]. Use phobert-base or phobert-large (MIT) instead.

**Embeddings:** bge-m3 (MIT) or its Vietnamese fine-tune AITeamVN/Vietnamese_Embedding (Apache).

**LLMs:** dedicated Vietnamese LLMs (Vistral, SeaLLMs-v3, Sailor2, PhoGPT) are from 2024 to early 2025 and have been overtaken by Apache-licensed Qwen3.5/3.8/4 and Gemma 4.

**Administrative units:** two MIT projects already implement the July-2025 34-province reform. thanglequoc/vietnamese-provinces-database provides the SQL database plus GIS, and `vietnamadminunits` provides parsing and 63→34 conversion.

### Cited Findings

**Speech-to-text**
- **PhoWhisper:**
  - Repo: 276 stars, BSD-3, last commit 2024-11. HF `vinai/PhoWhisper-large`: BSD-3, about 13k downloads.
  - Trained on 844 h. WER for the large model: Common Voice 8.14, VIVOS 4.67, VLSP Task-1 13.75.
  — [repo](https://github.com/VinAIResearch/PhoWhisper), [HF](https://huggingface.co/vinai/PhoWhisper-large), [arXiv 2406.02555](https://arxiv.org/pdf/2406.02555)
- **Whisper runtimes:**
  - faster-whisper: 27.4k stars, MIT, v1.2.1 (2025-10-31).
  - whisper.cpp: 56.1k stars, MIT, v1.9.6.
  - WhisperX: 26.6k stars, BSD-2.
  - `openai/whisper-large-v3-turbo`: MIT, 4.4M downloads.
  - `erax-ai/EraX-WoW-Turbo-V1.1`: a Vietnamese fine-tune of turbo, MIT, Mar 2025.
  - speaches (an OpenAI-compatible faster-whisper server): 3.8k stars, MIT, last commit 2026-04.
  — [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [whisper.cpp](https://github.com/ggml-org/whisper.cpp), [whisperX](https://github.com/m-bain/whisperX), [turbo](https://huggingface.co/openai/whisper-large-v3-turbo), [EraX](https://huggingface.co/erax-ai/EraX-WoW-Turbo-V1.1), [speaches](https://github.com/speaches-ai/speaches)
- **gipformer:**
  - Repo: 161 stars, MIT badge, last commit 2026-09-17. HF `g-group-ai-lab/gipformer-68M-rnnt`: MIT, created 2026-03.
  - The README claims the best WER on technology, finance, education, public-administration and medical test sets. Inference is ONNX with an int8 option, on CPU, GPU or mobile.
  — [repo](https://github.com/ggroup-ai-lab/gipformer), [HF](https://huggingface.co/g-group-ai-lab/gipformer-68M-rnnt)
- **Qwen3-ASR:**
  - 1.7B and 0.6B models, Apache-2.0. Vietnamese is in the 30-language list. A unified streaming/offline mode exists, but streaming only works through vLLM.
  - The card reports no per-language Vietnamese WER.
  - Repo: 4.0k stars.
  — [HF card](https://huggingface.co/Qwen/Qwen3-ASR-1.7B), [repo](https://github.com/QwenLM/Qwen3-ASR)
- **Other models with a Vietnamese tag:**
  - `nvidia/parakeet-ctc-0.6b-Vietnamese` (Jan 2026) uses the NVIDIA Open Model License [custom]. It is gated behind a licence acknowledgment, and the card lists "Commercial" use — [HF](https://huggingface.co/nvidia/parakeet-ctc-0.6b-Vietnamese)
  - `microsoft/VibeVoice-ASR`: MIT, 8.7B parameters — [HF](https://huggingface.co/microsoft/VibeVoice-ASR)
  - `CohereLabs/cohere-transcribe-03-2026`: Apache-2.0, gated — [HF](https://huggingface.co/CohereLabs/cohere-transcribe-03-2026)
- **Non-commercial Vietnamese ASR weights [NC]:**
  - `khanhld/chunkformer-ctc-large-vie`: CC BY-NC 4.0, 110M parameters. Its reported average WER of 8.31 beats PhoWhisper-large's 8.85 on CV, VIVOS and VLSP. The code repo is CC-BY-4.0.
  - `hynt/Zipformer-30M-RNNT-6000h`: CC BY-NC-ND 4.0.
  - `hynt/MOSS-Transcribe-Diarize-Vietnamese-6000h`: CC BY-NC-SA (Nov 2026).
  - VietNote ASR: code is Apache-2.0 but the weights are CC BY-NC-SA 4.0. It is a 78M streaming Zipformer that handles Vietnamese–English code-switching. Its README admits the larger offline hynt model is more accurate on pure Vietnamese.
  - `nguyenvulebinh/wav2vec2-base-vietnamese-250h`: CC BY-NC 4.0.
  — [chunkformer HF](https://huggingface.co/khanhld/chunkformer-large-vie), [hynt](https://huggingface.co/hynt/Zipformer-30M-RNNT-6000h), [VietNote](https://github.com/kaisye/vietnote-asr), [wav2vec2-vi](https://huggingface.co/nguyenvulebinh/wav2vec2-base-vietnamese-250h)
- **VietASR (arXiv 2505.21527):** a 68M Zipformer trained on 50 h of labelled data plus large-scale pretraining. The paper claims it beats Whisper large-v3 and commercial systems. I did not confirm that the code was released — [arXiv](https://arxiv.org/pdf/2505.21527)
- **Supporting tools:** sherpa-onnx (16.5k stars, Apache, v2.0.4) runs Zipformer and transducer models offline on CPU or mobile. pyannote-audio (10.9k stars, MIT, 4.2.0) does diarisation — [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx), [pyannote-audio](https://github.com/pyannote/pyannote-audio)

**Encoders, NLP toolkits and normalisation**
- **PhoBERT licences:** phobert-base-v2 is [AGPL] GNU AGPL v3 (`LICENSE_for_PhoBERT_v2`). phobert-base and phobert-large are MIT — [PhoBERT README](https://github.com/VinAIResearch/PhoBERT). The HF card for phobert-base-v2 shows agpl-3.0 and auto-gating; the card was modified 2026-08-03 — [HF](https://huggingface.co/vinai/phobert-base-v2)
- **BamiBERT** (Qualcomm AI Research, Jul 2026):
  - Trained on 129 GB of text, 2,048-token context, needs no word segmentation. The PhoBERT README reports it best on 11 of 15 metrics across 8 Vietnamese benchmarks.
  - Licence: HF metadata says bsd-3-clause-clear plus a "qualcomm-responsible-ai-license" [custom].
  — [PhoBERT README](https://github.com/VinAIResearch/PhoBERT), [HF](https://huggingface.co/Qualcomm-AI-Research/BamiBERT)
- **ViSoBERT** (`uitnlp/visobert`, a social-media encoder): the HF card has no licence field, so its licence is unclear — [HF](https://huggingface.co/uitnlp/visobert)
- **NLP toolkits:**
  - underthesea: 1.8k stars, Apache-2.0, v9.5.0 (May 2026).
  - VnCoreNLP: [GPL] GPL-3.0, last commit 2023.
  - pyvi: MIT, 2024.
  - PhoNLP: BSD-3, 2024.
  - BARTpho: MIT.
  — [underthesea](https://github.com/undertheseanlp/underthesea), [VnCoreNLP LICENSE](https://github.com/vncorenlp/VnCoreNLP), [pyvi](https://github.com/trungtv/pyvi), [PhoNLP](https://github.com/VinAIResearch/PhoNLP), [BARTpho](https://github.com/VinAIResearch/BARTpho)
- **NER:** `NlpHUST/ner-vietnamese-electra-base` (no licence field) — [HF](https://huggingface.co/NlpHUST/ner-vietnamese-electra-base). Community PhoBERT NER repos, such as Avi197/Phobert-Named-Entity-Reconigtion (21 stars), carry no licence — [GitHub search](https://github.com/Avi197/Phobert-Named-Entity-Reconigtion)
- **Diacritics and spelling:**
  - `bmd1905/vietnamese-correction`: Apache, 420M parameters.
  - `peterhung/vietnamese-accent-marker-xlm-roberta`: Apache.
  - dmoreq/vndiacritics: MIT, bigram Viterbi, claims 96% accuracy at 2.2k sentences/s (0 stars, Oct 2026).
  - iotayo/aivivn-tone: MIT, 2019.
  — [vietnamese-correction](https://huggingface.co/bmd1905/vietnamese-correction), [accent-marker](https://huggingface.co/peterhung/vietnamese-accent-marker-xlm-roberta), [vndiacritics](https://github.com/dmoreq/vndiacritics), [aivivn-tone](https://github.com/iotayo/aivivn-tone)
- **Teencode and social-media normalisation:** ViLexNorm ([NC], see §3). ViSoLex is an open-source Vietnamese social-media lexical normalisation system — [arXiv 2501.07020](https://arxiv.org/html/2501.07020v1). `behitek/vietnam-sensitive-words` (a teencode word list) is archived — [repo](https://github.com/behitek/vietnam-sensitive-words)

**Embeddings and rerankers**
- **bge-m3 and fine-tunes:**
  - `BAAI/bge-m3`: MIT, 37.7M downloads.
  - `AITeamVN/Vietnamese_Embedding`: Apache, a bge-m3 fine-tune trained on about 300k Vietnamese triplets. There is also a `_v2`.
  - `AITeamVN/Vietnamese_Reranker`: Apache, based on bge-reranker-v2-m3.
  — [bge-m3](https://huggingface.co/BAAI/bge-m3), [Vietnamese_Embedding](https://huggingface.co/AITeamVN/Vietnamese_Embedding), [Reranker](https://huggingface.co/AITeamVN/Vietnamese_Reranker)
- **Other Vietnamese embedding models:**
  - `halong_embedding` now lives at `contextboxai/halong_embedding` (`hiieu/…` redirects): Apache, base multilingual-e5-base.
  - `dangvantuan/vietnamese-embedding`: Apache.
  - `bkai-foundation-models/vietnamese-bi-encoder`: Apache, 486k downloads.
  — [halong](https://huggingface.co/contextboxai/halong_embedding), [dangvantuan](https://huggingface.co/dangvantuan/vietnamese-embedding), [bkai](https://huggingface.co/bkai-foundation-models/vietnamese-bi-encoder)
- **General multilingual embeddings:** `Qwen/Qwen3-Embedding-0.6B` (Apache, 4.9M downloads). `google/embeddinggemma-300m` is under the [custom] Gemma licence — [Qwen3-Embedding](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B), [embeddinggemma](https://huggingface.co/google/embeddinggemma-300m)
- **Benchmark:** dangvansam/vietnamese-embedding-benchmark compares 19 models on VN-MTEB retrieval (3 stars) — [repo](https://github.com/dangvansam/vietnamese-embedding-benchmark)

**LLMs**
- **Vietnamese-specific LLMs, all 2024 to early 2025:**
  - `Viet-Mistral/Vistral-7B-Chat`: AFL-3.0, gated, Feb 2024.
  - `SeaLLMs/SeaLLMs-v3-7B-Chat`: licence "other" [custom], Jul 2024.
  - `sail/Sailor2-8B-Chat` and `-20B-Chat`: Apache, Dec 2024 and Feb 2025.
  - `vinai/PhoGPT-4B-Chat`: BSD-3, 2024.
  - `arcee-ai/Arcee-VyLinh`: Apache, 3B, Qwen2.5 base.
  - `vilm/vinallama-7b-chat`: Llama 2 licence.
  — [Vistral](https://huggingface.co/Viet-Mistral/Vistral-7B-Chat), [SeaLLMs-v3](https://huggingface.co/SeaLLMs/SeaLLMs-v3-7B-Chat), [Sailor2](https://huggingface.co/sail/Sailor2-8B-Chat), [PhoGPT](https://huggingface.co/vinai/PhoGPT-4B-Chat), [VyLinh](https://huggingface.co/arcee-ai/Arcee-VyLinh)
- **Current general open models:**
  - Qwen3.5 (Feb 2026): 0.8B, 2B, 4B, 9B, 27B, 35B-A3B, 122B-A10B and 397B-A17B. All Apache-2.0, all image-text-to-text.
  - Qwen3.8-27B (Aug 2026): Apache-2.0.
  - Qwen3.8-Flash-Next: about 180B parameters, under the "qwen-community-1.0" licence [custom].
  - Qwen4-35B-A3B (3 Dec 2026): Apache-2.0, 35B total and 3B active, vision encoder, 1,048,576-token context. Thinking is on by default with effort levels. Recommended serving: SGLang or vLLM; local: llama.cpp or Ollama. The card does not mention Vietnamese.
  — [HF Qwen org](https://huggingface.co/Qwen), [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B), [Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B), [Qwen3.8-27B](https://huggingface.co/Qwen/Qwen3.8-27B)
- **Community project:** VietnamAIHub/Vietnamese_LLMs (285 stars, Apache) is an instruction-data and training community project — [repo](https://github.com/VietnamAIHub/Vietnamese_LLMs)

**Administrative units, addresses and geocoding data**
- **thanglequoc/vietnamese-provinces-database:**
  - 1.9k stars, MIT, v5.2.0 (2026-09-21).
  - Provides SQL and non-SQL data for all 34 provinces and their wards, plus a GIS dataset (GeoJSON, ElasticSearch, MongoDB).
  - Its changelog cites Decision 19/2025/QĐ-TTg (issued 30/06/2025, effective 01/07/2025).
  — [README](https://github.com/thanglequoc/vietnamese-provinces-database)
- **tranngocminhhieu/vietnamadminunits:**
  - 48 stars, MIT. Includes the 63-province and 34-province datasets, a 63→34 mapping, `parse_address()` and `convert_address()`. Published on PyPI.
  - A FastAPI wrapper exists: DucThuan1999/vietnamadminunits-api, 0 stars.
  — [README](https://github.com/tranngocminhhieu/vietnamadminunits), [PyPI](https://pypi.org/project/vietnamadminunits/0.6.0/), [API wrapper](https://github.com/DucThuan1999/vietnamadminunits-api)
- **Other admin-unit data:**
  - daohoangson/dvhcvn: [GPL] GPL-3.0, 342 stars, last release Feb 2025 (pre-merger).
  - madnh/hanhchinhvn: 401 stars, no licence, stale since 2023.
  — [dvhcvn](https://github.com/daohoangson/dvhcvn), [hanhchinhvn](https://github.com/madnh/hanhchinhvn)
- **Address parsers:**
  - libpostal: 4.9k stars, MIT. Last release 2018, though commits continue into 2025.
  - Dec1mo/Vietnamese-Address-Parser: rule-based, 5 stars.
  — [libpostal](https://github.com/openvenues/libpostal), [parser](https://github.com/Dec1mo/Vietnamese-Address-Parser)

### Inferences
- **ASR, MVP:** use faster-whisper with `large-v3-turbo` (int8 on CPU or fp16 on GPU), or PhoWhisper-medium. Pass the transcript to the LLM for punctuation, diacritics and field extraction.
- **ASR, production:**
  - Benchmark gipformer-68M (MIT, tiny, ONNX), Qwen3-ASR-0.6B (Apache, streaming) and PhoWhisper-large.
  - Use the VietAudio set plus 50–100 of your own noisy phone recordings with rain, generator noise and central or southern accents.
  - Keep NC models (ChunkFormer, hynt) out of the product unless you obtain a licence.
- **Classification and NER:** for the MVP, use the LLM zero-shot with a JSON schema. Later, fine-tune MIT phobert-base or phobert-large, or put a linear head on bge-m3 embeddings, using your own labels. Avoid phobert-base-v2 because it is AGPL.
- **Addresses:**
  1. The LLM extracts the address span.
  2. `vietnamadminunits.parse_address()` normalises it to the 34-province, ward-level schema, keeping the old name as well.
  3. Geocode with self-hosted Photon or Nominatim on OSM, falling back to a commercial geocoder (covered by another researcher).
  4. Snap the result to a ward polygon from the thanglequoc GIS data.
  Citizens will keep using the old 63-province and district names for years, so both must be stored.
- **LLM choice:** a Vietnamese-specific LLM no longer earns its keep. Use a hosted frontier model for reasoning, and Qwen3.5-4B/9B or Gemma 4 locally for offline or privacy fallback. Validate Vietnamese quality on your own evaluation set, because no current VMLU leaderboard covers these models.

### Gaps
- The VietAudio leaderboard Space did not render, so I have no head-to-head Vietnamese WER table for gipformer, Qwen3-ASR, parakeet-vi and PhoWhisper.
- I did not retrieve VN-MTEB scores for halong or AITeamVN.
- ViSoBERT's licence is unclear, and the terms of BamiBERT's custom licence were not read.
- I found no public evaluation of Qwen4, Qwen3.8 or Gemma 4 on Vietnamese.

## 5. Multimodal models usable locally (VLMs, flood/damage classifiers, 16 GB laptop)

### Takeaway
Gemma 4 (Apache-2.0, released Mar–Jun 2026) is the best single local model for a 16 GB laptop:
- E2B, E4B and 12B accept text, image and audio (clips of 30 s or less) and process video as frames.
- It supports native function calling.
- Ollama ships it at 6.6–9.5 GB (e4b) or 7.7–8 GB (12b).

Qwen3.5-4B/9B and Qwen3-VL-4B/8B (Apache) are the vision alternatives. Qwen4-35B-A3B needs a workstation or server. The Vietnamese-tuned VLM Vintern is [NC]. Purpose-built flood and damage classifiers on HF are tiny community uploads, so a VLM zero-shot plus your own small labelled set is better.

### Cited Findings
- **Gemma 4 family** (from the model card):
  - Sizes: E2B, E4B, 12B, 26B-A4B (MoE) and 31B dense.
  - Text and image input on every size. Audio input on E2B, E4B and 12B only (30 s clips). Video as up to 60 s at 1 fps.
  - Context: 128K for E2B/E4B, 256K for the others.
  - Pretrained on 140+ languages, with 35+ supported out of the box. The card does not mention Vietnamese.
  - Apache-2.0, native function calling.
  — [HF gemma-4-E4B-it](https://huggingface.co/google/gemma-4-E4B-it)
- **Gemma 4 quantised release:** QAT q4_0 GGUF versions came out in June 2026. `gemma-4-12B-it-qat-q4_0-gguf` has 1.25M downloads — [HF](https://huggingface.co/google/gemma-4-12B-it-qat-q4_0-gguf)
- **Gemma 4 on Ollama:**
  - Download sizes: e2b 4.6–7.5 GB, e4b 6.6–9.5 GB, 12b 7.7–8.0 GB, 26b 16–19 GB, 31b 19–20 GB.
  - Vision on all tags; tools and thinking supported.
  - The tag table lists only text and image input, so audio support in Ollama is unclear.
  — [ollama.com/library/gemma4](https://ollama.com/library/gemma4)
- **Ollama:** 189.7k stars, MIT, v0.40.21 (2026-12-04). Library pages for `qwen3.5`, `qwen4`, `qwen3-vl` and `gemma3n` exist (HTTP 200 on 2026-12-09) — [ollama](https://github.com/ollama/ollama)
- **Qwen VLMs:**
  - Qwen3-VL-2B/4B/8B-Instruct: Apache-2.0, Oct 2025. The 8B has 3.5M downloads. Repo: 20.3k stars.
  - Qwen3.5-2B/4B/9B: Apache-2.0, image-text-to-text, Feb 2026.
  — [Qwen3-VL-8B](https://huggingface.co/Qwen/Qwen3-VL-8B-Instruct), [Qwen3-VL repo](https://github.com/QwenLM/Qwen3-VL), [Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B)
- **Other VLMs:**
  - InternVL3.5-8B: Apache, Aug 2025. Repo: 10.2k stars, MIT — [HF](https://huggingface.co/OpenGVLab/InternVL3_5-8B), [repo](https://github.com/OpenGVLab/InternVL)
  - Gemma 3n E4B: Gemma licence, superseded by Gemma 4 — [HF](https://huggingface.co/google/gemma-3n-E4B-it)
  - `5CD-AI/Vintern-1B-v3_5` (Vietnamese VLM on an InternVL2.5-1B base): [NC] CC BY-NC 4.0 — [HF](https://huggingface.co/5CD-AI/Vintern-1B-v3_5)
  - `Qwen/Qwen-Drive-1.0-4B` (a driving-domain VLM): Apache, Aug 2026, not evaluated — [HF](https://huggingface.co/Qwen/Qwen-Drive-1.0-4B)
- **Serving engines:**
  - llama.cpp: 138.4k stars, MIT, v1.1.1.
  - vLLM: 98.6k stars, Apache, v0.35.0 (2026-12-08).
  - SGLang: 39.6k stars, Apache, v1.0.0.
  — [llama.cpp](https://github.com/ggml-org/llama.cpp), [vLLM](https://github.com/vllm-project/vllm), [SGLang](https://github.com/sgl-project/sglang)
- **Flood and disaster classifiers on HF (top results by likes):**
  - `ibm-granite/granite-geospatial-uki-flooddetection` (satellite segmentation, 22 likes)
  - `prithivMLmods/Flood-Image-Detection` (4 likes)
  - `AventIQ-AI/Bert-Disaster-SOS-Message-Classifier` (2 likes)
  - Several English disaster-tweet DistilBERT models
  — [HF search "flood"](https://huggingface.co/models?search=flood), [HF search "disaster"](https://huggingface.co/models?search=disaster)
- **Detection and vision tooling:**
  - Ultralytics YOLO: 64.1k stars, [AGPL] AGPL-3.0 (a commercial licence is needed for closed products).
  - roboflow/supervision: 52.0k stars, MIT.
  — [ultralytics](https://github.com/ultralytics/ultralytics), [supervision](https://github.com/roboflow/supervision)
- **Deduplication helpers:**
  - idealo/imagededup: 5.7k stars, Apache, perceptual hashing and CNN.
  - ekzhu/datasketch: 3.0k stars, MIT, MinHash/LSH, v2.0.0.
  - RapidFuzz: 4.2k stars, MIT.
  - sentence-transformers: 19.4k stars, Apache, v6.3.0. Now `huggingface/sentence-transformers`.
  — [imagededup](https://github.com/idealo/imagededup), [datasketch](https://github.com/ekzhu/datasketch), [RapidFuzz](https://github.com/rapidfuzz/RapidFuzz), [sentence-transformers](https://github.com/huggingface/sentence-transformers)

### Inferences
- **MVP:**
  - Run `ollama pull gemma4:e4b`, or `gemma4:e2b` if RAM is tight, for the image pipeline: describe the image → JSON with water level, people visible, roof or boat, damage, and whether the image is a likely repost. Short voice notes can also go here if Ollama audio works; otherwise use faster-whisper.
  - Keep heavy reasoning on a hosted LLM.
  - Deduplicate images with an imagededup pHash and a time window. Deduplicate text with bge-m3 cosine similarity plus MinHash, bounded by distance under N metres and time under T hours.
- **Production:**
  - Serve Gemma-4-12B or Qwen3.5-9B with vLLM on a single 24 GB GPU (inference, not measured).
  - Fine-tune a small classifier on FloodNet (permissive) plus your own images.
  - Avoid Ultralytics in a closed product unless licensed; RT-DETR-style Apache detectors are an alternative (not researched here).

### Gaps
- I found no published Vietnamese-context evaluation of Gemma 4 or Qwen3.5 on flood imagery.
- Ollama's audio support for gemma4 is unclear.
- The quality of the small HF flood classifiers was not assessed.

## 6. Geospatial and routing (OSRM, Valhalla, GraphHopper, ORS, VROOM, OR-Tools, PostGIS, H3, MapLibre, PMTiles, OSM in Vietnam)

### Takeaway
**Routing engines:**
- **OSRM** (BSD-2) is the fastest to stand up, but it can only exclude road classes defined at preprocessing time, not arbitrary flood polygons.
- **Valhalla** (MIT) supports `exclude_polygons` at request time. It is the best permissive engine for avoiding flooded roads.
- **GraphHopper** (Apache) can do the same via custom-model `areas`.
- **openrouteservice** has `avoid_polygons`, but it is [GPL] GPL-3.0. That is acceptable when run unmodified as a separate service.

**Vehicle routing:** VROOM (BSD-2) handles job priority 0–100, time windows, multi-dimensional capacity, skills and max_tasks. That maps directly onto boats, teams and medical needs.

**Map stack:** MapLibre GL (BSD-3), deck.gl (MIT), PMTiles (BSD-3) and Martin (Apache) are fully permissive.

**OSM in Vietnam:** coverage is not measured anywhere I could find. HOT Vietnam exports exist on HDX.

### Cited Findings
- **OSRM:** 8.3k stars, BSD-2, v26.11.0 (2026-11-01). The `exclude` parameter takes an "additive list of classes to avoid" (for example `exclude=motorway`), and the classes are defined in the routing profile — [OSRM http.md](https://github.com/Project-OSRM/osrm-backend/blob/master/docs/http.md), [repo](https://github.com/Project-OSRM/osrm-backend)
- **Valhalla:**
  - 6.5k stars, MIT (per COPYING), 3.9.3 (2026-11-17) — [COPYING](https://github.com/valhalla/valhalla/blob/master/COPYING), [repo](https://github.com/valhalla/valhalla)
  - `exclude_polygons` is implemented in the request handling code (`src/loki/worker.cc`, `valhalla/loki/worker.h`) — [GitHub code search](https://github.com/valhalla/valhalla/blob/master/src/loki/worker.cc)
- **GraphHopper:** 6.8k stars, Apache-2.0, 11.1 (2026-09-29). Custom models have an `areas` section that conditions can reference with `in_<id>` to block or penalise roads — [custom-models.md](https://github.com/graphhopper/graphhopper/blob/master/docs/core/custom-models.md)
- **openrouteservice:** 2.0k stars, [GPL] GPL-3.0, v10.1.2 (2026-12-08). `options.avoid_polygons` takes a GeoJSON Polygon or MultiPolygon — [routing-options.md](https://github.com/GIScience/openrouteservice/blob/main/docs/api-reference/endpoints/directions/routing-options.md)
- **VROOM:**
  - 1.9k stars, BSD-2, v1.15.0 (2026-03-12).
  - Jobs and shipments: `priority` as an integer in [0, 100], `time_windows`, `skills`.
  - Vehicles: multi-dimensional `capacity`, `skills`, `max_tasks`, and breaks with time windows.
  - Wrappers: pyvroom (BSD-2, 91 stars) and vroom-express (BSD-2).
  — [VROOM API.md](https://github.com/VROOM-Project/vroom/blob/master/docs/API.md), [pyvroom](https://github.com/VROOM-Project/pyvroom), [vroom-express](https://github.com/VROOM-Project/vroom-express)
- **Google OR-Tools:** 14.5k stars, Apache-2.0, v9.15 (2026-01-12) — [repo](https://github.com/google/or-tools)
- **PostGIS stack:**
  - PostGIS: 2.3k stars, [GPL] GPL-2.0, mirror active.
  - pgRouting: [GPL] GPL-2.0, v4.0.3.
  - osm2pgsql (now osm2pgsql-dev): [GPL] GPL-2.0, 2.3.1.
  — [postgis](https://github.com/postgis/postgis), [pgrouting](https://github.com/pgRouting/pgrouting), [osm2pgsql](https://github.com/osm2pgsql-dev/osm2pgsql)
- **H3:** 6.8k stars, Apache, v4.6.0 (2026-11-18). h3-py: v4.5.1 — [h3](https://github.com/uber/h3), [h3-py](https://github.com/uber/h3-py)
- **Frontend map libraries:**
  - MapLibre GL JS: 12.3k stars, BSD-3 (LICENSE.txt), v6.21.0 (2026-12-04).
  - react-map-gl: 8.5k stars, v8.1.3.
  - deck.gl: 14.9k stars, MIT, v9.4.2.
  — [maplibre-gl-js](https://github.com/maplibre/maplibre-gl-js), [react-map-gl](https://github.com/visgl/react-map-gl), [deck.gl](https://github.com/visgl/deck.gl)
- **Tiles and offline basemaps:**
  - PMTiles: 3.3k stars. Reference implementations are BSD-3 and the spec is public domain/CC0.
  - protomaps/basemaps: code BSD-3; OSM data is ODbL.
  - planetiler: 2.3k stars, Apache, v0.11.2.
  - tippecanoe: 1.6k stars, BSD-2.
  - tileserver-gl: BSD-2, v5.7.0.
  - Martin (PostGIS, MBTiles and PMTiles tile server): 4.1k stars, Apache, v2.1.0 (2026-12-07).
  - OpenMapTiles schema: BSD-3-style code with separate design terms.
  — [PMTiles LICENSE](https://github.com/protomaps/PMTiles/blob/main/LICENSE), [basemaps](https://github.com/protomaps/basemaps), [planetiler](https://github.com/onthegomap/planetiler), [tippecanoe](https://github.com/felt/tippecanoe), [tileserver-gl](https://github.com/maptiler/tileserver-gl), [martin](https://github.com/maplibre/martin), [openmaptiles](https://github.com/openmaptiles/openmaptiles)
- **Geocoders:**
  - Nominatim: 4.6k stars, [GPL] GPL-3.0, v5.3.3.
  - Photon: 3.3k stars, Apache, 1.3.0 (2026-08).
  - Pelias: 3.6k stars, MIT, last commit 2026-07.
  - Overpass API: [AGPL], last commit 2024.
  — [Nominatim](https://github.com/osm-search/Nominatim), [Photon](https://github.com/komoot/photon), [Pelias](https://github.com/pelias/pelias), [Overpass](https://github.com/drolbr/Overpass-API)
- **OSM in Vietnam** (all from search summaries):
  - No Vietnam-specific completeness figure was found. The global OSM road network is estimated at about 83% complete.
  - HOT Vietnam data is exported to HDX (Jan 2026 export).
  - An HDX dataset classifies Vietnamese roads as paved or unpaved using OSM plus AI, up to Nov 2024.
  - OSM Vietnam forum threads discuss commune mapping and the 2026 administrative reorganisation.
  - A mapper's diary notes that small houses are poorly mapped.
  — [OSM Wiki: Global OSM Road Network Coverage](https://wiki.openstreetmap.org/wiki/Global_OSM_Road_Network_Coverage), [OSM Wiki Vietnam](https://wiki.openstreetmap.org/wiki/Vietnam), [OSM community tag vietnam](https://community.openstreetmap.org/tag/vietnam), [HDX road surface (BTAA catalog)](https://geo.btaa.org/catalog/0ac45b1b-c9cb-43e9-a3fa-03e5ab7c61a4)
- **Vietmap open-source footprint:** small. `vietmap-company/vietmap_flutter_gl` has 5 stars and a non-standard licence — [repo](https://github.com/vietmap-company/vietmap_flutter_gl)

### Inferences
- **MVP (3 days):**
  - Run OSRM in Docker with the Geofabrik Vietnam extract to get travel times from team bases to requests. Feed a duration matrix to VROOM through pyvroom, with priority = triage score (0–100), skills = {boat, medical, heavy truck}, capacity = seats, and time windows for "urgent within 2 h".
  - Show "flooded road" polygons on the map. For routing around them, a simple MVP check is to reject routes intersecting the polygons in PostGIS and re-route via a waypoint.
- **Production:**
  - Switch to Valhalla, one MIT engine that gives routes, isochrones and request-time `exclude_polygons` built from operator-drawn or report-derived flood polygons. Keep VROOM for assignment, or use OR-Tools when you need custom constraints (fairness, re-optimisation with locked assignments).
  - Boats ignore the road graph, so treat them with straight-line or H3-grid costs.
- **Offline map:** cut a Vietnam PMTiles extract from the Protomaps basemap, serve it from the same origin as the PWA, and render it with MapLibre. Overlay requests and teams with deck.gl, and aggregate by H3 cells for heatmaps. This also works in degraded-network command posts.
- **GPL components:** PostGIS, pgRouting, Nominatim and ORS are GPL, but used as unmodified separate services or extensions they do not force your application code open. The AGPL ones, such as Overpass, do if you modify and expose them. This is a general licensing inference, not legal advice.

### Gaps
- I did not re-verify which routing backends VROOM supports (OSRM, ORS, Valhalla) or the exact Valhalla `exclude_polygons` documentation wording; the evidence is the code path above.
- I found no measured OSM road completeness for Vietnam, nor any assessment of post-flood OSM updates.

## 7. Realtime app stack, LLM observability and evaluation, guardrails

### Takeaway
A fully permissive stack is available and current: FastAPI (MIT, 0.166.0), Postgres with PostGIS and pgvector (PostgreSQL licence), SSE through sse-starlette (BSD-3), and Next.js with shadcn dashboard starters (MIT). Licence traps to know:
- **Redis 8:** tri-licensed RSALv2/SSPLv1/AGPLv3. Valkey (BSD-3) or NATS (Apache) avoid this.
- **Arize Phoenix:** [ELv2] Elastic License 2.0.
- **Langfuse:** MIT except its `ee/` folders.

Guardrails: Qwen3Guard (Apache, 119 languages and dialects) is the most practical open safety classifier for Vietnamese. Llama Guard 4 is under a [custom] Llama licence.

### Cited Findings
- **Backend:**
  - FastAPI: 105.4k stars, MIT, 0.166.0 (2026-12-09).
  - `fastapi/full-stack-fastapi-template`: 46.4k stars, MIT. FastAPI, React, SQLModel, PostgreSQL.
  - sse-starlette: 861 stars, BSD-3, v3.7.1 (2026-11-22).
  — [fastapi](https://github.com/fastapi/fastapi), [template](https://github.com/fastapi/full-stack-fastapi-template), [sse-starlette](https://github.com/sysid/sse-starlette)
- **Data stores:**
  - pgvector: 24.0k stars, PostgreSQL licence.
  - Supabase: 116k stars, Apache. Supabase MCP: 3.0k stars, Apache.
  - ElectricSQL (sync), now `neondatabase/electric`: 10.4k stars, Apache.
  — [pgvector LICENSE](https://github.com/pgvector/pgvector/blob/master/LICENSE), [supabase](https://github.com/supabase/supabase), [supabase/mcp](https://github.com/supabase/mcp), [electric](https://github.com/neondatabase/electric)
- **Messaging:**
  - Redis 8 is tri-licensed (contributor's choice of RSALv2, SSPLv1 or AGPLv3) — [Redis LICENSE.txt](https://github.com/redis/redis/blob/unstable/LICENSE.txt)
  - Valkey: 28.1k stars, BSD-3, 9.2.2 (2026-12-09) — [valkey](https://github.com/valkey-io/valkey)
  - NATS server: 21.4k stars, Apache, v2.15.3 — [nats-server](https://github.com/nats-io/nats-server)
- **Dashboard templates:**
  - Kiranism/next-shadcn-dashboard-starter: 7.4k stars, MIT, v2.0.0. Next.js 16, shadcn/ui, Tailwind.
  - satnaing/shadcn-admin: 17.2k stars, MIT. Vite.
  - shadcn/ui: 130k stars, MIT.
  - Serwist (PWA service workers): 1.5k stars, MIT.
  — [next-shadcn-dashboard-starter](https://github.com/Kiranism/next-shadcn-dashboard-starter), [shadcn-admin](https://github.com/satnaing/shadcn-admin), [shadcn/ui](https://github.com/shadcn-ui/ui), [serwist](https://github.com/serwist/serwist)
- **Voice intake frameworks:** pipecat (17.7k stars, BSD-2, v1.18.0) and LiveKit Agents (15.5k stars, Apache, 1.9.1) — [pipecat](https://github.com/pipecat-ai/pipecat), [livekit/agents](https://github.com/livekit/agents)
- **Document ingestion** for official bulletins in sitreps: Docling (71.7k stars, MIT, v2.157.0) and MarkItDown (200.6k stars, MIT) — [docling](https://github.com/docling-project/docling), [markitdown](https://github.com/microsoft/markitdown)
- **Observability:**
  - Langfuse: 38.4k stars, v4.95.0 (2026-12-08). The LICENSE is "Copyright (c) 2023-2026 ClickHouse, Inc.". Content under `ee/` directories is separately licensed and the rest is open — [Langfuse LICENSE](https://github.com/langfuse/langfuse/blob/main/LICENSE)
  - Arize Phoenix: 12.6k stars, [ELv2] Elastic License 2.0 — [Phoenix LICENSE](https://github.com/Arize-ai/phoenix/blob/main/LICENSE)
  - Opik: 23.6k stars, Apache, 2.4.11 — [opik](https://github.com/comet-ml/opik)
  - OpenLLMetry: 7.6k stars, Apache — [openllmetry](https://github.com/traceloop/openllmetry)
  - Logfire SDK: 4.6k stars, MIT — [logfire](https://github.com/pydantic/logfire)
- **Evaluation:**
  - promptfoo: 28.2k stars, MIT, 0.127.0. Covers evals plus red-teaming and pentesting.
  - DeepEval: 20.1k stars, Apache, python-v4.2.4 (Sep 2026).
  — [promptfoo](https://github.com/promptfoo/promptfoo), [deepeval](https://github.com/confident-ai/deepeval)
- **Guardrails:**
  - Guardrails AI: 7.7k stars, Apache, v0.11.0. Last commit 2026-08-26, slowing.
  - NeMo Guardrails, now `NVIDIA-NeMo/Guardrails`: 7.7k stars, Apache-2.0, v0.25.0 (2026-11-19).
  - PurpleLlama (Llama Guard tooling): [custom] Llama 3.2 Community License. `meta-llama/Llama-Guard-4-12B` is gated with licence "other".
  — [guardrails](https://github.com/guardrails-ai/guardrails), [NeMo Guardrails LICENSE](https://github.com/NVIDIA-NeMo/Guardrails), [PurpleLlama](https://github.com/meta-llama/PurpleLlama), [Llama-Guard-4](https://huggingface.co/meta-llama/Llama-Guard-4-12B)
- **Qwen3Guard-Gen:** Apache-2.0 (4B HF card), "supports 119 languages and dialects", classifies both prompts and responses — [HF Qwen3Guard-Gen-4B](https://huggingface.co/Qwen/Qwen3Guard-Gen-4B), [repo](https://github.com/QwenLM/Qwen3Guard)

### Inferences
- **MVP architecture:** one FastAPI service; one Postgres container (postgis image with the pgvector extension, or Supabase local); SSE to the Next.js dashboard; Postgres `LISTEN/NOTIFY` or a simple outbox table instead of a broker. That means fewer moving parts in 3 days.
- **Observability and testing:**
  - Run Langfuse self-hosted via Docker Compose for traces; it is MIT if you avoid the ee features. Show a live trace of one request flowing through the agents; judges like it.
  - Keep promptfoo YAML with about 50 Vietnamese test cases in the repo and run it before every demo.
- **Production:**
  - Add NATS JetStream (or Valkey Streams) for intake fan-out and backpressure.
  - Run Qwen3Guard on public-facing text (prompt injection in citizen messages, abusive content) and a PII redaction step before logs.
  - Use DeepEval or promptfoo in CI.
  - Avoid building on Phoenix if you might resell observability as a hosted service (ELv2).

### Gaps
- I did not test any guardrail model's Vietnamese accuracy.
- Langfuse's exact free/ee feature split was not itemised.

## 8. Developer tooling for AI coding agents (Claude Code plugins/skills, MCP servers, hooks, harness practices, spec-driven development)

### Takeaway
For a 3-day sprint, the highest leverage comes from five things:
1. A tight CLAUDE.md and AGENTS.md covering stack, commands, licence rules and "never commit .env".
2. A handful of official plugins from `anthropics/claude-plugins-official`: context7, playwright, github, serena, pyright-lsp/typescript-lsp, code-review, security-guidance, frontend-design, feature-dev, hookify.
3. Hooks: PostToolUse for format and lint, PreToolUse to protect `.env` and lockfiles.
4. gitleaks as a pre-commit hook.
5. One lightweight spec-driven loop: GitHub Spec Kit or OpenSpec.

Mega-frameworks (SuperClaude, ruflo/claude-flow, BMAD) are popular but add process overhead that 3 days cannot absorb.

### Cited Findings
- **Claude Code:** 158.6k stars, v2.1.340 (2026-12-08), no OSS licence — [anthropics/claude-code](https://github.com/anthropics/claude-code)
- **Official plugin directory** `anthropics/claude-plugins-official` (49.5k stars, Apache-2.0), contents listed via the API on 2026-12-09:
  - `plugins/` includes agent-sdk-dev, claude-md-management, code-review, code-simplifier, commit-commands, feature-dev, frontend-design, hookify, mcp-server-dev, plugin-dev, pr-review-toolkit, pyright-lsp, typescript-lsp, security-guidance, session-report, skill-creator and ralph-loop.
  - `external_plugins/` includes asana, context7, discord, firebase, github, gitlab, linear, playwright, serena, telegram and terraform.
  — [repo](https://github.com/anthropics/claude-plugins-official)
- **`anthropics/skills`** (206k stars, no top-level licence): skills include claude-api, mcp-builder, skill-creator, webapp-testing, frontend-design, web-artifacts-builder, pdf, docx, xlsx, pptx and doc-coauthoring — [repo](https://github.com/anthropics/skills)
- **Hooks:**
  - Example 1: a PostToolUse hook with an `Edit|Write` matcher runs `npx prettier --write` on the edited file.
  - Example 2: a PreToolUse script (`protect-files.sh`, exit code 2) blocks edits to `.env`, `package-lock.json` and `.git/`. The docs add that `permissions.deny` rules such as `Edit(/.env)` and sandboxing are needed because shell commands can bypass the hook.
  - Other events include SessionStart, Notification and FileChanged.
  - The `security-guidance` plugin uses hooks to run a separate model review.
  — [Claude Code hooks guide](https://code.claude.com/docs/en/hooks-guide)
- **Docs and browser MCP servers:**
  - Context7 (current library docs for agents): 66.2k stars, MIT, ctx7@0.13.3 (2026-12-09) — [upstash/context7](https://github.com/upstash/context7)
  - Playwright MCP: 40.8k stars, Apache, v0.0.86 — [microsoft/playwright-mcp](https://github.com/microsoft/playwright-mcp)
- **Code-hosting and database MCP servers:**
  - GitHub MCP server: 35.1k stars, MIT, v2.3.0 — [github/github-mcp-server](https://github.com/github/github-mcp-server)
  - Supabase MCP: 3.0k stars, Apache — [supabase/mcp](https://github.com/supabase/mcp)
  - Postgres MCP Pro: 3.5k stars, MIT. Last release v0.3.0 was in May 2025, but commits continue to Nov 2026 — [crystaldba/postgres-mcp](https://github.com/crystaldba/postgres-mcp)
- **Scraping and code-navigation MCP servers:**
  - Firecrawl MCP: 8.0k stars, MIT, v3.36.1 — [firecrawl/firecrawl-mcp-server](https://github.com/firecrawl/firecrawl-mcp-server)
  - Serena (semantic code retrieval and editing over LSP): 32.1k stars. SolidLSP is MIT; the Serena app is [GPL] GPL-3.0-or-later. That is fine as a dev tool — [LICENSE](https://github.com/oraios/serena/blob/main/LICENSE)
  - MCP Inspector: 11.5k stars, v2.18.0 — [inspector](https://github.com/modelcontextprotocol/inspector)
- **Map MCP servers:**
  - Mapbox MCP: 378 stars, MIT, v0.19.0. Needs a Mapbox token — [mapbox/mcp-server](https://github.com/mapbox/mcp-server)
  - jagan-shanmugam/open-streetmap-mcp: 237 stars, MIT, last commit 2025-06-30 — [repo](https://github.com/jagan-shanmugam/open-streetmap-mcp)
  - cyanheads/openstreetmap-mcp-server: 11 stars, Apache, v0.7.4 (2026-11-23). Geocode, reverse-geocode and Overpass queries — [repo](https://github.com/cyanheads/openstreetmap-mcp-server)
  - ni-c/osm-mcp: 9 stars, MIT, v0.3.2. Geocoding, distances, route optimisation and isochrones via Nominatim, Photon, OSRM, Valhalla and Overpass; no API key — [repo](https://github.com/ni-c/osm-mcp), (search summary for tool list)
  - GRABOSM/osm-mcp: 6 stars, MIT — [repo](https://github.com/GRABOSM/osm-mcp)
- **Awesome lists:** punkpeye/awesome-mcp-servers (99.0k stars, MIT) and hesreallyhim/awesome-claude-code (59.7k stars; the list itself is [NC] CC BY-NC-ND 4.0) — [awesome-mcp-servers](https://github.com/punkpeye/awesome-mcp-servers), [awesome-claude-code LICENSE](https://github.com/hesreallyhim/awesome-claude-code/blob/main/LICENSE)
- **Spec-driven development:**
  - GitHub Spec Kit: 154.7k stars, MIT, v1.4.9 (2026-12-08). Install with `uv tool install specify-cli`, then `specify init <project> --integration <agent>`. Slash commands include `/speckit-constitution` and `/speckit-specify` — [spec-kit README](https://github.com/github/spec-kit)
  - OpenSpec: 76.8k stars, MIT, v2.3.0 — [Fission-AI/OpenSpec](https://github.com/Fission-AI/OpenSpec)
  - BMAD-METHOD: 56.4k stars, MIT, v7.2.1 — [bmad-code-org/BMAD-METHOD](https://github.com/bmad-code-org/BMAD-METHOD)
- **AGENTS.md:** 25.9k stars, MIT, an open format for guiding coding agents and a founding AAIF project — [agentsmd/agents.md](https://github.com/agentsmd/agents.md), [Linux Foundation](https://linuxfoundation.org/press/linux-foundation-announces-the-formation-of-the-agentic-ai-foundation)
- **Skill and agent collections:**
  - obra/superpowers: 335k stars, MIT, v7.0.2, "agentic skills framework & software development methodology".
  - wshobson/agents: 43.4k stars, MIT.
  - davila7/claude-code-templates: 34.9k stars, MIT.
  - SuperClaude: 24.0k stars, MIT.
  - ruflo (formerly claude-flow): 83.6k stars, MIT.
  - disler/claude-code-hooks-mastery: 4.0k stars, no licence.
  — [superpowers](https://github.com/obra/superpowers), [wshobson/agents](https://github.com/wshobson/agents), [claude-code-templates](https://github.com/davila7/claude-code-templates), [SuperClaude](https://github.com/SuperClaude-Org/SuperClaude_Framework), [ruflo](https://github.com/ruvnet/ruflo), [hooks-mastery](https://github.com/disler/claude-code-hooks-mastery)
- **Framework-specific coding-agent skill:** Microsoft publishes an `agent-framework-builder-python` skill for Claude Code, Copilot, Cursor and Codex — [MS Learn](https://learn.microsoft.com/en-us/agent-framework/overview/agent-framework-overview)
- **Security, lint and CI:**
  - gitleaks: 31.7k stars, MIT, v8.30.1.
  - TruffleHog: 30.0k stars, [AGPL]; fine as a local or CI tool.
  - Claude Code Security Review GitHub Action: 7.3k stars, MIT.
  - Claude Code GitHub Action: 10.3k stars, MIT.
  - ruff: 52.0k stars, MIT, 0.17.6.
  - pre-commit: 15.7k stars, MIT, v4.7.0.
  — [gitleaks](https://github.com/gitleaks/gitleaks), [trufflehog](https://github.com/trufflesecurity/trufflehog), [claude-code-security-review](https://github.com/anthropics/claude-code-security-review), [claude-code-action](https://github.com/anthropics/claude-code-action), [ruff](https://github.com/astral-sh/ruff), [pre-commit](https://github.com/pre-commit/pre-commit)
- **Claude Agent SDK demos:** 2.8k stars, no licence — [claude-agent-sdk-demos](https://github.com/anthropics/claude-agent-sdk-demos)

### Inferences
- **Day-0 harness checklist (about 2 hours):**
  1. Write `CLAUDE.md`, with a symlinked `AGENTS.md`, covering: architecture diagram; folder map; exact run, test and lint commands; licence policy ("no AGPL/GPL/NC deps in `app/`; NC datasets only under `eval/`"); Vietnamese UI copy rules; "never touch `.env`"; and the definition of done for each feature.
  2. Install plugins:
     - `context7`, so agents read current LangGraph, FastAPI, MapLibre and VROOM docs instead of stale memory.
     - `playwright`, for dashboard end-to-end smoke tests and screenshots for the pitch.
     - `pyright-lsp` and `typescript-lsp`.
     - `code-review`, `security-guidance` and `frontend-design`.
     - Optionally `serena`, for large-codebase navigation.
  3. Hooks:
     - PostToolUse `Edit|Write` → `ruff format && ruff check --fix` (Python) or `prettier`/`eslint --fix` (TS).
     - PreToolUse → block `.env*`, `*.pem` and lockfiles.
     - Stop or SessionEnd → run the fast unit tests.
     - pre-commit → gitleaks.
  4. Add a project MCP config with your own FastMCP "crisis-tools" server, Postgres MCP (read-only) and cyanheads/ni-c OSM MCP for quick geocode and Overpass checks while developing.
- **Spec-driven development:**
  - For the qualifier, write one Spec Kit constitution and one spec/plan/tasks set for the end-to-end vertical slice: Zalo/web message → triage → map → dispatch approval.
  - For the 4 weeks to the final, run one spec per feature (voice intake, dedup, VROOM routing, sitrep) with parallel Claude Code sessions in git worktrees, each gated by promptfoo, pytest and Playwright.
  - OpenSpec is the lighter alternative if Spec Kit feels heavy.
- **Licence hygiene:** avoid copying from awesome-claude-code ([NC] list licence); link to it instead. Third-party skills and plugins run code on your machine, so pin versions and read them before installing.

### Gaps
- I did not verify the exact install commands for each plugin (`/plugin install …@claude-plugins-official`), nor whether every listed external plugin is current.
- I did not test the OSM MCP servers.
- Spec Kit's full command list was only partially captured (`/speckit-constitution`, `/speckit-specify` seen; plan and tasks commands not confirmed in this pass).
