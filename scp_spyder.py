import requests
from bs4 import BeautifulSoup
from html2text import html2text
import re
import logging
import sys

logger = logging.getLogger(__name__)
logging.basicConfig(stream=sys.stdout, level=logging.DEBUG)

# https://scp-wiki.wikidot.com/scp-005

BASE_URL = "https://scp-wiki.wikidot.com/"
BASE_ARTICLE = "scp-"


def fetch_article(designation: int | str):
    r = requests.get(BASE_URL + BASE_ARTICLE + str(designation))
    return BeautifulSoup(r.text, "html.parser")


def decomposeIf(soup):
    if soup:
        soup.decompose()


def remove_empty_tags(soup):
    empty_tags = soup.find_all(lambda tag: (tag.name not in ['br', 'hr']) and (not tag.text.strip()))
    while empty_tags:
        for tag in empty_tags:
            tag.decompose()
        empty_tags = soup.find_all(lambda tag: (tag.name not in ['br', 'hr']) and not tag.text.strip())

    return soup


def clean(soup):
    logger.debug("Cleaning")

    body = soup.body

    main_content = body.find("div", {"id": "page-content"})

    for data in main_content.find_all(class_="content-separator"):
        data.decompose()

    decomposeIf(main_content.find("div", {"class": "footer-wikiwalk-nav"}))
    decomposeIf(main_content.find("div", {"class": "licensebox"}))
    decomposeIf(main_content.find("ul", {"class": "creditRate"}))
    decomposeIf(main_content.find("div", {"class": "page-rate-widget-box"}))
    decomposeIf(main_content.find("div", {"class": "code"}))

    div_elements = main_content.find_all("div")

    # Delete the footer
    if div_elements:
        div_elements[-1].decompose()

    # Delete styleframes
    for iframe in main_content.find_all("iframe"):
        if "interwiki.scpwiki.com/styleFrame.html" in iframe.get("src", ""):
            iframe.decompose()

    # Delete all images and captions
    for image in main_content.find_all("div", {"class": "scp-image-block"}):
        image.decompose()

    for risk_class_memo in main_content.find_all("a"):
        if "/classification-committee-memo" in risk_class_memo.get("href"):
            risk_class_memo.decompose()

    # Deal with foldables
    for block in main_content.find_all("div", {"class": "collapsible-block-folded"}):
        block.decompose()

    for block in main_content.find_all("div", {"class": "collapsible-block-unfolded-link"}):
        block.decompose()

    main_content = remove_empty_tags(main_content)

    return BeautifulSoup(str(main_content), "html.parser")


ADDENDUM_PREFIX = "offset/"


def fetch_addendum(scp_designation, addendum_nr):
    logger.debug(f"Fetching {scp_designation} addendum nr {addendum_nr} at {BASE_URL}{BASE_ARTICLE}{scp_designation}/{ADDENDUM_PREFIX}{addendum_nr}")
    r = requests.get(f"{BASE_URL}{BASE_ARTICLE}{scp_designation}/{ADDENDUM_PREFIX}{addendum_nr}")
    return BeautifulSoup(r.text, "html.parser")


def translate_addendum_number(link):
    match = re.search(r'(\d+)/?$', link)
    if match:
        return match.group(1)
    else:
        return None


def expand_addendums(soup, scp_designation):
    logger.debug("Expanding addendums")
    for link in soup.find_all("a"):
        if f"{BASE_URL}{BASE_ARTICLE}{scp_designation}/offset" in link.get("href"):
            # Retarded maybe redo
            nr = translate_addendum_number(link.get("href"))
            addendum = fetch_addendum(scp_designation, nr)

            addendum = clean(addendum)

            tag = soup.new_tag("div")
            tag.append(link.text)
            tag.append(addendum)
            link.replaceWith(tag)

    return soup


if __name__ == "__main__":
    cleaned = clean(fetch_article("8000"))

    with open("out.html", "w+") as f:
        f.write(cleaned.prettify())

    with open("out.md", "w+") as f:
        f.write(html2text(str(cleaned)))
