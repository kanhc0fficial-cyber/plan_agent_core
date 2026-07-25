import re

URL_RE = re.compile(r"https?://\S+")
UUID_RE = re.compile(
    r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[1-5][0-9a-fA-F]{3}-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}\b"
)
MARKDOWN_RE = re.compile(r"(^|\n)\s*(?:[-*+] |\d+[.)] )|[*_`#>|]", re.MULTILINE)


class RenderedResponse(tuple):
    __slots__ = ()

    @property
    def text(self) -> str:
        return self[0]

    @property
    def speech_text(self) -> str:
        return self[1]


def render_response(text: str, channel: str) -> RenderedResponse:
    clean = URL_RE.sub("", text)
    clean = UUID_RE.sub("", clean)
    clean = MARKDOWN_RE.sub(lambda match: "\n" if "\n" in match.group(0) else "", clean)
    clean = re.sub(r"\s*\n\s*", "，", clean)
    clean = re.sub(r"，{2,}", "，", clean).strip(" ，")
    if clean and clean[-1] not in "。！？.!?":
        clean += "。"
    if channel in {"voice", "phone"} and len(clean) > 500:
        clean = clean[:497].rstrip("，。") + "。"
    return RenderedResponse((text, clean))
