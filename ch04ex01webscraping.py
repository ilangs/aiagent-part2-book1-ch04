
# 목록 페이지 요청
import requests

url = "https://books.toscrape.com/"
response = requests.get(url, timeout=20)
response.raise_for_status()

html = response.text

# BeautifulSoup 객체 생성
from bs4 import BeautifulSoup

soup = BeautifulSoup(response.text, "html.parser")

# 도서 블록 선택자 확정
items = soup.select("article.product_pod")
print(f"수집된 아이템 개수: {len(items)}")  # 결과: 20

# 목록 데이터 추출 코드 (완전 고정)
rows = []
BASE_URL = "https://books.toscrape.com/"

for item in items:
    a_tag = item.select_one("h3 a")
    title = a_tag["title"]

    relative_url = a_tag["href"]
    if "catalogue/" in relative_url:
        detail_url = BASE_URL + relative_url
    else:
        detail_url = BASE_URL + "catalogue/" + relative_url

    price = item.select_one("p.price_color").get_text(strip=True)
    availability = item.select_one("p.instock.availability").get_text(" ", strip=True)

    rating_tag = item.select_one("p.star-rating")
    rating = rating_tag["class"][1]  # One, Two, Three, Four, Five

    rows.append({
        "title": title,
        "price": price,
        "availability": availability,
        "rating": rating,
        "detail_url": detail_url
    })
    
# 상세 페이지 파싱 함수(고정)
import time

def parse_detail(url):
    r = requests.get(url, timeout=20)
    r.raise_for_status()
    s = BeautifulSoup(r.text, "html.parser")

    # 카테고리
    breadcrumb = s.select("ul.breadcrumb li a")
    category = breadcrumb[-1].get_text(strip=True)

    # 설명
    description = ""
    desc_header = s.select_one("#product_description")
    if desc_header:
        p = desc_header.find_next_sibling("p")
        if p:
            description = p.get_text(" ", strip=True)

    # 상품 정보 테이블
    info = {}
    for row in s.select("table.table.table-striped tr"):
        key = row.select_one("th").get_text(strip=True)
        value = row.select_one("td").get_text(strip=True)
        info[key] = value

    return {
        "category": category,
        "description": description,
        "upc": info.get("UPC"),
        "num_reviews": info.get("Number of reviews")
    }
    
# 상세 데이터 병합(상위 10권만)
for i, row in enumerate(rows[:10]):
    detail = parse_detail(row["detail_url"])
    row.update(detail)
    time.sleep(1)
    
# DataFrame 생성
import pandas as pd

df = pd.DataFrame(rows)

# 정제 규칙(고정)
df["num_reviews"] = pd.to_numeric(df["num_reviews"], errors="coerce")
df["description"] = df["description"].fillna("")

# LLM 레코드 구조(고정)
import json

def to_llm_record(row):
    return {
        "source": "books.toscrape.com",
        "title": row["title"],
        "category": row["category"],
        "price": row["price"],
        "rating": row["rating"],
        "availability": row["availability"],
        "num_reviews": row["num_reviews"],
        "description": row["description"]
    }

# JSONL 파일 생성
with open("books_scraping_llm.jsonl", "w", encoding="utf-8") as f:
    for _, row in df.iterrows():
        f.write(json.dumps(to_llm_record(row), ensure_ascii=False) + "\n")

print("저장 완료: books_scraping_llm.jsonl")
