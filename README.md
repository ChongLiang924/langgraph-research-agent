\# Research Assistant Agent (LangGraph)



A simple research assistant built with LangGraph. You give it a topic. It makes a plan, searches the web, and answers with sources. It remembers the chat, so you can ask follow-up questions.



\## What it does



\- Takes a research question

\- Splits it into 2-3 small questions

\- Uses tools to search (Tavily, DuckDuckGo, Wikipedia)

\- Answers with numbered sources like \[1], \[2]

\- Remembers earlier messages in the same chat

\- If a tool fails, it does not crash. It tries another tool.



\## How it works



```mermaid

graph TD;

&#x20;   START(\[start]) --> planner;

&#x20;   planner --> researcher;

&#x20;   researcher -. more steps left .-> researcher;

&#x20;   researcher -. all steps done .-> responder;

&#x20;   responder --> END(\[end]);

```



| Node | Job |

|------|-----|

| planner | Splits the question into small questions and picks a tool for each |

| researcher | Runs the tool. If it fails, tries another tool |

| responder | Writes the answer and lists the sources |



The arrow from `researcher` back to itself is the conditional edge. The graph keeps searching until every small question is done.



\## Files



```

config.py     model name and settings

state.py      shared state of the graph

tools.py      the 3 search tools

nodes.py      planner, researcher, responder

graph.py      builds the graph

main.py       chat in the terminal

WRITEUP.md    short design write-up

```



\## Setup



You need Python 3.10 or newer.



```bash

python -m venv venv

venv\\Scripts\\activate        # Windows

\# source venv/bin/activate   # Mac / Linux



pip install -r requirements.txt

```



Create a file named `.env` in the project folder:



```

GOOGLE\_API\_KEY=your\_gemini\_key

TAVILY\_API\_KEY=your\_tavily\_key

```



Free keys:

\- Gemini: https://aistudio.google.com/apikey

\- Tavily: https://tavily.com



\## Run



```bash

python main.py

```



Type a question. Type `quit` to exit.



\## Example



```

You: Tell me about the history of neural networks and how transformers changed NLP

&#x20; \[planner] plan: \[('history of artificial neural networks', 'wikipedia\_search'),

&#x20;                  ('how transformers changed NLP', 'tavily\_search')]

&#x20; \[researcher] tools used: {'wikipedia\_search'}

&#x20; \[researcher] tools used: {'tavily\_search'}

Assistant: ... answer with \[1], \[2] and a Sources list



You: Can you explain the transformer part in more detail?

```



The second question does not say what "the transformer part" means. The agent knows because it remembers the first question.



\## Test the error handling



1\. Open `.env` and change `TAVILY\_API\_KEY` to `wrong`.

2\. Run `python main.py` and ask any question.

3\. You will see a WARNING for `tavily\_search`. The agent then uses another tool and still answers.



\## Known limits



\- Memory is lost when the program closes.

\- "Summarize our chat" still triggers a search, so some sources may be unrelated.

\- The agent stops searching by plan length, not by checking if it has enough information.

