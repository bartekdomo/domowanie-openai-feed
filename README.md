# Feed produktowy domowanie.pl dla ChatGPT (OpenAI)

Codziennie o 6:40 (czas PL) GitHub Actions pobiera feed Google Merchant Center z Sembota,
przerabia go na format OpenAI (JSONL) i publikuje na GitHub Pages:

    https://bartekdomo.github.io/domowanie-openai-feed/openai.jsonl

Ten adres wkleja się w ChatGPT → Firmy → Domowanie → Produkty (opcja z adresem URL).

## Ustawienia
- **Variable** `SEMBOT_FEED_URL` (Settings → Secrets and variables → Actions → Variables):
  adres feedu Google z Sembota (feed wyjściowy #9023).
- **Pages**: Settings → Pages → Source = GitHub Actions.

## Co robi konwersja (`convert.py`)
- cena „829 PLN” → „829.00 PLN”, `in stock` → `in_stock`
- dodaje: kraj PL, sprzedawca Domowanie.pl, zwroty 14 dni + link do regulaminu zwrotów,
  regulamin, politykę prywatności, `condition=new`, `is_ads_eligible=false`
- przenosi: GTIN (tylko poprawny), MPN, cenę promocyjną, koszt dostawy, dodatkowe zdjęcia
- poprawia sklejone zdania w opisach („przechowywania.Regał” → „przechowywania. Regał”)
- pomija produkty bez ceny, zdjęcia, linku, marki lub dostępności
- przy pustym wyniku przerywa, żeby nie nadpisać działającego feedu

Ręczne uruchomienie: Actions → „Feed OpenAI (ChatGPT)” → Run workflow.
