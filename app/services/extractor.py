import json
from dataclasses import dataclass, field

from bs4 import BeautifulSoup

from app.services.url_utils import canonicalize_url


@dataclass
class ExtractedPage:
    title: str | None = None
    meta_description: str | None = None
    headings: list[dict] = field(default_factory=list)
    paragraphs: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    categories: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    images: list[dict] = field(default_factory=list)
    links: list[str] = field(default_factory=list)
    structured_data: list[dict] = field(default_factory=list)
    text_content: str = ""


def extract_html(html: str, source_url: str) -> ExtractedPage:
    soup = BeautifulSoup(html, "lxml")
    for element in soup(["script", "style", "noscript", "template"]):
        if element.name != "script" or element.get("type") != "application/ld+json":
            element.decompose()
    page = ExtractedPage()
    page.title = soup.title.get_text(" ", strip=True) if soup.title else None
    description = soup.find("meta", attrs={"name": lambda value: value and value.lower() == "description"})
    page.meta_description = description.get("content", "").strip() or None if description else None
    keywords = soup.find("meta", attrs={"name": lambda value: value and value.lower() == "keywords"})
    page.keywords = [value.strip() for value in (keywords.get("content", "") if keywords else "").split(",") if value.strip()]
    page.tags = [node.get("content", "").strip() for node in soup.find_all("meta", attrs={"property": "article:tag"}) if node.get("content", "").strip()]
    page.categories = [node.get("content", "").strip() for node in soup.find_all("meta", attrs={"property": "article:section"}) if node.get("content", "").strip()]
    page.metadata = {node.get("property"): node.get("content") for node in soup.find_all("meta", property=True, content=True) if node.get("property", "").startswith("og:")}
    page.headings = [{"level": h.name, "text": h.get_text(" ", strip=True)} for h in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"])]
    page.paragraphs = [p.get_text(" ", strip=True) for p in soup.find_all("p") if p.get_text(" ", strip=True)]
    page.images = [{"src": canonicalize_url(img.get("src"), source_url) if img.get("src", "").startswith(("http://", "https://", "/")) else img.get("src"), "alt": img.get("alt", "")} for img in soup.find_all("img", src=True)][:500]
    for anchor in soup.find_all("a", href=True):
        try:
            page.links.append(canonicalize_url(anchor["href"], source_url))
        except ValueError:
            continue
    page.links = sorted(set(page.links))
    for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
        try:
            value = json.loads(script.string or "")
            page.structured_data.extend(value if isinstance(value, list) else [value])
        except json.JSONDecodeError:
            continue
    page.text_content = "\n".join([page.title or "", *(h["text"] for h in page.headings), *page.paragraphs]).strip()
    return page
