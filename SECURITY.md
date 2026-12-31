# Security

**Report a problem privately:** open the **Security** tab of this project on GitHub and choose
**Report a vulnerability**. Please don't open a public issue for it.

## What is stored, and where

Your numbers stay in `data/channelcrew.db` and the dashboard in `reports/insights.html`, both in your `channelcrew` folder. They are
not encrypted. `channelcrew-insights forget` deletes the saved numbers of a channel; delete the dashboard file yourself.

| What | Goes to |
|---|---|
| `import`, `report`, the dashboard | Nowhere. No internet is used |
| `refresh` | Asks Instagram for the numbers of your Reels, with the sign-in that channelcrew-core keeps in `tokens/` |
| `apply` | Saves short title advice. If you use AI lesson drafts, it is sent to Google with them |

Never share your `.env` file or the `tokens` folder, and don't attach your export to a public issue.

Only the newest version gets fixes.
