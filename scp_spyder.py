import requests
from bs4 import BeautifulSoup
from html2text import html2text
import re
import logging
import sys
from argparse import ArgumentParser
from pathlib import Path
from urllib.parse import urljoin, urlparse

logger = logging.getLogger(__name__)

# https://scp-wiki.wikidot.com/scp-005

BASE_URL = "https://scp-wiki.wikidot.com/"
BASE_ARTICLE = "scp-"
DEFAULT_OUTPUT_DIR = Path("Articles")
HTML_DIR = "html"
MARKDOWN_DIR = "md"
MEDIA_DIR = "media"
CLASS_BLOCKS = [
    {
        "container_classes": ("contain-class", "containment-class"),
        "slug_prefixes": ("contain-", "containment-"),
    },
    {
        "container_classes": ("second-class", "secondary-class"),
        "slug_prefixes": ("secondary-",),
    },
    {
        "container_classes": ("disrupt-class", "disruption-class"),
        "slug_prefixes": ("disrupt-", "disruption-"),
    },
    {
        "container_classes": ("risk-class",),
        "slug_prefixes": ("risk-",),
    },
]
CLASS_SLUGS = {
    "safe": "Safe",
    "euclid": "Euclid",
    "keter": "Keter",
    "thaumiel": "Thaumiel",
    "apollyon": "Apollyon",
    "archon": "Archon",
    "ticonderoga": "Ticonderoga",
    "neutralized": "Neutralized",
    "explained": "Explained",
    "pending": "Pending",
    "esoteric": "Esoteric",
    "notice": "Notice",
    "caution": "Caution",
    "warning": "Warning",
    "danger": "Danger",
    "critical": "Critical",
    "dark": "Dark",
    "vlam": "Vlam",
    "keneq": "Keneq",
    "ekhi": "Ekhi",
    "amida": "Amida",
}


def fetch_article(designation: int | str):
    r = requests.get(BASE_URL + BASE_ARTICLE + str(designation))
    return BeautifulSoup(r.text, "html.parser")


def decomposeIf(soup):
    if soup:
        soup.decompose()


def remove_empty_tags(soup):
    keep_empty_tags = ["br", "hr", "img", "iframe", "embed", "source", "audio", "video"]
    empty_tags = soup.find_all(lambda tag: (tag.name not in keep_empty_tags) and (not tag.text.strip()))
    while empty_tags:
        for tag in empty_tags:
            tag.decompose()
        empty_tags = soup.find_all(lambda tag: (tag.name not in keep_empty_tags) and not tag.text.strip())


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


def media_filename_from_url(url, index):
    path = urlparse(url).path
    name = Path(path).name

    if not name:
        name = f"media-{index}"

    name = re.sub(r"[^A-Za-z0-9._-]", "_", name)
    return f"{index}-{name}"


def download_media(url, media_dir, index):
    media_dir.mkdir(parents=True, exist_ok=True)
    path = media_dir / media_filename_from_url(url, index)

    logger.debug(f"Downloading media {url} to {path}")
    response = requests.get(url)
    response.raise_for_status()
    path.write_bytes(response.content)

    return path


def media_caption(image_block):
    captions = image_block.find_all(class_=re.compile(r"(caption|credit)", re.IGNORECASE))
    caption_parts = [
        caption.get_text(" ", strip=True)
        for caption in captions
        if caption.get_text(" ", strip=True)
    ]

    if caption_parts:
        return " ".join(caption_parts)

    text = image_block.get_text(" ", strip=True)
    return text or None


def media_src(tag):
    if tag.get("src"):
        return tag.get("src")

    source = tag.find("source", src=True)
    if source:
        return source.get("src")

    return None


def media_label(tag):
    alt = tag.get("alt")
    title = tag.get("title")

    if alt:
        return alt

    if title:
        return title

    return tag.name.upper()


def replace_media_with_figure(soup, image_block, src, caption):
    figure = soup.new_tag("figure")
    figure["data-spyder-media"] = "preserved"
    img = soup.new_tag("img", src=src)

    if caption:
        img["alt"] = caption

    figure.append(img)

    if caption:
        figcaption = soup.new_tag("figcaption")
        figcaption.string = caption
        figure.append(figcaption)

    image_block.replace_with(figure)


def replace_media_with_link(soup, image_block, src, caption):
    replacement = soup.new_tag("p")
    label = caption or "Embedded media"
    replacement.string = f"[Media: {label}] {src}"
    image_block.replace_with(replacement)


def replace_generic_media_with_link(soup, media, src, label):
    text = f"[Media: {label}] {src}"

    if media.parent and media.parent.name == "p":
        media.replace_with(soup.new_string(text))
        return

    replacement = soup.new_tag("p")
    replacement.string = text
    media.replace_with(replacement)


def clean_media(soup, media_mode, designation, output_dir):
    media_subdir = f"scp-{designation}"

    for iframe in soup.find_all("iframe"):
        if "interwiki.scpwiki.com/styleFrame.html" in iframe.get("src", ""):
            iframe.decompose()

    for index, image_block in enumerate(soup.find_all("div", {"class": "scp-image-block"}), start=1):
        image = image_block.find("img")

        if media_mode == "remove" or not image or not image.get("src"):
            image_block.decompose()
            continue

        src = urljoin(BASE_URL, image.get("src"))
        caption = media_caption(image_block)

        if media_mode == "download":
            media_dir = output_dir / MEDIA_DIR / media_subdir
            media_path = download_media(src, media_dir, index)
            src = str(Path("..") / MEDIA_DIR / media_subdir / media_path.name)
            replace_media_with_figure(soup, image_block, src, caption)
        elif media_mode == "links":
            replace_media_with_link(soup, image_block, src, caption)

    generic_media = soup.find_all(["img", "iframe", "embed", "video", "audio"])
    for index, media in enumerate(generic_media, start=1):
        if media.find_parent("figure", {"data-spyder-media": "preserved"}):
            continue

        src = media_src(media)

        if media_mode == "remove" or not src:
            media.decompose()
            continue

        src = urljoin(BASE_URL, src)
        label = media_label(media)

        if media_mode == "download":
            media_dir = output_dir / MEDIA_DIR / media_subdir
            media_path = download_media(src, media_dir, index)
            src = str(Path("..") / MEDIA_DIR / media_subdir / media_path.name)

        replace_generic_media_with_link(soup, media, src, label)

    for figure in soup.find_all("figure", {"data-spyder-media": "preserved"}):
        del figure["data-spyder-media"]


def clean(soup, media_mode="remove", designation=None, output_dir=DEFAULT_OUTPUT_DIR):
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

    clean_media(soup, media_mode, designation, output_dir)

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

    # Keep link text inline. Replacing links with paragraph tags creates nested
    # paragraphs, which html2text renders as unintended blank lines.
    for link in soup.find_all("a"):
        link.replace_with(soup.new_string(link.get_text()))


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


def normalize_class_text(text):
    text = re.sub(r"\s+", " ", text or "").strip()
    text = text.strip(":;-|/[]()")

    text = re.sub(
        r"^(object|containment|secondary|disruption|risk)\s+class\s*:?\s*",
        "",
        text,
        flags=re.IGNORECASE,
    )

    if not text or text.lower() in {"none", "n/a", "na", "unknown"}:
        return None

    return text


def append_unique(items, item):
    normalized = normalize_class_text(item)

    if not normalized:
        return

    if normalized.lower() not in {existing.lower() for existing in items}:
        items.append(normalized)


def class_names(tag):
    names = tag.get("class", [])
    return names if isinstance(names, list) else names.split()


def extract_class_text_from_container(container):
    if not container:
        return None

    class_text = container.find(class_="class-text")
    if class_text:
        return normalize_class_text(class_text.get_text(" ", strip=True))

    direct_text = " ".join(
        child.strip()
        for child in container.find_all(string=True, recursive=False)
        if child.strip()
    )
    return normalize_class_text(direct_text)


def extract_acs_classes(soup):
    classes = []

    for block in CLASS_BLOCKS:
        container = soup.find(
            lambda tag: tag.name
            and any(name in class_names(tag) for name in block["container_classes"])
        )
        append_unique(classes, extract_class_text_from_container(container))

    for text in soup.find_all(class_="class-text"):
        append_unique(classes, text.get_text(" ", strip=True))

    return classes


def extract_class_slugs(soup):
    classes = []
    container_class_names = {
        name
        for block in CLASS_BLOCKS
        for name in block["container_classes"]
    }

    for tag in soup.find_all(True):
        for name in class_names(tag):
            if name in container_class_names:
                continue

            for block in CLASS_BLOCKS:
                for prefix in block["slug_prefixes"]:
                    if name.startswith(prefix):
                        slug = name.removeprefix(prefix).strip("-_")
                        if not slug or slug == "class":
                            continue

                        append_unique(classes, CLASS_SLUGS.get(slug, slug.replace("-", " ").title()))

    return classes


def extract_class_from_label_text(text):
    match = re.search(
        r"(?:object|containment|secondary|disruption|risk)\s+class\s*:?\s*(.+)",
        text,
        flags=re.IGNORECASE,
    )

    if not match:
        return None

    value = match.group(1)
    value = re.split(
        r"\b(?:special containment procedures|description|addendum)\b",
        value,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0]
    return normalize_class_text(value)


def extract_classic_object_class(soup):
    for strong in soup.find_all(["strong", "b"]):
        label = strong.get_text(" ", strip=True)
        if re.fullmatch(r"object\s+class\s*:?", label, flags=re.IGNORECASE):
            parent = strong.parent

            if parent:
                text = parent.get_text(" ", strip=True)
                return extract_class_from_label_text(text)

    for tag in soup.find_all(["p", "li", "div"]):
        if class_text := extract_class_from_label_text(tag.get_text(" ", strip=True)):
            return class_text

    return None


def extract_classes(soup):
    classes = []

    for class_text in extract_acs_classes(soup):
        append_unique(classes, class_text)

    append_unique(classes, extract_classic_object_class(soup))

    for class_text in extract_class_slugs(soup):
        append_unique(classes, class_text)

    return classes[:4]


def extract_file_name(designation, soup):

    name = f"[SCP-{designation}]"
    classes = extract_classes(soup)

    if classes:
        name += " | "
        name += " | ".join(classes)

    return name


def fetch_and_clean_article(designation: int | str, media_mode="remove", output_dir=DEFAULT_OUTPUT_DIR):
    article = fetch_article(designation)
    expand_addendums(article, designation)
    clean(article, media_mode, designation, output_dir)
    return article


def write_article(designation: int | str, output_dir: Path, formats: list[str], media_mode="remove"):
    article = fetch_and_clean_article(designation, media_mode, output_dir)
    name = extract_file_name(designation, article)
    written = []

    if "html" in formats:
        html_dir = output_dir / HTML_DIR
        html_dir.mkdir(parents=True, exist_ok=True)
        html_path = html_dir / f"{name}.html"
        html_path.write_text(article.prettify(), encoding="utf-8")
        written.append(html_path)

    if "md" in formats:
        markdown_dir = output_dir / MARKDOWN_DIR
        markdown_dir.mkdir(parents=True, exist_ok=True)
        markdown_path = markdown_dir / f"{name}.md"
        markdown_path.write_text(html2text(str(article)), encoding="utf-8")
        written.append(markdown_path)

    return written


def parse_args(argv=None):
    parser = ArgumentParser(
        prog="scp-spyder",
        description="Fetch SCP wiki articles and save cleaned HTML and Markdown copies.",
    )
    parser.add_argument(
        "designations",
        nargs="+",
        help="SCP designations to fetch, such as 005 or 173.",
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help=f"Directory for saved articles. Defaults to {DEFAULT_OUTPUT_DIR}.",
    )
    parser.add_argument(
        "-f",
        "--format",
        choices=("html", "md", "both"),
        default="both",
        help="Output format to write. Defaults to both.",
    )
    parser.add_argument(
        "--media",
        choices=("remove", "links", "download"),
        default="remove",
        help="How to handle embedded media. Defaults to remove.",
    )
    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="Only print errors.",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Print debug logs.",
    )
    return parser.parse_args(argv)


def configure_logging(args):
    level = logging.ERROR if args.quiet else logging.INFO

    if args.verbose:
        level = logging.DEBUG

    logging.basicConfig(stream=sys.stdout, level=level)


def main(argv=None):
    args = parse_args(argv)
    configure_logging(args)

    formats = ["html", "md"] if args.format == "both" else [args.format]

    for designation in args.designations:
        written = write_article(designation, args.output_dir, formats, args.media)
        for path in written:
            print(path)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
