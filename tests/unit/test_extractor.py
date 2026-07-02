from app.services.extractor import extract_html

HTML = """<html><head><title>Example Page</title><meta name='description' content='Description'><meta name='keywords' content='crawl, search'><meta property='article:tag' content='engineering'><meta property='article:section' content='Technology'><meta property='og:title' content='Example Page'><script type='application/ld+json'>{\"@type\":\"Article\",\"name\":\"A\"}</script></head><body><h1>Heading</h1><p>Hello world</p><a href='/more'>More</a><img src='/a.png' alt='A'></body></html>"""


def test_extracts_searchable_content_and_discovered_links() -> None:
    page = extract_html(HTML, "https://example.com/start")
    assert page.title == "Example Page"
    assert page.meta_description == "Description"
    assert page.headings == [{"level": "h1", "text": "Heading"}]
    assert "Hello world" in page.text_content
    assert page.links == ["https://example.com/more"]
    assert page.structured_data[0]["@type"] == "Article"
    assert page.keywords == ["crawl", "search"]
    assert page.tags == ["engineering"]
    assert page.categories == ["Technology"]
    assert page.metadata["og:title"] == "Example Page"
