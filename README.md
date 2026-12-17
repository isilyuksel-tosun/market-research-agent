# Market Research Agent

LangGraph (`StateGraph`), MCP (Model Context Protocol) ve FastAPI ile geliştirilmiş, kaynaklı ve ölçülebilir pazar araştırması servisi.

## Mimari Akış
```text
Planner -> Researcher (MCP) -> Specialist -> Evaluator -> Synthesizer -> Final Report (JSON / Markdown / CSV)
   ^                                              |
   +----------- (eksik/hatalı: sınırlı retry) ----+
