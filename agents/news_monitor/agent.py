from typing import TypedDict
from langgraph.graph import StateGraph, END
from agents.news_monitor.models import NewsArticle
from agents.news_monitor.scrape_page import collect_top_three_articles
from agents.news_monitor.article_reader import scrape_article_text
from agents.news_monitor.gemini_text_summarizer import summarize_article_text
from agents.news_monitor.memory import already_sent, mark_sent, setup_table
from agents.news_monitor.whatsapp_sender import send_whatsapp_message, WHATSAPP_TO_NUMBERS


class NewsAgentState(TypedDict):
    scraped_articles: list[NewsArticle]
    selected_top_3: list[dict]
    article_texts: dict[str, str]
    summaries: dict[str, str]
    delivery_status: dict[str, str]


def scrape_node(state: NewsAgentState) -> dict:
    collected_articles, top_three = collect_top_three_articles()
    return {"scraped_articles": collected_articles, "selected_top_3": top_three}


def scrape_text_node(state: NewsAgentState) -> dict:
    article_texts = {}
    for ranking in state["selected_top_3"]:
        article = state["scraped_articles"][ranking["id"] - 1]
        try:
            article_texts[article.url] = scrape_article_text(article.url)
        except Exception as error:
            print(f"Could not scrape {article.url}: {error}")
    return {"article_texts": article_texts}


def summarize_node(state: NewsAgentState) -> dict:
    summaries = {}
    for ranking in state["selected_top_3"]:
        article = state["scraped_articles"][ranking["id"] - 1]
        try:
            article_text = state["article_texts"].get(article.url)
            if not article_text:
                print(f"Skipping summary (no text): {article.title}")
                continue
            summaries[article.url] = summarize_article_text(article.title, article_text)
        except Exception as error:
            print(f"Could not summarize {article.url}: {error}")
    return {"summaries": summaries}


def send_node(state: NewsAgentState) -> dict:
    delivery_status = {}
    for ranking in state["selected_top_3"]:
        article = state["scraped_articles"][ranking["id"] - 1]
        try:
            if already_sent(article.url):
                print(f"Skipping (already sent): {article.title}")
                continue
            summary = state["summaries"].get(article.url)
            if not summary:
                print(f"Skipping (no summary): {article.title}")
                continue
            message = f"{summary}\n\nSource: {article.url}"
            result = send_whatsapp_message(message)
            mark_sent(article.url, article.title, WHATSAPP_TO_NUMBERS)
            delivery_status[article.url] = result
        except Exception as error:
            print(f"Could not send {article.url}: {error}")
    return {"delivery_status": delivery_status}


def route_after_scrape(state: NewsAgentState) -> str:
    if not state["selected_top_3"]:
        return END
    return "scrape_text"


graph = StateGraph(NewsAgentState)
graph.add_node("scrape", scrape_node)
graph.add_node("scrape_text", scrape_text_node)
graph.add_node("summarize", summarize_node)
graph.add_node("send", send_node)
graph.set_entry_point("scrape")
graph.add_conditional_edges(
    "scrape",
    route_after_scrape,
    {"scrape_text": "scrape_text", END: END}
)
graph.add_edge("scrape_text", "summarize")
graph.add_edge("summarize", "send")
graph.add_edge("send", END)
app = graph.compile()


if __name__ == "__main__":
    setup_table()
    final_state = app.invoke({})
    print("\nDelivery Status:")
    for url, result in final_state["delivery_status"].items():
        print(f"  {url}: {result}")
