import re
from urllib.request import Request, urlopen
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup


def print_news_article_links(soup: BeautifulSoup, page_url: str) -> None:
    article_links = {}

    for link in soup.select("a[href]"):
        article_url = urljoin(page_url, link["href"])
        parsed_url = urlparse(article_url)
        hostname = (parsed_url.hostname or "").lower()
        path = parsed_url.path

        if hostname not in {"thehindu.com", "www.thehindu.com"}:
            continue
        if "/brandhub/" in path:
            continue
        if not re.search(r"/article\d+\.ece$", path):
            continue

        headline = link.get_text(" ", strip=True)
        if article_url not in article_links or (not article_links[article_url] and headline):
            article_links[article_url] = headline

    print(f"\nUnique news article URLs found: {len(article_links)}")
    for number, (article_url, headline) in enumerate(article_links.items(), start=1):
        print(f"\n{number}. {headline or '(headline text not found)'}")
        print(f"   URL: {article_url}")


def scrape_page(url: str) -> None:
    request = Request(
        url,
        headers={"User-Agent": "LearningScraper/1.0"},
    )

    with urlopen(request, timeout=20) as response:
        html = response.read()

    soup = BeautifulSoup(html, "html.parser")
    print_news_article_links(soup, url)


if __name__ == "__main__":
    page_url = input("Enter a page URL: ").strip()

    if not page_url:
        print("Please enter a URL.")
    else:
        try:
            scrape_page(page_url)
        except Exception as error:
            print(f"Could not scrape the page: {error}")
