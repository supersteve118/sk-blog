# New look for the blog (matches the stephankilgore.com redesign)

This branch restyles the blog. It changes `assets/site.css` and a few lines in `build.py` (font link, theme color, heading levels, button labels). No posts, addresses, feeds or schedules change.

**When to merge:** the same day the redesign goes live on stephankilgore.com, after Stephan says yes.

**How:** merge `new-look` into `main`, run `python3 build.py`, commit `docs/`, push. Going back is a revert of that one merge.

**The look:** Geist typeface (400, 500, 600). Black #0a0a0a, white, soft white #f5f4f1, burnt orange #c2452a for invite and search buttons and links. Muted text #625f5a. No all-caps labels, no serif, no em dashes.

**Already in the site draft:** the home page shows the three newest posts, and Blog links appear in the menus, by themselves as soon as `latest.json` has a post and https works on blog.stephankilgore.com.
