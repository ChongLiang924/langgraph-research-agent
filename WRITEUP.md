\# Write-up: Research Assistant Agent



\## 1. Architecture



```mermaid

graph TD;

&#x20;   START(\[start]) --> planner;

&#x20;   planner --> researcher;

&#x20;   researcher -. more steps left .-> researcher;

&#x20;   researcher -. all steps done .-> responder;

&#x20;   responder --> END(\[end]);

```



\*\*State\*\* holds: the chat messages, the topic, the plan, the search notes, the sources, the errors, and a step counter.



\*\*Flow\*\*:

1\. `planner` makes a plan: a list of small questions, each with a tool.

2\. `researcher` runs one step of the plan each time it is called.

3\. A conditional edge checks the step counter. If steps are left, it goes back to `researcher`. If not, it goes to `responder`.

4\. `responder` writes the answer with sources and adds it to the chat.



The graph uses `MemorySaver` and one `thread\_id` per session. This is how the agent remembers earlier messages.



\## 2. Design decisions and trade-offs



\- \*\*The planner picks the tool.\*\* The agent decides which tool to use, so it is not a fixed pipeline. Trade-off: one extra LLM call, and the model must return valid JSON. If it fails, the code searches the original question.

\- \*\*Tools never crash.\*\* Each tool catches its own errors and returns `ok: False` with a message. The researcher then tries the next tool. Trade-off: errors are hidden unless I show them, so I save them in the state and mention them in the answer.

\- \*\*Tavily first, DuckDuckGo as backup.\*\* Tavily is made for AI agents and is stable. DuckDuckGo is free but sometimes returns nothing.

\- \*\*Wikipedia only for general topics.\*\* An early test returned an unrelated page for "LangGraph". I fixed it by telling the planner to use Wikipedia only for general knowledge.

\- \*\*Number the sources after removing duplicates.\*\* This keeps \[1], \[2] matching the source list.

\- \*\*Answer in the user's language.\*\* Search queries stay in English because search works better. The answer follows the question language.

\- \*\*Simple loop rule.\*\* The loop depends on the plan length and a limit. It is easy to predict, but the agent cannot decide it needs more evidence.

\- \*\*In-memory memory.\*\* Easy for a demo, but it is lost when the program closes.



\## 3. What I would improve



1\. For requests like "summarize our chat", skip the search and go straight to `responder`.

2\. Add a check step: "Is the evidence enough?" If not, search again.

3\. Use `SqliteSaver` so chats are saved after the program closes.

4\. Read the full web page, not only the short snippet.

5\. Use the model's built-in tool calling instead of a JSON plan. Add unit tests.

6\. Run the searches at the same time (in parallel).



\## 4. One challenge and how I solved it



\*\*Problem: search tools were not reliable.\*\* DuckDuckGo sometimes said "No results found". Wikipedia once returned a `JSONDecodeError` after many fast requests. One failure could stop the whole research step.



\*\*Solution:\*\*

1\. Every tool now returns a clear error message instead of crashing.

2\. I added Tavily as the main tool. DuckDuckGo and Wikipedia are backups.

3\. The researcher tries the planner's chosen tool first. If it fails, it tries the others and saves each error.

4\. I added a User-Agent for Wikipedia.



I tested it by setting a wrong Tavily key. The agent switched to another tool and still gave an answer.

