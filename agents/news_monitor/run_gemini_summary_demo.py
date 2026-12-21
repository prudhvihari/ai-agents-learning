from agents.news_monitor.scrape_page import run_news_pipeline


if __name__ == "__main__":
    run_news_pipeline(summary_backend="gemini")
