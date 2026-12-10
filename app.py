import argparse
import json
import re
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, quote, urlencode, urlsplit
from urllib.request import urlopen
from itertools import zip_longest

PUBLIC = Path(__file__).resolve().parent / "public"
SEARCH_URL = "https://api.bsky.app/xrpc/app.bsky.feed.searchPosts"

RESPONSES = (
    (
        r"\b(grief|passed away|lost my (?:mom|dad|mother|father|parent)|bereave\w*)\b",
        "Sensitive context",
        "I'm sorry for your loss. Thank you for sharing this. "
        "Wishing you and your family support in the days ahead.",
    ),
    (
        r"\b(newborn|new baby|welcomed (?:our|a) baby|became a (?:mom|dad|parent))\b",
        "New baby",
        "Congratulations on welcoming your baby! "
        "I hope everyone is getting a little time to rest and settle in.",
    ),
    (
        r"\b(saving for|save for|hoping to buy|looking to buy)\b.{0,45}\b(first home|house)\b",
        "Home planning",
        "Saving for a place can be a long process. "
        "What's helped you figure out what to prioritize so far?",
    ),
    (
        r"\b(bought (?:a|our|my|the) (?:first )?(?:house|home)"
        r"|closed on (?:my|our|a|the) (?:first )?(?:house|home)|got the keys)\b",
        "Home purchase",
        "Congratulations on the purchase! "
        "What are you most looking forward to about the new place?",
    ),
    (
        r"\b(first home|new home|firsthome)\b",
        "Home ownership",
        "Thanks for sharing this. "
        "What do you wish more people knew about this part of the home-buying process?",
    ),
    (
        r"\b(starting a business|started (?:a|my|our) business"
        r"|launched (?:my|our) business|small business)\b",
        "Business",
        "Thanks for sharing your experience with building a business. "
        "What's been the most rewarding part so far?",
    ),
)


def suggest(text, matched_phrase):
    for pattern, topic, draft in RESPONSES:
        if re.search(pattern, text, re.IGNORECASE):
            return {"topic": topic, "draft": draft}

    if matched_phrase.lower() == "#newbaby":
        return {
            "topic": "New baby hashtag",
            "draft": "Thanks for sharing. Could you tell me a little more about this?",
        }

    return {
        "topic": "General",
        "draft": (
            f"Thanks for sharing this. You mentioned “{matched_phrase}” "
            "— what prompted you to bring it up?"
        ),
    }


def search(terms):
    seen_authors = set()
    results_by_term = []

    for term in terms:
        phrase = " ".join(term.split()).strip('"')
        if not phrase:
            continue

        upstream_query = f'"{phrase}"' if " " in phrase else phrase
        escaped_words = [re.escape(word) for word in phrase.split()]
        pattern = r"(?<!\w)" + r"\s+".join(escaped_words) + r"(?!\w)"
        params = urlencode({
            "q": upstream_query,
            "limit": 25,
            "sort": "latest",
            "lang": "en",
        })

        with urlopen(f"{SEARCH_URL}?{params}", timeout=6) as response:
            posts = json.load(response)["posts"]

        term_results = []

        for post in posts:
            author = post["author"]
            author_id = author["did"]
            text = post["record"].get("text", "").strip()
            match = re.search(pattern, text, re.IGNORECASE)

            if not match or author_id in seen_authors:
                continue

            post_key = post["uri"].rsplit("/", 1)[-1]
            profile = quote(author_id, safe=":")
            post_id = quote(post_key, safe="")

            term_results.append({
                "name": author.get("displayName") or author["handle"],
                "handle": author["handle"],
                "text": text,
                "url": f"https://bsky.app/profile/{profile}/post/{post_id}",
                "term": term,
                **suggest(text, match.group()),
            })
            seen_authors.add(author_id)

            if len(term_results) == 10:
                break

        results_by_term.append(term_results)

    ordered_results = []
    for row in zip_longest(*results_by_term):
        for result in row:
            if result is not None:
                ordered_results.append(result)

    return ordered_results


class Handler(SimpleHTTPRequestHandler):
    def send_json(self, status, data):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        request = urlsplit(self.path)
        if request.path != "/api/search":
            return super().do_GET()

        query = parse_qs(request.query).get("q", [""])[0]
        terms = []
        for part in query.split(","):
            term = part.strip()
            if term and term not in terms:
                terms.append(term)

        if not 1 <= len(terms) <= 3 or any(len(term) > 80 for term in terms):
            return self.send_json(
                400,
                {"error": "Enter 1–3 comma-separated terms, up to 80 characters each."},
            )

        try:
            results = search(terms)
        except HTTPError as error:
            self.log_error("Bluesky returned HTTP %s", error.code)
            if error.code == 429:
                message = "Bluesky reached its rate limit. Try again shortly."
            else:
                message = "Bluesky search is temporarily unavailable. Please retry."
            return self.send_json(503, {"error": message})
        except (URLError, TimeoutError, ValueError, KeyError, TypeError) as error:
            self.log_error("Bluesky request failed (%s)", type(error).__name__)
            return self.send_json(
                502, {"error": "Could not load posts from Bluesky. Please retry."}
            )

        self.send_json(200, {"results": results})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=3000)
    options = parser.parse_args()

    handler = partial(Handler, directory=str(PUBLIC))
    with ThreadingHTTPServer((options.host, options.port), handler) as server:
        print(f"Listening on http://{options.host}:{options.port}", flush=True)
        server.serve_forever()