"""Whether the person's own words ordered an action, so that they need not be asked again. Only what they said or wrote themselves is looked at,
never what a page, an email or the brain says. When in doubt: not ordered, and then they are asked, as before."""
import difflib, re

_POLITE = r"(?:(?:hey|hi|ok|okay|yes|yeah|please|now|so|just|then|and|jarvis|nova|can you|could you|will you|would you|you can|go ahead and|i want you to|i need you to)[\s,.]+)*"
_THEN = r"(?:[,.;!?]\s*(?:and\s+|then\s+|now\s+|please\s+|also\s+)*|\b(?:and|then)\s+(?:then\s+|also\s+|please\s+|just\s+)*)"
_IT = r"(?:\s+(?:it|this|that|them|these|those|the\s+(?:message|email|mail|reply|post|form|comment|file|files|window|tab|chat)))?(?:\s+(?:now|please|to\s+(?:him|her|them)|for me|jarvis))*\s*(?=[.,!?]|$|\band\b|\bthen\b)"
KINDS = {  # what the button is called, the word that orders it
    "send": (r"\b(?:send|reply|submit|forward)\b", r"send|submit|reply|forward|text|message"),
    "post": (r"\b(?:post|publish|tweet|share|comment)\b", r"post|publish|tweet|share|comment"),
    "delete": (r"\b(?:delete|remove|trash|bin|discard|clear|archive)\b", r"delete|remove|trash|discard|clear|archive"),
    "close": (r"\b(?:close|exit|quit|end|leave)\b", r"close|exit|quit|leave|end"),
    "write": (r"^write$", r"write|type|add|edit|change|put|insert|continue"),
}
HOLD = re.compile(r"\b(?:don.?t|do not|not|never|without|unless|until|before|after|later|wait|ask me|show me|let me (?:see|check|read)|draft|if)\b", re.I)
FINAL = re.compile(r"permanent|for ?ever|empty|erase|format|reset|factory|account|unsubscribe all|all mail|everything|\ball\b|install|uninstall|allow|grant|permission|accept|agree|authori[sz]e|sign ?out|log ?out|block|password|security|privacy|firewall|admin", re.I)
MANY = re.compile(r"\b(?:all|both|each|every|them|these|those|two|three|four|five|six|seven|eight|nine|ten|\d+)\b", re.I)
SEND_IT = re.compile(r"^\s*" + _POLITE + r"(?:(?:press|hit|click|tap)\s+(?:the\s+|on\s+)?(?:enter|send|return)(?:\s+(?:key|button))?|send(?:\s+(?:it|this|that|the message|my message|this message))?)(?:[\s,.]+(?:now|please|jarvis|nova|for me|to claude|in (?:the )?(?:chat|claude)))*[\s.!]*$", re.I)
TAIL = re.compile(r"(?:[,.!?;]?\s+(?:and\s+|then\s+)*(?:press|hit|click)\s+(?:the\s+)?enter(?:\s+(?:key|button))?|[.!?;]\s*(?:and\s+|then\s+|now\s+|please\s+)*send\s+(?:it|this|that))(?:[\s,.]+(?:now|please|jarvis))*[\s.!]*$", re.I)

def _said(verbs, words):
    """The verb as an order: what the sentence opens with, or a later "and send it". Not a word inside a message, such as "write to him, send me the file"."""
    return re.match(r"\s*" + _POLITE + r"(?:" + verbs + r")\b(?!\s+(?:me|us)\b)", words, re.I) or re.search(_THEN + r"(?:" + verbs + r")\b" + _IT, words, re.I)
def _pressed(words, name=r"(?:enter|return)"):
    press = r"(?:press|hit|click|tap|push)\s+(?:on\s+)?(?:the\s+)?"
    return re.match(r"\s*" + _POLITE + press + name + r"\b", words, re.I) or re.search(_THEN + press + name + r"\b", words, re.I)
def _near(a, b): return difflib.SequenceMatcher(None, a, b).ratio() >= 0.72
def _fits(to, words):
    """The person on the screen is the one they named. Without a name ("send it") there is nothing to compare."""
    named = re.findall(r"\b(?:to|text|message|reply to|send|forward to|tell)\s+(?!to\b)([a-z][\w'’]*)", words, re.I)
    named = [n.lower() for n in named if n.lower() not in ("him", "her", "them", "it", "this", "that", "the", "a", "an", "my", "me", "us", "all", "everyone", "message", "email", "mail", "reply", "say", "claude", "now", "please", "these", "those")]
    if not named: return True
    have = [t.lower() for t in re.findall(r"[\w'’]+", to)]
    return any(_near(n, t) for n in named for t in have)
def ordered(words, kind, name="", to="", used=0):
    """kind: send, enter, press, close, write. name: what the button or key is called. used: how many such orders this request has had already."""
    words = " ".join(words.split())
    if not words or HOLD.search(words) or FINAL.search(name): return False
    if used >= (10 if MANY.search(words) else 1): return False
    if kind == "enter":
        if _pressed(words): return _fits(to, words)
        return bool(_said(KINDS["send"][1] + "|post", words)) and _fits(to, words)
    if kind in ("close", "write"): return bool(_said(KINDS[kind][1], words))
    for k, (button, verbs) in KINDS.items():
        if k != "write" and re.search(button, name, re.I) and _said(verbs, words): return _fits(to, words) if k in ("send", "post") else True
    # "Press Save as", "click the blue Start button": the button's own name was said.
    parts = re.findall(r"[\w'’]+", name)
    return bool(parts) and bool(_pressed(words, r"(?:\w+\s+){0,2}?" + r"\W+".join(map(re.escape, parts)))) and _fits(to, words)
def group(kind, name=""):
    """Orders that are one and the same thing: pressing Send and pressing Enter both send."""
    if kind == "enter": return "send"
    return next((("send" if k == "post" else k) for k, (button, _) in KINDS.items() if kind == "press" and re.search(button, name, re.I)), kind + ":" + name.lower() if kind == "press" else kind)
SHOT = re.compile(r"\b(?:screen\s?shots?|(?:picture|photo|image|snap(?:shot)?)s?\s+of\s+(?:my|the|this)?\s*(?:laptop|computer|pc)?.{0,3}\s*(?:screen|desktop|laptop|computer))\b", re.I)
ONLY_SHOT = re.compile(r"^\s*" + _POLITE + r"(?:(?:take|get|grab|send|show|give|share|click)\s+)?(?:me\s+)?(?:a\s+|the\s+|one\s+|another\s+|new\s+)*" + SHOT.pattern + r"(?:\s+of\s+(?:my|the|this)\s+(?:laptop|computer|pc|screen|desktop)(?:\s+screen)?)?(?:[\s,.]+(?:and\s+)?(?:send|share|show)\s+(?:it\s+|that\s+)?(?:to\s+)?(?:me|my phone|my mobile)|\s+(?:to|on)\s+(?:me|my phone|my mobile))?(?:[\s,.]+(?:now|please|jarvis|on my phone|to my phone))*[\s.!?]*$", re.I)
