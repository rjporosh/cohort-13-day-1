# Agent design and system instructions

The single `BankingAgent` uses the OpenAI Chat Completions function-calling interface. Each cycle sends the conversation and fixed tool schemas to the model. If the model requests tools, the dispatcher validates the function name, parses JSON arguments, invokes only the allow-listed Python function, and appends a structured tool result. The next model turn decides whether more evidence is required or whether to answer.

This is an agent loop, not a hard-coded question-to-workflow router. The system prompt communicates business semantics and safe operating rules; it does not encode each practice scenario as a fixed workflow.

## ReAct trace

1. **Reason/decide:** model interprets the question and selects a tool.
2. **Act:** dispatcher invokes the predefined Python function.
3. **Observe:** structured result or error is appended as a tool message.
4. **Repeat:** model evaluates observations and may call additional tools.
5. **Respond:** model returns a natural-language answer grounded in tool outputs.

Execution callbacks emit `agent_thinking`, `tool_start`, `tool_result`, `tool_error`, `round_limit` and `final_answer` events. The Streamlit UI displays tool names, arguments and returned record counts, and retains detailed event JSON in Execution history.

## Safety boundary

The tool registry is an explicit allow-list. Unknown function names are rejected. SQL strings exist only in trusted Python code. User values enter queries through bound parameters. The database adapter opens SQLite in read-only mode and enables `query_only`.

The maximum is eight assistant tool-call rounds. The agent may make several tool calls in one round (for example, one per account); the cap is on model/tool loop rounds, not the number of account records. After round eight, one final model call with `tool_choice=none` may summarize only results already retrieved.
