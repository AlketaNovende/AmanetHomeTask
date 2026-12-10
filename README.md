# AmanetHomeTask

A small social listening app that searches public Bluesky posts and suggests editable replies. Reviewers can read the original post, edit the draft, and approve it for copying. The app has no posting integration.

## Run locally

You need Python 3.10 or newer and internet access to Bluesky. The app uses Python's standard library, so there are no packages to install.

From the project folder on Windows, run:

```powershell
py app.py
```

Open `http://127.0.0.1:3000` and search for `first home, #newbaby`.

## How search works

- Enter up to three keywords or hashtags, separated by commas.
- The Python server searches Bluesky for each term and checks that the phrase appears in the post text.
- The app keeps one result per author and up to ten results per term. Results alternate across terms so each keyword with matches appears near the top.

## How replies work

The backend checks an ordered list of rules to suggest a draft. Sensitive context is checked first. If a post matches `#newbaby` but has no more specific context, it gets a neutral draft. Editing a draft clears its approval until the reviewer approves it again.

## Project files

| File | Role |
| --- | --- |
| `app.py` | Serves the page, searches Bluesky, and suggests replies. |
| `public/index.html` | Defines the search form and reusable conversation card. |
| `public/styles.css` | Styles the page and adapts the card layout to smaller screens. |
| `public/app.js` | Runs searches, renders cards, and handles approval and copying. |

## Limitations

A keyword can appear in an ad, a joke, or a post about a different topic. Reply rules can miss that context, so review the original post before using a draft.