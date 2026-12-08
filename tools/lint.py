#!/usr/bin/env python3
"""Static checks for the website, run it before pushing:

    tools/lint.py

It only reads files. It exits with 1 when it finds something.

What it checks:
  - HTML: tags are balanced, no empty <li>, no list inside a <p>, one <h1>,
    one <main>
  - Metadata: language, charset, viewport, canonical and og: tags agree with
    each other and with the path, title and description have a sane length
  - Pictures: a recipe with a picture shows it and uses it as og:image, both
    files exist and are 750x750, there are no pictures without a recipe
  - Links: every internal link, picture, script and stylesheet exists
  - Index: every recipe is listed once, under its category, with its name,
    in alphabetical order
  - sitemap.xml lists every page
  - Text: units (100 g, 1 l, 180ºC, 2,5), common misspellings, repeated words
"""
import glob
import os
import re
import sys
import unicodedata
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://veganosapiens.com/"
NAME = "Vegano sapiens"
FALLBACK_IMAGE = SITE + "img/og.png"
IMAGE_SIZE = 750
# What search results show before cutting the text
MAX_TITLE = 70
MIN_DESCRIPTION = 50
MAX_DESCRIPTION = 160
# Pages that are not meant to be found, so no canonical/og/sitemap for them
UNLISTED = {"404.html"}
# Pages without the usual header and title
NO_H1 = {"rain.html"}

VOID_TAGS = {"meta", "link", "img", "hr", "br", "input", "source"}

# (regex, what to write instead). They run on the visible text only.
TEXT_RULES = [
    # Units: "100 g", "250 ml", "1 l", "2 kg", "22 cm"
    (r"\d+(?:g|gr|grs|kg|ml|cl|l|cm|mm)\b", "missing space between number and unit"),
    (r"\d+\s*(?:gr|grs|gramos?)\b", 'write "g"'),
    (r"\d+\s*(?:kilos?|kilogramos?)\b", 'write "kg"'),
    (r"\d+\s*litros?\b", 'write "l"'),
    (r"\d+\s*(?:mililitros?|cc)\b", 'write "ml"'),
    (r"\d+\s*centímetros?\b", 'write "cm"'),
    (r"\bcm\.", 'write "cm" without the dot'),
    # Temperatures: "180ºC"
    (r"°", 'write "º" (as in 180ºC)'),
    (r"\d\s+º|º\s+[CF]\b", 'write temperatures like "180ºC", without spaces'),
    (r"\d+º(?![CF])", 'write temperatures like "180ºC"'),
    (r"\b\d{2,3}\s?[CF]\b", 'write temperatures like "180ºC"'),
    (r"\d\s*grados\b", 'write temperatures like "180ºC"'),
    # Decimals
    (r"\d\.\d", "use a comma for decimals (2,5)"),
    # Misspellings we have made before, add yours here
    (r"ágave", '"agave" has no accent'),
    (r"\byogurt", 'write "yogur"'),
    (r"\bsólo\b", 'write "solo"'),
    (r"\bó\b", '"o" has no accent'),
    (r"freir|reimos\b", "freír, sofreír, freímos and sofreímos have an accent"),
    (r"\bvertimos\b", 'write "vertemos"'),
    (r"\ba parte\b", 'write "aparte"'),
    (r"\bglass\b", 'write "glas"'),
    (r"\bbowl\b", 'write "bol"'),
    (r"\bcdas?\b|\bcucharitas?\b", 'write "cucharada" or "cucharadita"'),
    (r"\b[Éé]st[aeo]s?\b", '"este", "esta"... have no accent'),
    (r"\b(?:termomix|thermomix)\b", 'write "Thermomix"'),
    (r"\bacuafaba\b", 'write "aquafaba"'),
    (r"\bcarrageenan\b", 'write "carragenato"'),
]
# Repeated words that are fine
REPEATED_OK = {"veggi"}

problems = []


def problem(path, message):
    problems.append(f"{path}: {message}")


def squash(text):
    return re.sub(r"\s+", " ", text).strip()


def sort_key(text):
    """Alphabetical order ignoring case and accents."""
    text = unicodedata.normalize("NFD", text.lower())
    return "".join(c for c in text if not unicodedata.combining(c))


class Page(HTMLParser):
    """Collects what the checks need from one HTML file."""

    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.path = path
        self.stack = []
        self.lang = None
        self.metas = []  # (key, content)
        self.links = []  # <link>: (rel, href)
        self.refs = []  # every href/src/srcset
        self.mains = 0
        self.images = []  # attributes of every <img>
        self.anchors = []  # (href, text, current <h2>)
        self.texts = {"title": [], "h1": [], "h2": []}
        self.text = []  # (line, visible text)
        self.h2 = None
        self.classes = set()
        self._anchor = None
        self._li_text = None
        self._broken = False
        with open(os.path.join(ROOT, path), encoding="utf8") as file:
            self.source = file.read()
        self.feed(self.source)
        self.close()
        if self.stack and not self._broken:
            problem(path, f"unclosed tags: {', '.join(self.stack)}")

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        line = self.getpos()[0]
        self.classes.update((attrs.get("class") or "").split())
        for name in ("href", "src", "srcset"):
            if attrs.get(name):
                self.refs.append((line, attrs[name]))
        if tag == "html":
            self.lang = attrs.get("lang")
        elif tag == "meta":
            key = attrs.get("name") or attrs.get("property") or ("charset" if "charset" in attrs else None)
            self.metas.append((key, attrs.get("content", attrs.get("charset"))))
        elif tag == "link":
            self.links.append((attrs.get("rel"), attrs.get("href")))
        elif tag == "img":
            self.images.append(attrs)
        elif tag == "main":
            self.mains += 1
        elif tag == "a":
            self._anchor = [attrs.get("href"), []]
        elif tag == "li":
            self._li_text = []
        if tag in ("ul", "ol") and "p" in self.stack:
            problem(self.path, f"line {line}: <{tag}> inside a <p>, close the <p> first")
        if tag in self.texts:
            self.texts[tag].append([])
        if tag not in VOID_TAGS:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        line = self.getpos()[0]
        if tag in VOID_TAGS:
            return
        if not self.stack or self.stack[-1] != tag:
            # Only the first one, everything after it would complain too
            if not self._broken:
                problem(self.path, f"line {line}: </{tag}> does not match the open <{self.stack[-1] if self.stack else ''}>")
            self._broken = True
            return
        self.stack.pop()
        if tag == "a" and self._anchor:
            self.anchors.append((self._anchor[0], squash("".join(self._anchor[1])), self.h2))
            self._anchor = None
        elif tag == "li":
            if self._li_text is not None and not squash("".join(self._li_text)):
                problem(self.path, f"line {line}: empty <li>")
            self._li_text = None
        elif tag == "h2":
            self.h2 = squash("".join(self.texts["h2"][-1]))

    def handle_data(self, data):
        if "<" in data and re.search(r"/\w+>|<\w+", data) and "script" not in self.stack:
            problem(self.path, f"line {self.getpos()[0]}: looks like a broken tag: {squash(data)[:40]!r}")
        for tag in self.texts:
            if tag in self.stack:
                self.texts[tag][-1].append(data)
        if self._anchor:
            self._anchor[1].append(data)
        if self._li_text is not None:
            self._li_text.append(data)
        if not {"script", "style", "title"} & set(self.stack):
            self.text.append((self.getpos()[0], data))

    def meta(self, key):
        """The content of a meta tag, complaining unless there is exactly one."""
        found = [content for k, content in self.metas if k == key]
        if len(found) != 1:
            problem(self.path, f'expected one <meta> "{key}", found {len(found)}')
        return found[0] if found else None

    def link(self, rel):
        found = [href for r, href in self.links if r == rel]
        if len(found) != 1:
            problem(self.path, f'expected one <link rel="{rel}">, found {len(found)}')
        return found[0] if found else None

    def only(self, tag):
        return squash("".join(self.texts[tag][0])) if len(self.texts[tag]) == 1 else None


def expect(path, what, actual, expected):
    if actual is not None and actual != expected:
        problem(path, f"{what} is {actual!r}, expected {expected!r}")


def image_size(path):
    try:
        from PIL import Image
    except ImportError:
        return None
    with Image.open(os.path.join(ROOT, path)) as image:
        return image.size


def exists(path):
    return os.path.exists(os.path.join(ROOT, path))


def check_common(page):
    path = page.path
    expect(path, "<html lang>", page.lang or "", "es")
    expect(path, "charset", (page.meta("charset") or "").upper(), "UTF-8")
    expect(path, "viewport", page.meta("viewport"), "width=device-width, initial-scale=1.0")
    page.link("icon")
    if len(page.texts["title"]) != 1:
        problem(path, f"expected one <title>, found {len(page.texts['title'])}")
    h1s = len(page.texts["h1"])
    if h1s != (0 if path in NO_H1 else 1):
        problem(path, f"expected {0 if path in NO_H1 else 1} <h1>, found {h1s}")

    if page.mains != 1:
        problem(path, f"expected one <main> around the content (screen readers jump to it), found {page.mains}")

    title = page.only("title") or ""
    if path == "index.html":
        if not title.startswith(NAME):
            problem(path, f'<title> is {title!r}, expected "{NAME}..."')
    elif not title.endswith(" | " + NAME) or len(title) <= len(NAME) + 3:
        problem(path, f'<title> is {title!r}, expected "... | {NAME}"')
    if len(title) > MAX_TITLE:
        problem(path, f"<title> has {len(title)} characters, search results cut it around {MAX_TITLE}")

    # Internal links and files
    for line, ref in page.refs:
        if ref.startswith("/"):
            target = ref.split("#")[0].split("?")[0].lstrip("/") or "index.html"
            if not exists(target):
                problem(path, f"line {line}: {ref} does not exist")
        elif not re.match(r"https?://", ref):
            problem(path, f"line {line}: {ref!r} should start with / or https://")
    for attrs in page.images:
        if "alt" not in attrs:
            problem(path, f"<img {attrs.get('src')}> has no alt")
        for side in ("width", "height"):
            if not (attrs.get(side) or "").isdigit():
                problem(path, f"<img {attrs.get('src')}> needs a numeric {side} (no px)")

    if path in UNLISTED:
        return

    url = SITE + ("" if path == "index.html" else path)
    expect(path, "canonical", page.link("canonical"), url)
    expect(path, "og:url", page.meta("og:url"), url)
    expect(path, "og:type", page.meta("og:type"), "website")
    expect(path, "og:title", page.meta("og:title"), title)
    description = page.meta("description")
    if description is not None and not MIN_DESCRIPTION <= len(description) <= MAX_DESCRIPTION:
        problem(path, f"description has {len(description)} characters, write between {MIN_DESCRIPTION} and {MAX_DESCRIPTION}")
    if description is not None and description == title:
        problem(path, "description is the same as the title")
    expect(path, "og:description", page.meta("og:description"), description)

    image = page.meta("og:image")
    if image is not None:
        if not image.startswith(SITE):
            problem(path, f"og:image must be an absolute URL starting with {SITE}")
        elif not exists(image[len(SITE):]):
            problem(path, f"og:image {image} does not exist")
        elif image.endswith((".svg", ".webp")):
            problem(path, "og:image should be a jpeg or png, link previews do not always show svg or webp")


def check_recipe(page):
    path = page.path
    if not re.fullmatch(r"recetas/[a-z0-9_]+/[a-z0-9_]+\.html", path):
        problem(path, "file names only use a-z, 0-9 and _")
    name = page.only("h1")
    if not name:
        return
    for section in ("recipe", "ingredients", "instructions"):
        if section not in page.classes:
            problem(path, f'no element with class="{section}"')

    base = "img/" + path[: -len(".html")]
    webp, jpeg = base + ".webp", base + ".jpeg"
    shown = [attrs for attrs in page.images if "/img/recetas/" in (attrs.get("src") or "")]
    if exists(webp) or exists(jpeg):
        for file in (webp, jpeg):
            if not exists(file):
                problem(path, f"{file} is missing (tools/recipe_image.py creates both)")
            elif image_size(file) not in (None, (IMAGE_SIZE, IMAGE_SIZE)):
                problem(path, f"{file} is {image_size(file)}, expected {IMAGE_SIZE}x{IMAGE_SIZE}")
        expect(path, "og:image", page.meta("og:image"), SITE + jpeg)
        if len(shown) != 1:
            problem(path, f"has a picture ({webp}) but the page does not show it")
        else:
            expect(path, "picture src", shown[0].get("src"), "/" + webp)
            expect(path, "picture alt", shown[0].get("alt"), name)
            expect(path, "picture width", shown[0].get("width"), str(IMAGE_SIZE))
            expect(path, "picture height", shown[0].get("height"), str(IMAGE_SIZE))
    else:
        expect(path, "og:image", page.meta("og:image"), FALLBACK_IMAGE)
        if shown:
            problem(path, f"shows {shown[0].get('src')} but {webp} does not exist")


def check_text(page):
    for line, text in page.text:
        for rule, advice in TEXT_RULES:
            for match in re.finditer(rule, text):
                problem(page.path, f"line {line}: {match.group(0)!r}: {advice}")
        # Repeated words, also across lines ("de de")
        words = re.findall(r"[^\W\d_]+|[^\w\s]", text)
        for a, b in zip(words, words[1:]):
            if a.lower() == b.lower() and a.isalpha() and len(a) > 1 and a.lower() not in REPEATED_OK:
                problem(page.path, f'line {line}: repeated word "{a} {b}"')


def check_index(index, recipes):
    listed = {}
    sections = {}
    for href, text, section in index.anchors:
        if not (href or "").startswith("/recetas/"):
            continue
        path = href.lstrip("/")
        if path in listed:
            problem("index.html", f"{href} is listed twice")
        listed[path] = text
        sections.setdefault(section, []).append(text)
        category = path.split("/")[1]
        if sort_key(section or "") != category:
            problem("index.html", f"{href} is under {section!r}, expected the {category!r} section")
        if path in recipes:
            name = recipes[path].only("h1")
            if name and name != text:
                problem("index.html", f"{href} is listed as {text!r} but its <h1> is {name!r}")
    for path in sorted(set(recipes) - set(listed)):
        problem("index.html", f"{path} is not listed")
    for section, names in sections.items():
        for before, after in zip(names, names[1:]):
            if sort_key(before) > sort_key(after):
                problem("index.html", f"{section}: {after!r} should go before {before!r}")


def check_sitemap(pages):
    if not exists("sitemap.xml"):
        return problem("sitemap.xml", "missing")
    with open(os.path.join(ROOT, "sitemap.xml"), encoding="utf8") as file:
        urls = re.findall(r"<loc>(.*?)</loc>", file.read())
    expected = {SITE + ("" if path == "index.html" else path) for path in pages if path not in UNLISTED}
    for url in sorted(expected - set(urls)):
        problem("sitemap.xml", f"{url} is missing")
    for url in sorted(set(urls) - expected):
        problem("sitemap.xml", f"{url} does not exist")
    if len(urls) != len(set(urls)):
        problem("sitemap.xml", "has repeated URLs")


def check_pictures(recipes):
    for file in sorted(glob.glob("img/recetas/**/*.*", root_dir=ROOT, recursive=True)):
        base, extension = os.path.splitext(file)
        if extension == ".md":
            continue
        if extension not in (".webp", ".jpeg"):
            problem(file, "pictures are .webp and .jpeg (see tools/recipe_image.py)")
        elif base[len("img/"):] + ".html" not in recipes:
            problem(file, "there is no recipe with this name")


def main():
    paths = sorted(glob.glob("**/*.html", root_dir=ROOT, recursive=True))
    pages = {path: Page(path) for path in paths}
    recipes = {path: page for path, page in pages.items() if path.startswith("recetas/")}

    for page in pages.values():
        check_common(page)
        check_text(page)
    for page in recipes.values():
        check_recipe(page)
    check_index(pages["index.html"], recipes)
    check_sitemap(pages)
    check_pictures(recipes)

    for line in problems:
        print(line)
    print(f"{len(pages)} pages checked, {len(problems)} problem{'' if len(problems) == 1 else 's'}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
