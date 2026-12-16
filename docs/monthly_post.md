# Monthly post routine

One post a month from December through July, the end of runoff season. It takes about 10 minutes.

## 1. Refresh the data and draw the chart

```bash
.venv/Scripts/activate
python scripts/update_data.py
python scripts/make_post.py --title "<this month's headline>"
python scripts/make_charts.py
```

Which chart to post:

- **December to April:** snowpack (`--kind swe`, the default). Flow is low and says little before the melt.
- **May to July:** streamflow (`--kind flow`). That's when the snow turns into river flow, and the post can say how the melt is going. Posting both images works too.

`make_post.py` prints every basin's numbers to quote. The image lands in `figures/posts/<year>-<month>-<kind>.png`.

## 2. Check the numbers before writing

- **Look for sudden jumps.** In December 2026 Clear Creek flow tripled in two days. Before quoting a number like that, check the gauges upstream (see step 8 in the project guide).
- **Mark provisional data.** Anything from the current or last water year is provisional and can be revised.
- **Compare with the official numbers.** NRCS's Colorado Snow Survey publishes basin snowpack reports (search for "NRCS Colorado snow survey"). These average several sites per basin, so they will differ from ours. A big difference in direction (ours above normal, theirs well below) is worth a look.

## 3. Write the post

Copy last month's file in `docs/posts/` to `docs/posts/<year>-<month>.md` and update it. A good shape:

1. One line saying what changed since last month.
2. The three stations as a percentage of median, with any that are outside the normal range named.
3. One line of context: how much of the season is still to come, or how the melt compares with past years.
4. The repo link and three or four hashtags.

Keep the "Sources for every number" table current. Every claim in the post should trace to a file in `data/tidy/`.

## 4. Update the repo

- Refresh the README's "Where things stand" lines and the date under the chart.
- Commit `figures/`, `docs/posts/` and `README.md`, then push.

## 5. Post

Upload the PNG as an image, not a link preview. Add the alt text, and paste the post text.
