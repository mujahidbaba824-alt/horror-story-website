"""Find, read and save openly licensed horror stories from the Creepypasta Wiki, and remember the used ones.

  stories.py search "night shift" "gas station stranger" [--min 900] [--max 5000] [--include-used]
  stories.py read "Page title"
  stories.py save OUTDIR "First" "Second" "Third" [--theme "night shift"] [--allow-used]
  stories.py used | mark "Title" URL | forget "Title"
"""
import argparse, datetime, html, json, os, re, sys, time, urllib.parse, urllib.request
from html.parser import HTMLParser

SITE = "https://creepypasta.fandom.com"
LOG = os.path.join(os.path.expanduser("~"), ".claude", "horror-story-website", "used-stories.json")
# Series parts, poems, game or famous-monster spin-offs and adult pages do not fit this channel
SKIP = {"NSFW", "Poetry", "Micropasta", "Reddit Pastas", "Holders", "Troll Pasta", "Memes", "Pokémon",
        "Video Games", "Lost Episodes", "Ritual", "Theory", "Banned In CP", "Marked for Review"}
LICENCE = "CC BY-SA 4.0"
LICENCE_URL = "https://creativecommons.org/licenses/by-sa/4.0/"


def api(**k):
    k.update(format="json", formatversion=2)
    req = urllib.request.Request(f"{SITE}/api.php?{urllib.parse.urlencode(k)}", headers={"User-Agent": "story-finder/1.0"})
    for n in range(3):
        try:
            time.sleep(0.3)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:
            err = e
            time.sleep(2 * (n + 1))
    sys.exit(f"The story site did not answer: {err}")


def key(t):
    return re.sub(r"\W+", " ", t.lower()).strip()


def used():
    if not os.path.exists(LOG):
        return []
    with open(LOG, encoding="utf-8") as f:
        return json.load(f)


def write_used(rows):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG + ".tmp", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    os.replace(LOG + ".tmp", LOG)


def licence(wikitext):
    """Return the author if the page says a wiki member wrote it and leaves it under CC BY-SA, else None."""
    tpl = re.findall(r"\{\{\s*(by-user|by)\s*\|([^{}]*)\}\}", wikitext, re.I)
    if len(tpl) != 1 or re.search(r"\{\{\s*(by-reddituser|copyright|permission|fairuse|no license)", wikitext, re.I):
        return None
    name, args = tpl[0][0].lower(), [a.strip() for a in tpl[0][1].split("|")]
    named = dict((x.strip().lower() for x in a.split("=", 1)) for a in args if "=" in a)
    pos = [a for a in args if "=" not in a and a]
    if name == "by" and named.get("user") != "yes":
        return None
    if named.get("license", "cc-by-sa") != "cc-by-sa" or not pos:
        return None
    if re.search(r"(do not|don't|not) (narrate|read|use|repost|copy)|without (my|the author'?s?) permission|all rights reserved",
                 wikitext, re.I):
        return None
    return pos[-1]


def pages(titles):
    out = []
    for i in range(0, len(titles), 20):
        d = api(action="query", prop="revisions|categories|info", titles="|".join(titles[i:i + 20]), rvprop="content|ids",
                rvslots="main", cllimit="max", inprop="url", redirects=1)
        for p in d.get("query", {}).get("pages", []):
            if p.get("missing") or not p.get("revisions"):
                continue
            r = p["revisions"][0]
            out.append(dict(title=p["title"], url=p["fullurl"], rev=r["revid"], wiki=r["slots"]["main"]["content"],
                            cats=[c["title"].split(":", 1)[1] for c in p.get("categories", [])]))
    return out


class Text(HTMLParser):
    DROP = {"table", "script", "style", "figure", "aside", "sup", "audio"}
    VOID = {"br", "img", "hr", "input", "meta", "link", "wbr", "source"}

    def __init__(self):
        super().__init__()
        self.out, self.stack = [], []

    def handle_starttag(self, tag, attrs):
        cls = dict(attrs).get("class") or ""
        if tag == "br":
            self.out.append("\n")
        elif tag == "hr":
            self.out.append("\n\n")
        if tag not in self.VOID:
            self.stack.append((tag, tag in self.DROP or bool(re.search(r"\b(toc|mw-editsection|navbox)\b", cls))))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break
        if tag in ("p", "div", "li", "h1", "h2", "h3", "h4", "blockquote", "dd"):
            self.out.append("\n\n")

    def handle_data(self, d):
        if not any(x[1] for x in self.stack):
            self.out.append(d)


def story_text(rev):
    d = api(action="parse", oldid=rev, prop="text", disableeditsection=1)
    t = Text()
    t.feed(d["parse"]["text"])
    s = html.unescape("".join(t.out)).replace("\xa0", " ")
    s = re.split(r"\n\s*(?:Written by|Credited to)\s", s)[0]
    s = re.sub(r"(?m)^\s*(Narrations?|Videos?|Audio)\s*$", "", s)
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]+\n", "\n", s)).strip()


def get(title):
    p = pages([title])
    if not p:
        sys.exit(f"Not found: {title}")
    p = p[0]
    p["author"] = licence(p["wiki"])
    return p


def search(a):
    seen, hits = {key(r["title"]) for r in used()}, {}
    for q in a.queries:
        d = api(action="query", list="search", srsearch=q, srnamespace=0, srlimit=50, srprop="wordcount")
        for x in d["query"]["search"]:
            hits.setdefault(x["title"], [x["wordcount"], 0])[1] += 1
    todo = [t for t, (n, _) in hits.items() if a.min <= n <= a.max]
    rows, skipped, old = [], 0, 0
    for p in pages(todo):
        author = licence(p["wiki"])
        if not author or SKIP & set(p["cats"]) or re.search(r"\b(part|chapter|vol)\b|/|\bpt\b", p["title"], re.I):
            skipped += 1
            continue
        if key(p["title"]) in seen and not a.include_used:
            old += 1
            continue
        w = hits.get(p["title"], [len(p["wiki"].split()), 1])
        first = len(re.findall(r"\b(I|my|me)\b", p["wiki"])) / max(1, len(p["wiki"].split())) > 0.03
        prized = {"PotM", "Suggested Reading", "Spotlighted Pastas", "Contest Winner"} & set(p["cats"])
        rows.append((bool(prized), first, w[1], w[0], p, author))
    rows.sort(key=lambda r: r[:3], reverse=True)
    for prized, first, _, n, p, author in rows[:a.limit]:
        star = "* " if prized else "  "
        print(f"{star}{p['title']} | {n} words | {'first person' if first else 'third person'} | {author} | "
              f"{', '.join(p['cats'][:5])}")
    print(f"\n{len(rows)} usable, {skipped} left out (licence, series or type), {old} already used. * = picked out by the wiki")


def save(a):
    rows, items = used(), []
    seen = {key(r["title"]) for r in rows}
    for t in a.titles:
        p = get(t)
        if not p["author"]:
            sys.exit(f"'{t}' has no clear open licence from its author, choose another. Nothing saved.")
        if key(p["title"]) in seen and not a.allow_used:
            sys.exit(f"'{p['title']}' was used before, choose another (--allow-used only if the user asks). Nothing saved.")
        p["text"] = story_text(p["rev"])
        if len(p["text"].split()) < 200:
            sys.exit(f"'{t}' came back almost empty, choose another. Nothing saved.")
        items.append(p)
    if len({key(p["title"]) for p in items}) != len(items):
        sys.exit("The same story is listed twice. Nothing saved.")
    os.makedirs(a.outdir, exist_ok=True)
    target = os.path.join(a.outdir, "source.md")
    if os.path.exists(target):
        sys.exit(f"{target} exists already, use a new folder. Nothing saved.")
    credit = ["These stories are fiction, retold and adapted from:"]
    with open(target, "w", encoding="utf-8", newline="\n") as f:
        for i, p in enumerate(items, 1):
            f.write(f"## Story {i}\n\n<!-- {p['title']} by {p['author']} | {p['url']} | {LICENCE} -->\n\n{p['text']}\n\n")
            credit.append(f'{i}. "{p["title"]}" by {p["author"]} - {p["url"]}')
            print(f"Story {i}: {p['title']}, {len(p['text'].split())} words, by {p['author']}, {p['url']}")
    credit += [f"Originals licensed under {LICENCE}: {LICENCE_URL}",
               f"Changes: rewritten, reordered and narrated. This adaptation is shared under {LICENCE}."]
    with open(os.path.join(a.outdir, "credits.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(credit) + "\n")
    today = datetime.date.today().isoformat()
    for p in items:
        if key(p["title"]) not in seen:
            rows.append(dict(title=p["title"], author=p["author"], url=p["url"], theme=a.theme, date=today))
    write_used(rows)
    print(f"Saved {target} and credits.txt. Marked as used.")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("search")
    s.add_argument("queries", nargs="+")
    s.add_argument("--min", type=int, default=900)
    s.add_argument("--max", type=int, default=5000)
    s.add_argument("--limit", type=int, default=25)
    s.add_argument("--include-used", action="store_true")
    s = sp.add_parser("read")
    s.add_argument("title")
    s = sp.add_parser("save")
    s.add_argument("outdir")
    s.add_argument("titles", nargs="+")
    s.add_argument("--theme", default="")
    s.add_argument("--allow-used", action="store_true")
    sp.add_parser("used")
    s = sp.add_parser("mark")
    s.add_argument("title")
    s.add_argument("url")
    s.add_argument("--theme", default="")
    s = sp.add_parser("forget")
    s.add_argument("title")
    a = ap.parse_args()
    if a.cmd == "search":
        search(a)
    elif a.cmd == "save":
        save(a)
    elif a.cmd == "read":
        p = get(a.title)
        print(f"{p['title']} | author: {p['author'] or 'NO CLEAR LICENCE, do not use'} | {p['url']}\n\n{story_text(p['rev'])}")
    elif a.cmd == "used":
        for r in used():
            print(f"{r['date']} | {r['title']} | {r.get('theme', '')} | {r['url']}")
        print(f"{len(used())} used")
    elif a.cmd == "mark":
        rows = used()
        if any(key(r["title"]) == key(a.title) or r["url"] == a.url for r in rows):
            sys.exit("USED BEFORE")
        write_used(rows + [dict(title=a.title, author="", url=a.url, theme=a.theme, date=datetime.date.today().isoformat())])
        print("Marked")
    elif a.cmd == "forget":
        rows = used()
        left = [r for r in rows if key(r["title"]) != key(a.title)]
        write_used(left)
        print(f"Removed {len(rows) - len(left)}")


if __name__ == "__main__":
    main()
