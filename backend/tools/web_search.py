"""Web search tool using DuckDuckGo."""


def search_web(query: str) -> str:
    try:
        from ddgs import DDGS

        results = []
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=5):
                results.append(f"**{r['title']}**\n{r['href']}\n{r['body']}")

        return "\n\n".join(results) if results else "No results found."
    except Exception as e:
        return f"Search error: {e}"
