#!/usr/bin/env python3
"""
Konwersja feedu Google Merchant Center (XML z Sembota) na feed produktowy OpenAI (JSONL).

Użycie:
    python convert.py <wejście.xml albo URL> <wyjście.jsonl>

Specyfikacja OpenAI: https://developers.openai.com/commerce/specs/file-upload/products
"""
import html
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

G = "{http://base.google.com/ns/1.0}"

SELLER_NAME = "Domowanie.pl"
SELLER_URL = "https://domowanie.pl/"
COUNTRY = "PL"
CURRENCY = "PLN"
RETURN_DAYS = 14
RETURN_POLICY = "https://domowanie.pl/content/8-zwroty-i-reklamacje"
SELLER_TOS = "https://domowanie.pl/content/3-regulamin"
SELLER_PRIVACY = "https://domowanie.pl/content/2-polityka-prywatnosci"

AVAILABILITY = {
    "in stock": "in_stock",
    "in_stock": "in_stock",
    "out of stock": "out_of_stock",
    "out_of_stock": "out_of_stock",
    "preorder": "pre_order",
    "pre_order": "pre_order",
    "pre-order": "pre_order",
    "backorder": "backorder",
}

MONEY_RE = re.compile(r"^\s*([0-9]+(?:[.,][0-9]+)?)\s*([A-Za-z]{3})?\s*$")
TAG_RE = re.compile(r"<[^>]+>")
# "przechowywania.Regał" -> "przechowywania. Regał"
GLUED_SENTENCE_RE = re.compile(r"([a-ząćęłńóśźż0-9][.!?:])([A-ZĄĆĘŁŃÓŚŹŻ])")
SPACES_RE = re.compile(r"\s+")


def text(item, tag):
    el = item.find(G + tag)
    if el is None or el.text is None:
        return ""
    return el.text.strip()


def money(value):
    """'829 PLN' / '829,5' -> '829.50 PLN'. Zwraca None, gdy wartości nie da się odczytać."""
    if not value:
        return None
    m = MONEY_RE.match(value)
    if not m:
        return None
    amount = float(m.group(1).replace(",", "."))
    currency = (m.group(2) or CURRENCY).upper()
    return f"{amount:.2f} {currency}"


def amount_of(money_str):
    return float(money_str.split()[0]) if money_str else None


def clean_description(raw):
    s = html.unescape(TAG_RE.sub(" ", raw or ""))
    s = GLUED_SENTENCE_RE.sub(r"\1 \2", s)
    s = SPACES_RE.sub(" ", s).strip()
    return s[:5000]


def valid_gtin(code):
    if not code or not code.isdigit() or len(code) not in (8, 12, 13, 14):
        return False
    digits = [int(d) for d in code]
    check = digits.pop()
    total = sum(d * (3 if i % 2 == 0 else 1) for i, d in enumerate(reversed(digits)))
    return (10 - total % 10) % 10 == check


def convert_item(item):
    item_id = text(item, "id")
    title = text(item, "title")
    url = text(item, "link")
    image = text(item, "image_link")
    brand = text(item, "brand")
    price = money(text(item, "price"))
    availability = AVAILABILITY.get(text(item, "availability").lower())

    # Bez pól wymaganych OpenAI odrzuci wiersz — pomijamy go od razu.
    if not all([item_id, title, url, image, brand, price, availability]):
        return None, "brak pola wymaganego"

    rec = {
        "item_id": item_id,
        "title": title[:150],
        "description": clean_description(text(item, "description")) or title,
        "url": url,
        "brand": brand,
        "seller_name": SELLER_NAME,
        "seller_url": SELLER_URL,
        "image_url": image,
        "price": price,
        "availability": availability,
        "condition": "new",
        "target_countries": [COUNTRY],
        "store_country": COUNTRY,
        "accepts_returns": True,
        "return_deadline_in_days": RETURN_DAYS,
        "return_policy": RETURN_POLICY,
        "seller_tos": SELLER_TOS,
        "seller_privacy_policy": SELLER_PRIVACY,
        "is_ads_eligible": False,
    }

    sale = money(text(item, "sale_price"))
    if sale and 0 < amount_of(sale) < amount_of(price):
        rec["sale_price"] = sale

    gtin = text(item, "gtin")
    if valid_gtin(gtin):
        rec["gtin"] = gtin
    mpn = text(item, "mpn")
    if mpn:
        rec["mpn"] = mpn[:70]

    extra = [el.text.strip() for el in item.findall(G + "additional_image_link") if el.text and el.text.strip()]
    if extra:
        rec["additional_image_urls"] = extra[:10]

    category = text(item, "google_product_category") or text(item, "product_type")
    if category:
        rec["product_category"] = category

    for el in item.findall(G + "shipping"):
        ship = money(text(el, "price"))
        country = text(el, "country").upper()
        if ship and (not country or country == COUNTRY):
            rec["shipping_price"] = ship
            break

    for src, dst in (("color", "color"), ("material", "material")):
        v = text(item, src)
        if v:
            rec[dst] = v

    return rec, None


def open_source(src):
    if src.startswith("http://") or src.startswith("https://"):
        req = urllib.request.Request(src, headers={"User-Agent": "domowanie-openai-feed/1.0"})
        return urllib.request.urlopen(req, timeout=300)
    return open(src, "rb")


def main(src, dst):
    written, skipped, reasons = 0, 0, {}
    seen = set()
    with open_source(src) as fh, open(dst, "w", encoding="utf-8") as out:
        for _, el in ET.iterparse(fh, events=("end",)):
            if el.tag != "item":
                continue
            rec, why = convert_item(el)
            el.clear()
            if rec is None:
                skipped += 1
                reasons[why] = reasons.get(why, 0) + 1
                continue
            if rec["item_id"] in seen:
                skipped += 1
                reasons["duplikat item_id"] = reasons.get("duplikat item_id", 0) + 1
                continue
            seen.add(rec["item_id"])
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            written += 1
    print(f"Zapisano produktów: {written}, pominięto: {skipped} {reasons or ''}")
    if written == 0:
        sys.exit("Pusty feed — przerywam, żeby nie nadpisać poprzedniej wersji.")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
