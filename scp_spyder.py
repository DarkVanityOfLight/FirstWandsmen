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


def extrude_children(soup):
    """
    params: The soup to extrude
    Extrudes divs of the form
    <div><div><p>foo</p></div></div>
    to
    <p>foo</p>
    """
    changed = True

    while changed:
        divs_to_extrude = soup.find_all("div")

        changed = False

        for div in divs_to_extrude:

            children = [child for child in div.contents if child.name and child.name not in ["br", "hr"]]

            if len(children) == 1 and children[0].name == "div":
                inner_div = children[0]

                div.replace_with(inner_div)
                changed = True

    return soup


def clean(soup):
    logger.debug("Cleaning")

    # Get the body tag
    body = soup.body

    # Find the main content
    main_content = body.find("div", {"id": "page-content"})

    if main_content:
        # Clear the body tag
        soup.clear()
        # Append only the main content back to the body
        soup.append(main_content)

    for data in soup.find_all(class_="content-separator"):
        data.decompose()

    classes_to_find = [
        {"name": "div", "class": "footer-wikiwalk-nav"},
        {"name": "div", "class": "licensebox"},
        {"name": "ul", "class": "creditRate"},
        {"name": "div", "class": "page-rate-widget-box"},
        {"name": "div", "class": "code"},
        {"name": "div", "class": "collection"},
        {"name": "div", "class": "sign"}
    ]

    for item in classes_to_find:
        elements = soup.find_all(item["name"], {"class": item["class"]})
        for element in elements:
            decomposeIf(element)

    div_elements = soup.find_all("div")

    # Delete the footer
    if div_elements:
        div_elements[-1].decompose()

    # Delete styleframes
    for iframe in soup.find_all("iframe"):
        if "interwiki.scpwiki.com/styleFrame.html" in iframe.get("src", ""):
            iframe.decompose()

    # Delete all images and captions
    for image in soup.find_all("div", {"class": "scp-image-block"}):
        image.decompose()

    for risk_class_memo in soup.find_all("a"):
        if risk_class_memo.get("href") and "/classification-committee-memo" in risk_class_memo.get("href"):
            risk_class_memo.decompose()

    # Deal with foldables
    for block in soup.find_all("div", {"class": "collapsible-block-folded"}):
        block.decompose()

    for block in soup.find_all("div", {"class": "collapsible-block-unfolded-link"}):
        block.decompose()

    remove_empty_tags(soup)

    extrude_children(soup)

    # Stomp links
    for link in soup.find_all("a"):
        new_tag = soup.new_tag("p")
        new_tag.string = link.get_text()
        link.replace_with(new_tag)


ADDENDUM_PREFIX = "offset/"


def fetch_addendum(scp_designation, addendum_nr):
    logger.debug(f"Fetching {scp_designation} addendum nr {addendum_nr} at {BASE_URL}{BASE_ARTICLE}{scp_designation}/{ADDENDUM_PREFIX}{addendum_nr}")
    r = requests.get(f"{BASE_URL}{BASE_ARTICLE}{scp_designation}/{ADDENDUM_PREFIX}{addendum_nr}")
    soup = BeautifulSoup(r.text, "html.parser")

    body = soup.body
    main_content = body.find("div", {"id": "page-content"})
    return BeautifulSoup(str(main_content), "html.parser")


def translate_addendum_number(link):
    match = re.search(r'(\d+)/?$', link)
    if match:
        return match.group(1)
    else:
        return None


def expand_addendums(soup, scp_designation):
    logger.debug("Expanding addendums")

    expanded = []
    changed = True

    while changed:
        changed = False

        for link in soup.find_all("a"):
            if link.get("href") and f"{BASE_URL}{BASE_ARTICLE}{scp_designation}/offset" in link.get("href"):
                # Retarded maybe redo
                nr = translate_addendum_number(link.get("href"))
                if nr not in expanded:
                    addendum = fetch_addendum(scp_designation, nr)

                    tag = soup.new_tag("div")
                    tag.append(link.text)
                    tag.append(addendum)
                    link.replaceWith(tag)

                    changed = True
                    expanded.append(nr)

    return soup


def extract_file_name(designation, soup):

    def extract_class_text(div):
        if div:
            if text_soup := div.find("div", {"class": "class-text"}):
                if (text := text_soup.text) and text.lower() != "none":
                    return text

    # Try to extract by default mehtods
    containment_class = extract_class_text(soup.find("div", {"class": "contain-class"}))
    secondary_class = extract_class_text(soup.find("div", {"class": "second-class"}))
    disruption_class = extract_class_text(soup.find("div", {"class": "disrupt-class"}))
    risk_class = extract_class_text(soup.find("div", {"class": "risk-class"}))

    name = f"[SCP-{designation}]"
    any = False

    if containment_class:
        any = True
        name += f" | {containment_class}"

    if secondary_class:
        any = True
        name += f" | {secondary_class}"

    if disruption_class:
        any = True
        name += f" | {disruption_class}"

    if risk_class:
        any = True
        name += f" | {risk_class}"

    # If we couldn't find any classes try alternate modern methods
    if not any:
        classes = set()
        for div in soup.find_all("div", {"class": "class-text"}):
            if (text := div.text) and text.lower() != "none":
                classes.add(text)

        if len(classes) > 0:
            name += " | "
            name += " | ".join(list(classes)[:4])

    # TODO try basic text matching

    return name


if __name__ == "__main__":
    SCP_TO_CRAWL = str(sys.argv[1])
    article = fetch_article(SCP_TO_CRAWL)
    expand_addendums(article, SCP_TO_CRAWL)
    clean(article)

    name = extract_file_name(SCP_TO_CRAWL, article)

    with open(f"Articles/html/{name}.html", "w+") as f:
        f.write(article.prettify())

    with open(f"Articles/md/{name}.md", "w+") as f:
        f.write(html2text(str(article)))
