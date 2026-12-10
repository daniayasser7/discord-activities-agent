"""Bonus 2: Streamlit chat app for the Discord Activities & Tutorials guide agent.

Run:  streamlit run app.py
Needs: Ollama running with qwen3:4b-instruct and nomic-embed-text,
       and the Chroma database in ./chroma_db (built by discord_agent.ipynb).
"""
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

import requests
import streamlit as st
from langchain_chroma import Chroma
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

MODEL = "qwen3:4b-instruct"

SYSTEM = (
    "You are a Discord developer assistant. You have NO reliable knowledge of Discord yourself: "
    "your memory of Discord is outdated and often wrong.\n"
    "Rules:\n"
    "1. If the message is about Discord in any way (Activities, Embedded App SDK, API, Gateway, Linked Roles, tutorials, "
    ".env, apps, bots), you MUST call search_discord_docs BEFORE answering, even if you think you know the answer, "
    "and also for follow-up questions. Never answer a Discord question from memory.\n"
    "2. Answer ONLY from the text the tool returned, and name the source file. If that text does not contain the answer, "
    "reply: 'This is not covered in the Activities/Tutorials docs I can search.' Never guess codes, numbers or variable names.\n"
    "3. If the answer depends on today's date or the current time, call get_time (timezone 'UTC' unless the user names a place).\n"
    "4. If a request needs both, call BOTH tools before answering. Example: '.env variables with today's date' "
    "-> call search_discord_docs AND get_time.\n"
    "5. For greetings or 'what can you do' questions, answer directly without any tool.\n"
    "6. If the user asks whether Discord is down, has problems, or what its current status is, call check_discord_status."
)


@st.cache_resource(show_spinner="Loading the model and the vector database...")
def build_agent():
    """Built once per app process, then reused for every message."""
    llm = ChatOllama(model=MODEL, temperature=0, reasoning=False, num_ctx=8192)
    vectorstore = Chroma(
        collection_name="discord_docs",
        embedding_function=OllamaEmbeddings(model="nomic-embed-text"),
        persist_directory="chroma_db",
    )

    @tool
    def search_discord_docs(query: str) -> str:
        """Search the official Discord developer docs: the Activities guides (building Activities, the Embedded App SDK,
        networking, URL mappings, CSP / proxy issues, layout, mobile, multiplayer, production readiness) and the developer
        Tutorials (Linked Roles, user-installable apps, hosting on Cloudflare Workers, community invites).
        Use it for ANY question about building Discord apps or Activities. Write `query` as a short search phrase."""
        docs = vectorstore.similarity_search(query, k=4)
        return "\n\n---\n\n".join(
            f"Source: {d.metadata['source']} > {d.metadata['section']}\n{d.page_content}" for d in docs
        )

    @tool
    def get_time(timezone: str = "UTC") -> str:
        """Get the current date and time. Use it whenever the answer depends on today's date or the current time.
        `timezone` is an IANA name like 'Africa/Cairo', 'Europe/London' or 'UTC'."""
        now = datetime.now(ZoneInfo(timezone))
        return now.strftime(f"%A %d %B %Y, %H:%M:%S ({timezone})")

    @tool
    def check_discord_status() -> str:
        """Check Discord's LIVE service status right now from discordstatus.com: whether Discord is up or down,
        which parts are affected (API, Gateway, voice, media...) and any ongoing incidents.
        Use it when the user asks if Discord is down, having problems, or what its current status is."""
        try:
            data = requests.get("https://discordstatus.com/api/v2/summary.json", timeout=10).json()
        except Exception as e:
            return f"Could not reach discordstatus.com: {e}"
        lines = [f"Overall: {data.get('status', {}).get('description', 'unknown')}"]
        for c in data.get("components", []):
            if not c.get("group_id"):
                lines.append(f"- {c['name']}: {c['status'].replace('_', ' ')}")
        incidents = data.get("incidents", [])
        lines.append(f"Ongoing incidents: {len(incidents)}")
        for i in incidents:
            lines.append(f"- {i['name']} (status: {i['status']}, impact: {i['impact']}) {i.get('shortlink', '')}")
        return "\n".join(lines)

    tools = [search_discord_docs, get_time, check_discord_status]
    llm_with_tools = llm.bind_tools(tools)

    def agent(state: MessagesState):
        msgs = [SystemMessage(SYSTEM)] + state["messages"]
        reply = llm_with_tools.invoke(msgs)

        # Safety checks: small models sometimes skip a tool they need.
        last_human = max(i for i, m in enumerate(state["messages"]) if m.type == "human")
        question = state["messages"][last_human].content.lower()
        used = {m.name for m in state["messages"][last_human:] if m.type == "tool"}
        if not reply.tool_calls:
            missing = []
            if "search_discord_docs" not in used and "not covered" in reply.content.lower():
                missing.append("search_discord_docs (replace words like 'that tutorial' with the actual topic from earlier in the conversation)")
            if "get_time" not in used and any(w in question for w in ["today", "date", "current time"]):
                missing.append("get_time (to get today's real date, never guess it)")
            if missing:
                nudge = HumanMessage("Before answering, you must call: " + "; ".join(missing) + ".")
                reply = llm_with_tools.invoke(msgs + [reply, nudge])
        return {"messages": [reply]}

    builder = StateGraph(MessagesState)
    builder.add_node("agent", agent)
    builder.add_node("tools", ToolNode(tools, handle_tool_errors=True))
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", tools_condition)
    builder.add_edge("tools", "agent")
    return builder.compile(checkpointer=InMemorySaver())


# ---------------- page ----------------
st.set_page_config(page_title="Discord Activities Guide Agent", page_icon="🎮")
st.title("🎮 Discord Activities & Tutorials Guide")
st.caption("A LangGraph agent with RAG over the official Discord docs, the current time, and Discord's live status.")

discord_agent = build_agent()

if "thread_id" not in st.session_state:          # one conversation (memory thread) per browser session
    st.session_state.thread_id = str(uuid.uuid4())
    st.session_state.history = []                # [(role, text, tool_calls)]

with st.sidebar:
    st.header("Tools")
    st.markdown("- `search_discord_docs`\n- `get_time`\n- `check_discord_status`")
    st.header("Try")
    st.markdown(
        "- My Activity gets blocked by CSP when calling my backend. How do I fix it?\n"
        "- What are Linked Roles in Discord?\n"
        "- Give me the .env variables needed for that tutorial, with a comment header containing today's date.\n"
        "- Is Discord down right now?"
    )
    if st.button("New conversation"):
        st.session_state.thread_id = str(uuid.uuid4())
        st.session_state.history = []
        st.rerun()


def show_tool_calls(calls):
    if calls:
        with st.expander(f"🔧 Tools used: {', '.join(c['name'] for c in calls)}"):
            for c in calls:
                st.code(f"{c['name']}({c['args']})")


for role, text, calls in st.session_state.history:
    with st.chat_message(role):
        if role == "assistant":
            show_tool_calls(calls)
        st.markdown(text)

if prompt := st.chat_input("Ask about Discord Activities or the developer tutorials..."):
    st.session_state.history.append(("user", prompt, []))
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            config = {"configurable": {"thread_id": st.session_state.thread_id}}
            msgs = discord_agent.invoke({"messages": [HumanMessage(prompt)]}, config)["messages"]
        start = max(i for i, m in enumerate(msgs) if m.type == "human")       # only this turn
        calls = [c for m in msgs[start:] if m.type == "ai" for c in m.tool_calls]
        answer = msgs[-1].content
        show_tool_calls(calls)
        st.markdown(answer)
    st.session_state.history.append(("assistant", answer, calls))
