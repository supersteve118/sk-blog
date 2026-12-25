# Weekly sermon blog post: runbook

Blog: https://blog.stephankilgore.com (this repository, served by GitHub Pages from `docs/`).
Owner: Pastor Stephan Kilgore. Every post goes live only after he replies "publish".

**Schedule (Stephan's rule, Dec 25, 2026):** sermon posts and 7 Minutes of Manhood posts never go out
on the same day. 7MM posts go live Mondays (see `7mm/PUBLISHING.md`). Sermon posts go live on the
**Wednesday** after the Sunday they were preached, at about 6:45 AM Central. The draft is written Monday,
so Stephan has Monday and Tuesday to approve it.

## 1. Find this week's sermon

1. Sunday's date = the most recent Sunday (Central time). First post: January 3, 2027.
2. **Notes:** Evernote notebook "Sermons", note whose title ends with that date, e.g.
   "More Than a Miracle - Why Did Jesus Turn Water Into Wine? - January 3, 2027".
   Search `notebook:Sermons intitle:"January 3, 2027"` (use the real date). Ignore notes titled
   "copy", "Closing Movement" or meeting notes. Read it with get_note and convert to text.
3. **Video:** in the built-in browser open https://www.youtube.com/@revivechurchonline/videos,
   find the video published that Sunday (titles look like "<Sermon title> | <Series> at Revive Church").
   Open it, pause and mute it, expand the description, click the visible "Show transcript" button,
   then read the panel `ytd-engagement-panel-section-list-renderer[target-id*="transcript"]` innerText
   and drop the timestamp lines ("0:04", "4 seconds", chapter lines). Note the video id.
   The YouTube timedtext API returns nothing; use the panel. If the transcript isn't ready yet,
   wait 30 minutes and try once more.
4. **Did Stephan preach?** Check the description and transcript. If someone else preached the main
   message, or there's no sermon note for that date, write no post: tell Stephan in one line and stop.
   If he shared the message with someone, write only from his part, and say so to him.

## 2. Write the post

**Who it's for (Stephan's rule, Dec 20, 2026):** a casual reader or someone searching for answers about
God who has never been to Revive. It is NOT a sermon manuscript and NOT written to church members.
- Open with the reader's question and answer it in the first 100 words.
- Retell the Bible passage in plain language before teaching from it; explain any church word.
- Cut church-insider material: series plans, "this year at Revive", announcements, giving/tithing
  appeals, instructions aimed at the congregation, ministry-moment directions.
- Section headings are questions or plain statements a searcher would recognize, not sermon outline
  points. Paragraphs short. Less pulpit rhetoric ("Church,", "Can I be honest", "Somebody say").
- End with "What this means for you": one practical step for believers, then a gentle gospel
  invitation with his prayer, then "find a Bible-believing church" plus Revive for people near
  Arlington and his email for questions. Finish with a "Quick answers" callout: 3 to 4 short Q&As
  people actually search, answered only from his message.
- 1,300 to 1,800 words.

Load the `my-writing-style` skill first. Rules that never bend:
- Only his material: the transcript and his notes. Nothing invented: no stories, numbers or quotes he
  didn't say. His voice, Assemblies of God theology, NKJV for Scripture (quote it exactly).
- Written for readers, not a transcript: drop delivery cues, ALL-CAPS stage notes, announcements,
  "like and subscribe", offering logistics. Keep his real stories and lines from the video.
- No em dashes, no AI cadence (stacked "not X but Y", rule-of-three padding, poeticized abstractions).
  Never "going it alone".
- Scripture as blockquotes with `<span class="ref">Book 1:1 (NKJV)</span>`; callouts as
  `<div class="callout" markdown="1">`. The January 3, 2027 post is the model to follow.
- SEO: `title` = the sermon title, phrased the way people search when possible (a question is good).
  `seo_title` ≤ 60 characters with the main phrase first. `description` 140 to 158 characters, says
  what the reader gets. Use the main phrase naturally in the first 100 words and one H2.
  4 to 7 `tags`: the series name, "Miracles of Jesus" when it fits, the Bible book ("Gospel of John"),
  2 to 4 topics. Reuse existing tag spellings (see `docs/search.json`) before inventing new ones.
- Front matter: title, seo_title, description, date (the Wednesday after the Sunday: the day it goes
  live), preached (the Sunday), series, scripture, tags,
  youtube (video id), preached_at: "Revive Church, Arlington, TX", type: sermon, draft: true.
- File: `posts/YYYY-MM-DD-<slug>.md`, using the Wednesday date. If a preview draft for that date already exists, rewrite it.

## 3. Preview and ask

1. `python3 build.py --preview <slug>` → `preview/<slug>.html` (one self-contained file).
2. Publish it as a private Claude artifact titled "Blog preview: <title>" (new one each week).
3. Send Stephan ONE message: the preview link, the title, the search phrase it targets, the tags,
   and: "Reply **publish** to put it live, or tell me what to change."
   Save the draft to that Drive folder as `sermon-<filename>` (never commit drafts to the public repo).

## 4. Publish (only after he replies "publish")

1. Apply any changes he asked for. Set `draft: false`.
2. **Before its Wednesday** (the usual case): do NOT push it to GitHub yet (the repo is public). Upload
   the approved file to the private Drive folder "SK Blog - Scheduled 7MM posts (do not share)"
   (id 1gBBKQganAjECJJhleqeaGXaROKAaHgxe) as `sermon-<filename>` (replace any older copy for that date),
   and reply: "Approved. It goes live Wednesday morning." The Wednesday scheduled task publishes it.
3. **On or after its Wednesday** (he approved late): `python3 build.py`, check `docs/<slug>/index.html`
   exists and `docs/sitemap.xml` lists it, push the post and the changed `docs/` files, open
   https://blog.stephankilgore.com/<slug>/ to confirm it loads, then reply with the link.

## 5. Wednesday publish (scheduled task)

Today (Central) = D, a Wednesday. In the Drive folder above, find `sermon-D-*.md`. If there is none,
or it still has `draft: true`, stop quietly (if a draft is waiting, remind Stephan in one line that it
needs his "publish"). Otherwise put it in `posts/` without the `sermon-` prefix, `python3 build.py`,
push the post and the changed `docs/` files, confirm the live link loads, and send Stephan one line
with the link.
   stephankilgore.com's Blog page and "From the blog" section update by themselves from `latest.json`.

## The main site (redesigned and launched December 25, 2026)

- stephankilgore.com is still Carrd site 5593179486913323. Its Blog page (stephankilgore.com/blog) and the
  home page "From the blog" section fill themselves from `latest.json`. The Blog link is already in every
  menu. There is **no hidden-blog CSS rule to remove any more** and nothing to publish in Carrd when posts go live.
- 7 Minutes of Manhood podcast links: once Stephan's own YouTube, Spotify and Apple Podcasts pages have the
  episodes, open Carrd section "Global Scripts", find `var PODCAST={` and paste each address between its
  quotes. A button appears on the 7 Minutes of Manhood page for each one filled in. Publish to stephankilgore.com.
- Short links: one Carrd redirect sends stephankilgore.com/anything to the site, and "Global Scripts"
  (`var WORDS=`) decides where each word goes. Add new words there, not in Carrd's redirect list.
- Look: Geist typeface; black #0a0a0a, white, soft white #f5f4f1, burnt orange #c2452a.
- Yesterday's look is saved in Carrd as an offline draft (8232179823958256). Do not publish it.

## Posts Stephan writes himself

He pastes them into a chat. Same flow with `type: article`, no `youtube`, `series` only if he names
one. Edit lightly (typos, headings, SEO fields); never rewrite his voice. Preview, then publish on
his "publish".
