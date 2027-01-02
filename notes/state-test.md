# The state test: the rules and the pass mark, set before any system answers

Written 2 January 2027, before the rules or Sanshodhan-4B had seen an item. Changing anything below after that is a new test.

**The question:** can Sanshodhan-4B handle hundreds of amendments, from central and state laws it never saw?

**Pass mark (agreed 2 January):** fewer than 2% of the items come out *wrong but look fine*: the answer applies without an error, and the law it gives is wrong. Of 179 items that allows 3.

## The items

`eval/states_items.py` builds 179 items holding 293 separate instructions: 127 from amending Acts of Karnataka, 2021 to 2026, on ten laws, and 52 from six central amending Acts of 2005 to 2009. An item is one provision of an amending Act, the law before it and the law after it. No law here was in the model's training data or its earlier test. `eval/state-test.json` pins each item by a hash; the texts stay off the repository, because Karnataka's site asks for permission before they are republished.

The answer is the official copy as it stood after the Act (Karnataka), or our rebuilt history of the Act (central). Left out, by rules that look only at the texts:

| why | provisions |
|---|---|
| the later copy shows something the provision doesn't explain (a misprint, a page lost in reading, another change) | 44 |
| central: our history doesn't have the old words | 46 |
| central: our history credits the provision with no change | 13 |
| names no section we could read, mostly Schedules | 12 |
| two provisions of one Act change the same section | 6 |
| the later copy doesn't show the change, or mixes it with others | 4 |

So the test says nothing about Schedules and tables. It is also easier than real work in one way: provisions whose official copy is messy are gone.

Also left out whole: **Maharashtra**, whose older copies print the headings in the margin, mixed into the text, so they can't be compared reliably with the newer ones; and two central Acts that exist only as scans (Criminal Law 2013, human organs 2011).

## Scoring

- **Rejected:** the answer doesn't parse or doesn't apply. A person has to do that one.
- **Right:** it applies, and every section has the same letters and figures as the official copy. Spaces, points and capitals are ignored, since the copies differ in them.
- Every other answer is read by hand against the amending Act's words, without knowing which system gave it, and is **right** (the difference is the copy's own), **wrong but looks fine**, or **the copy is at fault** (then the item leaves the count for both systems). Each such judgement is recorded with its reason.
- The rules (`regex`) and the model get the same items, one run each, the model with the settings it was released with.
- Second question, for reading only: where the rules and the model both apply and agree, how often are they wrong?

## Long runs

`eval/long_run.py` takes three laws through all their Acts in order, each provision applied to the text the system itself left: Land Revenue (12 Acts, 30 provisions), Municipal Corporations (9, 16) and Municipalities (7, 30). A rejected provision is replaced by the official text, as a person would do it. The result is the number of sections wrong at the end, judged as above. These runs include provisions the items leave out. No pass mark; they show whether errors pile up.
