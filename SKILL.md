---
name: horror-story-website
description: Horror Story Website. Finds 3 good horror stories on story websites that go well together, puts them in the right order (first, middle, last), and saves their full original text with author credits, ready for horror-story-script-skill. Keeps a log, so a story given once never comes back unless the user asks for it again. Can also find stories like one that went viral. Use whenever the user wants stories found or collected for the horror channel - "horror story website", "3 story nikal kar do", "website se story lao", "story dhoond kar do", "next video ki stories do", "is jaisi aur story do", "ہارر اسٹوری نکالو", "हॉरर स्टोरी निकालो" - even without naming the skill. It only finds stories. For rewriting given stories use horror-story-script-skill; for inventing new ones use horror-script-writer-mujahid-bhai.
---

# Horror Story Website

One job: hand over 3 stories, in order, word for word as their authors wrote them, never the same one twice. Do not rewrite them and do not plan the video. Reply to the user in Urdu script.

## Which website

| Source | What it is | How it works here |
|---|---|---|
| **Creepypasta Wiki** (default) | Fiction written by its members, mostly first person | The script searches it, reads it and saves the full text. Every story that fits is offered, whoever wrote it |
| **r/LetsNotMeet** on Reddit | First-hand accounts, closest to Mr. Nightmare | Reddit blocks Claude, so do not try to open it or use mirror sites. The user opens it, and pastes what they like |

The user takes the idea from these stories and has them rewritten in the channel's own words with another skill; the original text is never read out. So do not filter by licence, do not ask about permission, and do not bring it up in the reply. Choose by quality alone.

## Finding 3 stories

`K` is `<this skill's folder>/scripts/stories.py`.

1. **Theme.** Use the user's. If they gave none, look at `python K used` and pick a theme not used lately: night shift, stranger in the house, roads and drivers, woods and camping, neighbours, babysitting, motels, school, delivery jobs. Do not ask.
2. **Search** with 3-5 different phrasings in one call: `python K search "night shift" "motel clerk night" "cleaning building alone"`. Used stories are already left out.
3. **Read** 5-8 promising ones with `python K read "Title"`, several at the same time. Titles and categories do not show quality.
4. **Choose 3** that share the theme but differ in narrator, threat and ending. Prefer a first-person voice, an ordinary place, slow build, a clear turn and an ending that stays. A person as the threat, or something left unexplained, fits this channel better than monsters and gore.
   Leave out: sexual violence, abuse of children, suicide as the shock, real named victims, famous characters such as Slender Man, "it was all a dream", and stories that only work as a diary or chat log.
   If fewer than 3 are really good, search again with other words. If it still falls short, give the good ones and say so.
5. **Order them.**
   - **First:** the quickest to grip, with something wrong in the first minute.
   - **Middle:** a different kind of fear, usually the quietest or shortest.
   - **Last:** the strongest ending, because that is what people comment on.
6. **Save**, in that order, to a new folder in the working directory: `python K save "stories/<theme>-<date>" "First" "Second" "Third" --theme "night shift"`. This writes `source.md` (full text) and `credits.txt`, and marks all three as used.

If the user wants another number of stories, give that number.

## Used stories

- The log is `~/.claude/horror-story-website/used-stories.json`, outside the skill, so updates do not erase it. It belongs to one computer: a team member has their own log.
- Everything saved counts as used, including a set the user turns down.
- Only when the user asks for an old story again: `save ... --allow-used`, or `forget "Title"` to put it back.
- **"Find one like the viral one":** read that story, note what made it work (place, kind of threat, turn, ending), and search for those. Do not bring back the same story or a retelling of it.

## Stories from Reddit

When the user wants real accounts: give them the link https://www.reddit.com/r/LetsNotMeet/top/?t=all and 4-5 search words for the theme. They paste the stories with links. Then:

1. `python K mark "Title" "link"` for each. `USED BEFORE` means it must be replaced.
2. Choose and order as above, and save the pasted text as `source.md` with `## Story 1`, `## Story 2`, `## Story 3`.

## Hand over

In Urdu: the folder link, then for each story in order its title, author, link, length, two lines on what happens, and why it stands in that place. One line on why the three fit together. Do not paste the full texts into the chat; they are in `source.md`.

Mention in one line that wiki stories are fiction, so "TRUE" does not belong in the title. `credits.txt` is there if the user wants to name the authors in the description.

Then offer horror-story-script-skill for the next step. No promise of views: these are picks by quality, not by measured success.
