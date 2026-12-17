# Evaluation Report — Market Research Agent

## Genel Durum
- **Durum:** `PARTIAL` (Offline/sentetik fixture ile doğrulama tamamlandı; canlı Eurostat/EAFO/World Bank kaynak doğrulaması ve LangSmith tam ekran görüntüsü eklenecek.)
- **Tarih:** 2026-12-17
- **Çalıştırma Modu:** `offline` (sentetik fixture: `fixtures/ev_charging_de.json`)

## Kabul Testleri (T01–T06)
Komut: `python -m pytest -v` → **6 passed in 11.64s**

| Test | REQ | Durum | Kanıt |
| :--- | :--- | :--- | :--- |
| T01 | MR-01 | PASS | `test_t01_ambiguous_scope_flagged` |
| T02 | MR-02/03 | PASS | `test_t02_incompatible_units_not_merged` |
| T03 | MR-04 | PASS | `test_t03_cagr_calculation_and_zero_start` |
| T04 | MR-05 | PASS | `test_t04_conflicts_and_competitors_evidenced` |
| T05 | MR-03/06 | PASS | `test_t05_proxy_count_not_presented_as_revenue` |
| T06 | MR-06 | PASS | `test_t06_full_pipeline_produces_report_and_csv` |

## Gold Set Değerlendirmesi (10 Senaryo)
Komut: `python -m eval.eval_runner`

| Ölçüt | Asgari | Hedef | Üst Düzey | Gerçekleşen | Durum |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Referans sayısal değerle eşleşme (`%0,1` tolerans) | ≥ %90 | ≥ %95 | %100 | **%100 (4/4)** | PASS |
| Bilinen rakipleri bulma (recall) | ≥ %70 | ≥ %85 | %95 | **%100** | PASS |
| Kaynaklı nicel iddia / uydurma veri | %100 / 0 | %100 / 0 | %100 / 0 | **%100 / 0** | PASS |

## Notlar ve Sınırlamalar
- Tüm testler sentetik offline fixture üzerinden çalıştırılmıştır; canlı kaynak testi yapılmadığı için şartname gereği genel durum `PARTIAL` olarak işaretlenmiştir.
- `outputs/observations.csv` dosyası uçtan uca akış tarafından üretilmiştir.
- `TAM/SAM/SOM` için açık tanımlı girdi bulunmadığından hesaplama yapılmamıştır.
