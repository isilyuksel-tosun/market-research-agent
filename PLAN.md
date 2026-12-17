# Proje Planı (WBS) — Market Research Agent

## Kapsam
AB ülkelerindeki seçilmiş sektörlere yönelik ikincil pazar araştırması yapan, LangGraph + MCP + FastAPI tabanlı otonom ajan servisi. Referans demo: **Almanya elektrikli araç şarj altyapısı**.

## İş Paketleri
- **WP1 (MR-01):** Pazar tanımı, kapsam, coğrafya, dönem ve birim doğrulama (`agents/planner.py`).
- **WP2 (MR-02):** MCP sunucu/istemci, zaman aşımı/retry ve offline fixture adaptörü (`tools/mcp_server.py`, `tools/mcp_client.py`, `tools/domain_tools.py`).
- **WP3 (MR-03):** Uyumsuz birim/ülke ayrımı ve vekil gösterge kontrolü (`tools/domain_tools.py`).
- **WP4 (MR-04/05):** CAGR hesabı (sıfır başlangıçta `null`), kanıtlı rakip listesi ve çelişki yönetimi (`agents/specialist.py`, `agents/evaluator.py`).
- **WP5 (MR-06):** LangGraph `StateGraph`, FastAPI servisi ve kaynaklı rapor/CSV üretimi (`app/graph.py`, `app/main.py`, `agents/synthesizer.py`).
- **WP6 (Tümü):** `T01–T06` kabul testleri, 10 senaryoluk gold set, Docker, belgeler ve demo teslimi.

## Riskler ve Sınırlamalar
- Canlı API erişimi kısıtlıysa veya hız sınırına (`429/5xx`) takılırsa sistem kontrollü olarak offline fixture'a düşer ve durumu `partial` olarak işaretler.
- Pazar geliri verisi yoksa adet (`count`) gibi vekil göstergeler gelir olarak sunulmaz.
