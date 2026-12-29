---
name: filter-player-text-in-roblox
description: "use this when a Roblox game shows text written by players outside chat, such as signs, pet names, shop names or saved text (Text filtern, Textfilter, Spielername auf Schild, FilterStringAsync, unangemessener Text) in compliance with Roblox rules: TextService:FilterStringAsync, GetNonChatStringForBroadcastAsync vs GetNonChatStringForUserAsync, TextChatService for chat, failure handling and the one-minute rate limit."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox creator docs (repo Roblox/creator-docs 83b1fed, 2026-12-24): Text filtering page (responsibility, removal of unfiltered games, broadcast vs user methods, filter after submit), TextService reference (yields, do not display on failure, do not retry, fromUserId must be online, FilterAndTranslateStringAsync unsupported), TextFilterResult reference (GetChatForUserAsync deprecated), chat system guidelines (chat via TextChatService, one-minute rate limit for editable public text) and temporary text limits page (24 hours minimum) were opened and the API names and statements above compared with them 2026-12-29: TextFilterContext and FilterStringAsync on textContext and absent authors, and the per-player one-minute limit in chat/guidelines (creator-docs c8bbcdb)."
  not-checked: "code was not run in Roblox Studio; filtering results cannot be observed in Studio reliably; legal interpretation beyond the cited docs not covered"
  resources: "references/background.md"
  tags: "roblox, text-filtering, moderation, textservice, textchatservice, compliance, luau"
  example-task: "Let players write a name on a Roblox sign in their plot, show only filtered text to everyone, and handle filtering failures safely."
---
# Filter player text in Roblox

## When to use / not
- Any player-written text your game displays outside the built-in chat, including text loaded from data stores.
- Not for player-to-player conversation (that is chat and must go through TextChatService), or developer-written static text (does not need filtering).

## Steps
1. Classify the text. Chat is any feature that lets players hold a back-and-forth conversation in under 60 seconds and must go through `TextChatService`, which filters automatically. Editable text others can see (signs, pet names, name fields) is allowed outside chat only with filtering and a rate limit.
2. Filter on the server after the player submits: send the text from the client to the server, then call `TextService:FilterStringAsync(text, fromUserId, textContext)` with the author's ID. For public text pass `Enum.TextFilterContext.PublicChat` explicitly. The sources disagree about it: the enum page calls `PublicChat` the strictest level, while the method reference (default `PrivateChat`) says the parameter does not affect the result. Do not rely on it for protection; always use the matching NonChat method below. Do not filter per character typed.
3. Pick the result method by audience: `result:GetNonChatStringForBroadcastAsync()` for text all users can see (e.g. a sign that stays after the author leaves); `result:GetNonChatStringForUserAsync(toUserId)` for text shown to one specific user, filtered for that user. `GetChatForUserAsync` is deprecated and returns an empty string. `FilterAndTranslateStringAsync` is no longer supported and returns an empty object.
4. Handle failures safely: both calls yield and can throw. If filtering fails, do not display the text to any user. `FilterStringAsync` has its own retry logic, so do not retry it; it currently throws if `fromUserId` is not online on the current server.
5. Never display or replicate the unfiltered text to other players, including through replicated StringValues or attributes.
6. Stored text: text saved in data stores can contain inappropriate words, so filter it again with the author's ID when loading it. If the author is not on the server, filtering fails; hide the text or show a neutral placeholder written by you until the author is present. Never substitute the viewer's ID for the author's. Reusing an older filtered copy is not documented as a substitute.
7. Rate-limit editable text that other players can see to at least one minute between submissions per player, so it cannot be used as makeshift chat. Share one per-user limit across all the input paths that reach such text. If Roblox detects conversations outside TextChatService, it temporarily limits text features for at least 24 hours and requires a game update.
8. Also filter generated text you do not control, e.g. random letter combinations or content fetched from external servers.
9. Before filtering, reject input that is too long or not valid UTF-8 (`utf8.len(s) == nil`), including identifiers such as a sign name. Filtering yields, so afterwards check again that the player is still present, the same object and label still exist, the player still owns it, and no newer change has replaced this request.

## Pitfalls
- Showing the raw text if filtering fails.
- Filtering on the client and trusting the result.
- Using chat filtering methods for signs, or building chat with TextBoxes instead of TextChatService.
- Retrying FilterStringAsync in a loop after an error.
- No rate limit on public editable text.
- Displaying stored unfiltered text loaded from a data store.
- Letting the client pass the target sign object or trusting a client-side ownership check; resolve and check ownership on the server.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
