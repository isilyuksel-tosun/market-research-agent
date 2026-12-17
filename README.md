# Market Research Agent

LangGraph (`StateGraph`), MCP (Model Context Protocol) ve FastAPI ile geliştirilmiş, kaynaklı ve ölçülebilir pazar araştırması servisi.

## Mimari Akış
```text
Planner -> Researcher (MCP) -> Specialist -> Evaluator -> Synthesizer -> Final Report (JSON / Markdown / CSV)
   ^                                              |
   +----------- (eksik/hatalı: sınırlı retry) ----+

## Demo Videosu (Zaman Damgalı Rehber)


**Video Linki:** [Market Research Agent Demo Videosu (Google Drive)](https://drive.google.com/file/d/1QHoHi4Uvvjucn7uLrR5CFSdYG6y_WtH4/view?usp=drive_link)

- `00:00` – VS Code proje klasör yapısı ve `app/graph.py` üzerinden LangGraph mimari akışı (`planner → researcher → specialist → evaluator → synthesizer` ve `_route_after_evaluator` koşullu yönlendirmesi)
- `00:32` – FastAPI Swagger UI (`http://127.0.0.1:8000/docs`) ve `GET /healthz` kontrolü (`200 OK`, `{"status": "ok"}`)
- `00:48` – `POST /research` ile yeni araştırma görevi başlatma (`202` yanıtı ve `job_id` üretimi)
- `01:20` – `GET /jobs/{job_id}` ile sonuçların getirilmesi (`200 OK`, kaynaklı `observations`, `estimates` / CAGR ve rapor verileri)
- `02:00` – Üretilen `outputs/observations.csv` çıktısının VS Code'da gösterilmesi (`2020–2024`, `public_charging_points`, `is_proxy=true`)
- `02:12` – `CLAUDE_CODE_NOTES.md`: geliştirme süreci ve karşılaşılan teknik notlar
- `02:20` – `EVALUATION.md`: `pytest` (`6/6 passed`) ve 10 senaryoluk gold set değerlendirme sonuçları
- `02:24` – `PLAN.md`: `MR-01–MR-06` iş paketleri, offline fallback ve `PARTIAL` kapsam notları
- `02:36` – LangSmith (`smith.langchain.com`) üzerinde tam çalışma izi (`planner`, `researcher`, `specialist`, `evaluator`, `synthesizer` düğümleri ve Input/Output detayları)

> Not: Docker imajı (`Dockerfile`) yerelde build edilip test edilmiştir; video kaydında süre nedeniyle doğrudan yerel FastAPI çalıştırması gösterilmiştir.


