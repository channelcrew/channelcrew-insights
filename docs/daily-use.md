# Your first report

Run `channelcrew init` once, so you have your settings files.

## 1. Export your numbers from YouTube

Checked against [YouTube's help page](https://support.google.com/youtube/answer/9717005) on 31 December 2026. The names in
italics are our best guess, because the page does not spell them out.

1. Sign in to https://studio.youtube.com on a computer.
2. Choose **Insights** (it was called *Analytics*) in the left menu.
3. Choose **Advanced Mode** or **See more**.
4. Show the table of your **videos** (*Content*), and set the period to the **whole life** of the channel (*Lifetime*). With a
   shorter period, older videos look worse than they are.
5. At the top, choose **Export current view** and the *comma-separated (.csv)* format.

The download can hold several tables. Keep it as it is: `.zip` and `.csv` both work.

## 2. Read it

    channelcrew-insights import "Downloads/your-export.zip"

Add `--channel NAME` if you have more than one channel in `config.yaml`. Import a new export every week or two.

## 3. Reels (optional)

    channelcrew-insights refresh

This works for Reels you posted with a ChannelCrew command.

## 4. Look

    channelcrew-insights report

It prints the result and the address of the dashboard. Open that file in your browser.

| Result | Meaning |
|---|---|
| Clearly more views / Clearly fewer views | Luck alone would hardly ever do this. Try it again on purpose |
| No clear difference yet | It could be luck. Change nothing because of it |

## 5. Use it (optional)

    channelcrew-insights apply

If there are clear findings about titles, new `channelcrew-lessons draft --ai` drafts follow them. It shows the advice and asks
first. Undo it with `channelcrew-insights apply --clear`.
