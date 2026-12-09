"""Three nodes (planner / researcher / responder) plus one conditional-edge function."""
import json
import re

from dotenv import load_dotenv
from langchain_core.messages import AIMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from config import MAX_ITERATIONS, MODEL_NAME
from state import ResearchState
from tools import TOOLS

load_dotenv()
llm = ChatGoogleGenerativeAI(model=MODEL_NAME)


def _history_text(messages: list, limit: int = 6) -> str:
    """Turn the last few messages into text so the LLM can resolve follow-ups
    such as "explain the second point in more detail"."""
    lines = []
    for m in messages[-limit:]:
        role = "User" if m.type == "human" else "Assistant"
        lines.append(f"{role}: {m.text[:1500]}")
    return "\n".join(lines)


# ---------------- Node 1: planner ----------------
def planner(state: ResearchState) -> dict:
    """Split the latest question into 2-3 sub-questions and pick a tool for each."""
    question = state["messages"][-1].text
    history = _history_text(state["messages"][:-1])

    prompt = f"""You are a research planner. Based on the conversation history and the
user's latest question, split it into 2-3 sub-questions suitable for searching.
If the latest question is a follow-up (e.g. "explain the second point in more detail"),
use the history to turn it into a complete, self-contained search query.
Write the search queries in English.

Choose a tool for each sub-question:
- "wikipedia_search": ONLY for general concepts, history, science and other encyclopedic
  knowledge (e.g. "Artificial intelligence", "Transformer"). NOT for new frameworks,
  libraries or products.
- "tavily_search": for recent news, product comparisons, tutorials, technical blogs.
Try to use both tools in the plan when it makes sense.

Conversation history:
{history or "(none)"}

User's latest question: {question}

Output ONLY a JSON array, for example:
[{{"query": "what is X", "tool": "wikipedia_search"}}, {{"query": "X vs Y comparison", "tool": "tavily_search"}}]
No other text."""

    try:
        raw = llm.invoke(prompt).text
        match = re.search(r"\[.*\]", raw, re.S)
        items = json.loads(match.group(0)) if match else []
        plan = []
        for it in items[:3]:
            tool = it.get("tool", "tavily_search")
            if tool not in TOOLS:
                tool = "tavily_search"
            plan.append({"query": str(it["query"]), "tool": tool})
        plan = plan or [{"query": question, "tool": "tavily_search"}]
    except Exception:
        # Planning failed: fall back to searching the raw question
        plan = [{"query": question, "tool": "tavily_search"}]

    return {"topic": question, "plan": plan, "iterations": 0}


# ---------------- Node 2: researcher ----------------
def researcher(state: ResearchState) -> dict:
    """Search with the tool chosen by the planner; fall back to other tools on failure."""
    idx = state["iterations"]
    step = state["plan"][idx]
    query, preferred = step["query"], step["tool"]

    # Preferred tool first, the rest (in registry order) as fallbacks
    order = [preferred] + [t for t in TOOLS if t != preferred]

    new_notes, new_sources, new_errors = [], [], []
    for name in order:
        result = TOOLS[name](query)
        if result["ok"]:
            for r in result["results"]:
                new_notes.append({"query": query, "tool": name,
                                  "title": r["title"], "snippet": r["snippet"],
                                  "url": r["url"]})
                new_sources.append({"title": r["title"], "url": r["url"]})
            break
        new_errors.append(f"[{name}] search for '{query}' failed: {result['error']}")

    return {"notes": new_notes, "sources": new_sources,
            "errors": new_errors, "iterations": idx + 1}


# ---------------- Conditional edge ----------------
def should_continue(state: ResearchState) -> str:
    """After researcher: sub-questions left and under the cap -> loop; else -> responder."""
    if state["iterations"] < min(len(state["plan"]), MAX_ITERATIONS):
        return "researcher"
    return "responder"


# ---------------- Node 3: responder ----------------
def responder(state: ResearchState) -> dict:
    """Write the answer from this turn's notes and list the sources."""
    # notes accumulate across turns, so keep only those that belong to this turn's plan
    plan_queries = {s["query"] for s in state["plan"]}
    current = [n for n in state["notes"] if n["query"] in plan_queries]

    if not current:
        answer = ("Sorry, all search tools failed and no material was found.\n"
                  "Reasons:\n" + "\n".join(state["errors"][-3:]))
        return {"messages": [AIMessage(content=answer)]}

    # De-duplicate by URL first, then number, so [n] matches the source list
    unique, seen = [], set()
    for n in current:
        if n["url"] not in seen:
            seen.add(n["url"])
            unique.append(n)

    context = "\n\n".join(
        f"[{i+1}] {n['title']}\n{n['snippet']}\nSource: {n['url']}"
        for i, n in enumerate(unique)
    )
    history = _history_text(state["messages"][:-1])

    prompt = f"""You are a research assistant. Answer the user's question using ONLY the
material below. Reply in the same language as the user's question (English question ->
English answer, Chinese question -> Chinese answer). Be well organized.
Cite material by number like [1], [2] after the relevant sentences.
Do not invent anything that is not in the material.
If the user is asking a follow-up (e.g. "the second point"), use the conversation
history to work out what they mean and answer in detail. Do not ask them to clarify.
If the user asks to summarize or translate the earlier conversation, answer from the
conversation history and do not add citations.

Conversation history:
{history or "(none)"}

User question: {state['topic']}

Material:
{context}"""

    answer = llm.invoke(prompt).text
    answer += "\n\nSources:\n" + "\n".join(
        f"[{i+1}] {n['title']} - {n['url']}" for i, n in enumerate(unique)
    )

    if state["errors"]:
        answer += (f"\n\n(Note: {len(state['errors'])} tool call(s) failed during this "
                   "session; the agent automatically switched to another tool.)")

    return {"messages": [AIMessage(content=answer)]}