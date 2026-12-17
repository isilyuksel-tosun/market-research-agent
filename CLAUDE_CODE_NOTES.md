# AI Destekli Geliştirme Notları

## Geliştirme Süreci
1. Ortak Standart (LangGraph, MCP, FastAPI, Docker) ve Market Research Agent şartnamesi (MR-01–MR-06) tek klasör yapısında birleştirildi.
2. Önce Pydantic veri sözleşmesi (`app/schemas.py`) ve `AgentState` (`app/state.py`) oluşturuldu.
3. Offline fixture ve `domain_tools.py` üzerine `mcp_server.py` ve fallback destekli `mcp_client.py` eklendi.
4. Beş ajan node'u (`planner`, `researcher`, `specialist`, `evaluator`, `synthesizer`) LangGraph `StateGraph` ile bağlandı.
5. FastAPI servisi, `T01–T06` kabul testleri ve 10 senaryoluk gold set ile doğrulandı.

## Karşılaşılan ve Düzeltilen Hatalar
- **`ModuleNotFoundError: No module named 'pydantic'`:** Sanal ortam aktif olmasına rağmen bağımlılıklar kurulmamıştı; `python -m pip install -r requirements.txt` ile çözüldü.
- **`ModuleNotFoundError: No module named 'app'` (pytest):** Doğrudan `pytest -v` yerine `python -m pytest -v` çalıştırılarak proje kök dizini Python yoluna eklendi ve 6/6 test geçti.
