# AmanetHomeTask — Project Write-Up

## Design

I built a small workspace for finding public Bluesky conversations and reviewing suggested replies. I used Python's standard library for the server and plain JavaScript for the browser so the project is easy to run and explain.

The server accepts up to three comma-separated search terms. It queries Bluesky for each term, checks that the term appears in the post, and keeps one result per author. During testing, the first keyword filled the top of the page and made the second keyword easy to miss. I changed the result order to alternate between keywords that have matches.

Each conversation card puts the original post beside an editable draft. The reviewer can open the source, edit the draft, and approve it for copying. Editing clears approval. The app has no posting integration.

## Where it can fail

A keyword can match an ad, a joke, or a post about a different topic. For example, a search for `#newbaby` returned a product listing during testing. I added a neutral fallback for posts that match the hashtag and have no more specific rule match. Sensitive-context rules still run first.

I would review a labelled sample of posts to see how often the search finds relevant conversations and how often a draft needs rewriting. I would also check for Bluesky timeouts and rate limits if the app were used regularly.

## With another month

I would add a way to dismiss irrelevant posts and flag drafts that misread the context. I would use that feedback to improve the rules and identify cases where leaving the reply blank is the better choice.

## AI assistance

I used Codex to guide the rebuild, explain the code, and suggest changes. I created the files in VS Code, tested the app locally, and committed and pushed the changes to GitHub. I checked that results alternate between keywords and that editing a draft clears approval. The running app generates drafts using rules in Python.