# Feed produktowy domowanie.pl dla ChatGPT (OpenAI)

Codziennie o 6:40 (czas PL) GitHub Actions pobiera feed Google Merchant Center z Sembota,
przerabia go na format OpenAI (JSONL) i publikuje na GitHub Pages pod adresem,
którego nazwa pliku jest wyliczana z sekretu (nie ma jej w kodzie ani w logach).
Adres jest wklejony w ChatGPT → Firmy → Domowanie → Produkty.

## Ustawienia
- **Secret** `SEMBOT_FEED_URL` (Settings → Secrets and variables → Actions → Secrets):
  adres feedu Google z Sembota.
- **Pages**: Settings → Pages → Source = GitHub Actions.

## Co robi konwersja (`convert.py`)
- cena „829 PLN” → „829.00 PLN”, `in stock` → `in_stock`
- dodaje: kraj PL, sprzedawca Domowanie.pl, zwroty 14 dni + link do regulaminu zwrotów,
  regulamin, politykę prywatności, `condition=new`, `is_ads_eligible=false`
- przenosi tylko dane publiczne: GTIN (tylko poprawny), MPN, cenę promocyjną, koszt dostawy,
  zdjęcia; nie przenosi ceny zakupu ani etykiet kampanii
- poprawia sklejone zdania w opisach („przechowywania.Regał” → „przechowywania. Regał”)
- pomija produkty bez ceny, zdjęcia, linku, marki lub dostępności
- przy pustym wyniku przerywa, żeby nie nadpisać działającego feedu

Harmonogram sam się podtrzymuje (GitHub wyłącza nieużywane harmonogramy po 60 dniach).
Ręczne uruchomienie: Actions → „Feed OpenAI (ChatGPT)” → Run workflow.
