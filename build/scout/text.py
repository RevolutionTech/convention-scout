import html
import re

PEOPLE_SEPARATORS = r"[/,&+]"


def split_people(text):
    return [person.strip() for person in re.split(PEOPLE_SEPARATORS, text or "") if person.strip()]


def html_to_text(markup):
    text = re.sub(r"<br\s*/?>|</p>|</li>", "\n", markup or "", flags=re.I)
    text = html.unescape(re.sub(r"<[^>]+>", "", text))
    paragraphs = [re.sub(r"[ \t]+", " ", p).strip() for p in text.split("\n")]
    return "\n\n".join(p for p in paragraphs if p)


def normalize_company(name):
    name = re.sub(r"\(.*?\)", "", name.lower())
    name = re.sub(r"\b(llc|inc|ltd|corp|co|sp\. z o\.o\.|the|games?|gaming|publishing|studios?|entertainment|press|usa)\b", "", name)
    return re.sub(r"[^a-z0-9]", "", name)
