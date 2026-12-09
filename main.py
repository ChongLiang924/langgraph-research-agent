"""Command-line multi-turn chat.
Same thread_id = same conversation, so the agent remembers earlier turns."""
import uuid

from langchain_core.messages import HumanMessage

from graph import build_graph

app = build_graph()
config = {"configurable": {"thread_id": str(uuid.uuid4())}}

print("Research Assistant started (type 'quit' to exit)")
while True:
    question = input("\nYou: ").strip()
    if question.lower() in ("quit", "exit", "q"):
        break
    if not question:
        continue

    # stream node-by-node so the demo shows what the agent is doing
    for update in app.stream({"messages": [HumanMessage(content=question)]},
                             config, stream_mode="updates"):
        for node, out in update.items():
            if node == "planner":
                plan = [(s["query"], s["tool"]) for s in out["plan"]]
                print(f"  [planner] plan: {plan}")
            elif node == "researcher":
                for e in out["errors"]:
                    print(f"  [researcher] WARNING: {e}")
                tools_used = {n["tool"] for n in out["notes"]}
                print(f"  [researcher] tools used: {tools_used or 'none'}")
            elif node == "responder":
                print("\nAssistant:", out["messages"][-1].text)