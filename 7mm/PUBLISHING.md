# 7 Minutes of Manhood blog posts: Monday publishing

Each 2027 episode goes live on YouTube and Spotify Monday at 5:30 AM Central, and its description links to
the blog post, so the post must load before 5:30 AM. The email follows at 6:00 AM. See `7mm/episodes.tsv`:
episode, send date, YouTube id, Spotify id, email subject. Those ids are on Stephan's own channels, and
`build.py` always uses them, even if a post's front matter still has an older id.

Unpublished posts are kept private in Google Drive, folder
"SK Blog - Scheduled 7MM posts (do not share)", id `1gBBKQganAjECJJhleqeaGXaROKAaHgxe`,
one file per post named `YYYY-MM-DD-<slug>.md` (the date is the Monday it goes live).
They are never put in this public repository before their date.

## Every Monday

1. Today's date in Central time = D. Look up D in `7mm/episodes.tsv`. If D isn't there, stop quietly.
2. Clone this repository (it's public): `git clone https://github.com/supersteve118/sk-blog`.
3. Find the Drive file in the folder above whose name starts with D. Download its text into `posts/`
   under the same file name. If there's no file, write the post now from the episode's YouTube
   transcript, following `7mm/STYLE.md`, and save it to `posts/` (and to the Drive folder).
4. `pip install pyyaml markdown` then `python3 build.py`. The builder only publishes posts dated today
   or earlier, so nothing scheduled later leaks.
5. Push with the GitHub connector's `push_files` to `supersteve118/sk-blog`, branch `main`:
   the new `posts/` file and every file under `docs/` that changed (`git status --porcelain docs posts`).
   Files under 2,000 characters go in the call as text; longer files go by file reference
   (`sha256:<hash>:<absolute path>`), with no more than 64 KB of referenced files per call.
   Never put base64 or binary data in the repository: images live on Google Drive or YouTube and
   fonts come from Google Fonts.
6. A few minutes later, check `https://blog.stephankilgore.com/<slug>/` loads and shows the post.
7. Tell Stephan in one line which post went live, with the link. If anything failed, say what and stop.
