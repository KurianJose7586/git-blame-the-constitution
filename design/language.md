# Design language: the year spine

This covers the reader in `reader/`. Three directions were mocked up for the same page, RTI Act section 8. They are in [mockups/](mockups/): A Gazette, B Year spine, C Before and now. **B was chosen**, and its comparison pages borrow C's before and now panels.

## The idea

Every passage of a law was written in some year. The page shows that year in a solid column down the left, and the law hangs off it. A pale year is original text. A bright marigold year is text that changed after the law was first passed.

A visitor who has never heard of git can see what changed, and when, before reading a word. The same column runs through every page: the years laws were passed on the home page, the year each section last changed in an Act's contents, and the year behind each difference in a comparison.

## Principles

1. **The year does the explaining.** No commit ids, file paths, "blame" or "diff" in the interface. If a page needs a legend, fix the page.
2. **One bright thing.** Marigold means "changed after the law was passed" and nothing else. It is never used for decoration, buttons or links.
3. **The law stays whole.** Notes sit beside or under the text and never cover it.
4. **Say what happened, then show it.** "Replaced by the Digital Personal Data Protection Act, 2023" comes first, with the earlier text one tap away.
5. **Show a rewrite as a rewrite.** Mark words only when the line was reworded. If a passage was replaced, put the two versions next to each other.
6. **Be exact about dates.** Every change has the day it was passed and the day it took effect, and both are named.

## Type

| Role | Face | Size (phone to desktop) | Settings |
|---|---|---|---|
| Page title | Anek Latin | 38 to 76px, line height 0.98 | weight 680, width 80% |
| Year on the spine | Anek Latin | 23px, 42px | weight 640, width 75% |
| Section heading | Anek Latin | 22px, 28px | weight 680, width 85% |
| Interface text | Anek Latin | 17px, line height 1.5 | weight 400 to 650 |
| The law itself | Tiro Devanagari Hindi | 17.5px, line height 1.62 | regular, italic for provisos |

- **Anek** comes from Ek Type in Mumbai. One variable file covers the narrow years and the normal text. **Tiro Devanagari Hindi** comes from Tiro Typeworks, and its Latin is a sturdy book face. Both have a matching Devanagari, so Hindi texts can be added in the same voice.
- Law text is always Tiro and everything else is always Anek, so a reader can tell the law from this site's words about it.
- Nothing is smaller than 15px. There are no tracked capitals and no monospace. Capitals appear only where the law prints them.
- Both fonts are self-hosted in `reader/fonts/` (158 KB in total) under the SIL Open Font License, with the licence texts beside them. The fallbacks are system-ui and Georgia.

## Colour

Contrast ratios are for text on the surface it sits on. Every pairing in use is at least 4.5:1.

| Token | Light | Dark | Use |
|---|---|---|---|
| `--page` | `#fbfbf9` | `#15160f` | page |
| `--ink` | `#17180f` (17:1) | `#f0efe4` (16:1) | text |
| `--ink-2` | `#55574a` (7:1) | `#b3b5a4` (9:1) | secondary text |
| `--old` | `#ffedc2` (15:1 under ink) | `#3f3415` (10:1 under `#ffe3a1`) | spine, original text |
| `--new` | `#ffb81c` (10:1 under ink) | the same | spine, changed text |
| `--before` | `#ecede5` | `#25271d` | panel for what it said before |
| `--now` | `#fff3d6` | `#3a3013` | panel for what it says now |
| `--band` | `#17180f` | `#25271d` | date band |

- There is no red and no green. They would judge the change, and many readers can't tell them apart.
- Colour never works alone. Added words are also underlined, removed words are struck through, and changed passages carry a sentence saying so.
- Marigold is the same in both themes. The dark theme deepens the pale years so the bright ones still stand out.

## Grid and spacing

- The page is at most 1160px wide, with 24px side padding, or 16px on phones.
- A row of the spine is year (124px), text (at most 41rem) and note (300px), with 32px gaps. Between 860 and 1080px, the year and note columns narrow.
- At 860px and below, the spine is 52px wide and touches the left edge of the screen. The note moves under its passage.
- Space comes in steps of 4px. Neighbouring years are split by a 2px gap in the page colour.
- Corners are square, except the date controls (4px). There are no shadows, cards or outlines around text.
- Clause numbers hang in their own column. A proviso, which has no number, lines up with the text of the clause it qualifies.

## Components

| Component | What it does |
|---|---|
| **Spine cell** | Shows a year. On a section page it is a button that opens that passage's details, and it stays in view down a long passage. |
| **Note** | Beside a changed passage: what happened, which Act did it, both dates, and "What it said before". |
| **Earlier text** | Opens under the passage as a grey panel titled "Until 12 Nov 2025 it said". A reworded line shows its word changes instead. |
| **Original note** | Tapping original text puts a short note directly under that line: which Act, both dates, source. |
| **Date band** | Reads as a sentence: "The law [in effect on] [date]". Beside it is one block per version, sized by how long that version lasted. The filled block is the one on the page. |
| **Changed since** | Links straight to each changed passage, because on a phone the change can be ten screens down. |
| **Comparison row** | One per difference: the year it changed, what happened, then marked words or two panels. Unchanged parts fold to one line. |
| **Plain action** | Underlined text with a 44px target. There are no filled buttons, because no action matters more than reading. |

**The quote box.** The first page opens with it, in the dark band. The answer is one cell of the spine: marigold with the year if the words changed, pale if they never did, “?” if they weren't found. Its heading starts with the verdict: Yes, No, Almost or Not found. “Not found” always says which laws the site has. On a phone, today's law comes before the old text.

## How a comparison is drawn

1. Match the two versions line by line.
2. Where a line changed, pair it with its new version if at least half the words survive. Mark the words that changed. One or two unchanged words caught between two changes join the change, so a phrase reads as a phrase.
3. Otherwise, treat the passage as replaced and show it whole, before and now, with a word count for each.

RTI Act section 13 shows both. In (1) and (2), "a term of five years from the date on which he enters upon his office" becomes "such term as may be prescribed by the Central Government". Sub-section (5) was replaced, so it appears as 257 words next to 115.

## States

- **Hover:** a link's underline thickens, and rows and passages take a light tint.
- **Focus:** a 3px outline in the text colour, drawn inside the spine cells so it is never cut off.
- **Open and closed:** the action reads "What it said before" or "Close", and `aria-expanded` matches it.
- **Selected version:** a filled block. The others are outlined.
- **Not in effect yet:** a dashed block that opens the text as passed.
- **No text on that date:** a sentence saying why, with a link to the first version.
- **Errors:** what is missing, and a link to all the laws.

## Motion

Opened details fade in and drop 6px over 180ms, on `cubic-bezier(.22,1,.36,1)`. The page scrolls smoothly, and only as far as it must, to bring a note on screen. Nothing else moves. With reduced motion switched on, both are instant.

## Words

| Instead of | The site says |
|---|---|
| commit | change, or the amending Act's name |
| blame | the year, and "Replaced by…", "Added by…" or "Words changed by…" |
| diff | Compare two dates |
| enacted | Passed, or Issued for a notification |
| in force | Took effect |
| as published | passed by (a date) |
| retrospective | backdated |
| `chapter-ii/section-008.md` | section 8 |
| s. 44(3) | Section 44(3) says |

- Dates read "13 Nov 2025". ISO dates appear only in links.
- Sentence case everywhere. Use the short title of an Act, without its opening "The" in running text.
- The site keeps its name. The footer explains the joke for people who don't use git.
- "Unofficial, not legal advice" and the link to the official text are at the top of every page.

## On a phone

- The page is designed at 390px and checked down to 320px, with no sideways scrolling.
- **Tapping a line always shows who wrote it, on screen.** For original text the note appears right under the line. For changed text the note is already under the passage, and the page scrolls to it if it is out of view.
- Every control is at least 44px tall. Version blocks can be as narrow as 32px so that eight fit on one line. The date box reaches the same versions.
- Before and now panels stack, earlier text first.
- Following a link opens the new page at the top. Going back returns to the same place in the list.

## Links

Existing permanent links keep working:

| Link | Opens |
|---|---|
| `#/law/file@date` | the text on that date |
| `#/law/file@from..to` | the comparison |
| `#/law/file?view=blame` | the latest text with every change open |
| `?published` on any of these | goes by the date passed, not the date it took effect |

## References

Gathered on Pinterest on 31 December 2026. Only principles were taken. No images are stored here.

| Pin | What to take from it |
|---|---|
| [Vertical timeline poster](https://in.pinterest.com/pin/321022279680170352/) | One solid yellow column carries all the years, and everything else hangs off it. The strongest influence on the spine. |
| [Engine history banner](https://in.pinterest.com/pin/701857923159457180/) | A tall coloured band with years set into it still reads from across a room. |
| [Bar timeline](https://in.pinterest.com/pin/710302172527483654/) | Blocks of one colour can show time and amount without a legend. |
| [Programme with large dates](https://in.pinterest.com/pin/211174965927052/) | Dates can be the largest thing on the page, with small text below. |
| [Contents spread](https://in.pinterest.com/pin/463167142939385825/) | Heavy numerals and light text make a contents page quick to scan. |
| [Numbered contents](https://in.pinterest.com/pin/356769601740884664/) | Numbers in their own column, with generous space instead of boxes. |
| [Book with margin notes](https://in.pinterest.com/pin/176133035421505928/) | Notes in a narrow outer column, level with the lines they explain. |
| [Gazette of India, 1989](https://in.pinterest.com/pin/737816351457118810/) | The source material: plain, dense, black on white. The law's text should stay that sober. |
| [Parliamentary Government in India, book cover](https://in.pinterest.com/pin/4608026912658974272/) | Heavy sans type over a page of small serif text. The site's two voices come from this contrast. |
| [Bound Constitution of India](https://in.pinterest.com/pin/866028203368226204/) | The maroon and black of a law library. Used for direction C. |
| [Corrected manuscript marks](https://in.pinterest.com/pin/147070744052418849/) | Strike-through and underline are understood without a key. |
| [Tracked edits in a document](https://in.pinterest.com/pin/163607398959910069/) | Marked words work when the changes are short phrases in a sentence that survives. |
| [Two PDFs compared](https://in.pinterest.com/pin/1038853839015988675/) | What to avoid: when everything is red and green, nothing stands out. |
| [Workflow version history](https://in.pinterest.com/pin/253538654022809291/) | Versions laid out along a strip of time, next to the thing they change. |
| [Reading app](https://in.pinterest.com/pin/963488914051200953/) | On a phone, the text gets nearly the whole screen and the controls stay small. |
