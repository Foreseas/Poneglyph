---
name: build-roblox-custom-text-chat
description: "use this when customizing Roblox text chat with TextChatService: custom TextChannel channels, TextChatCommand commands, system messages with TextChannel:DisplaySystemMessage, chat tags or name colors through OnIncomingMessage, proximity or permission delivery with ShouldDeliverCallback, or migrating from legacy chat (TextChatService, Chat anpassen, Chat-Befehl, Systemnachricht, Chat-Tag, ShouldDeliverCallback, Legacy Chat migrieren)."
metadata:
  version: "1.0.1"
  status: "unverified"
  basis: "Roblox creator docs: chat/in-experience-text-chat (live page opened 2026-12-28). 2026-12-29: TextChatService reference lists RBXHelpCommand with alias /help; DisplaySystemMessage is client-only and not filtered; ChatVersion is deprecated in new experiences. Example uses /gamehelp and does not log unfiltered text."
  not-checked: "code was not run in Roblox Studio; Luau syntax checked locally"
  resources: "references/background.md"
  tags: "roblox, textchatservice, textchannel, textchatcommand, chat, luau"
  example-task: "Add a /help chat command and a colored name tag for a team, and show a system message when a round starts."
---
# Build custom Roblox text chat

## When to use / not
- Use when chat needs custom channels, commands, system messages, tags, or delivery rules.
- Not for filtering text that players write outside chat, such as signs or pet names; that uses TextService filtering.
- Never build player conversation with text boxes or remote events instead of TextChatService.
- Never yield inside a chat callback; yielding blocks the chat system.

## Steps
1. **Use TextChatService:** it manages chat filtering, moderation and permissions. Chat messages are filtered automatically per player, so chat does not need manual filtering. If platform-integrated chat is enabled, custom chat must use Roblox's native systems and message content is not accessible in code.
2. **Channels:** `TextChannel` instances must be parented to `TextChatService`. If `CreateDefaultTextChannels` is true, `RBXGeneral` and `RBXSystem` are created automatically. Several channels with the same name can cause unintended behavior in the default chat window. `TextChannel:AddUserAsync()` adds a user as a `TextSource`.
3. **Commands:** parent a `TextChatCommand` to `TextChatService` and set `PrimaryAlias` or `SecondaryAlias`. A matching message fires `TextChatCommand.Triggered`. Default commands exist when `CreateDefaultCommands` is true.
4. **System messages:** `TextChannel:DisplaySystemMessage()` displays a system message to the local user in that channel. It runs only on the client and the message is not filtered automatically, so show only trusted system text. To hide the chat window, set `ChatWindowConfiguration.Enabled = false`.
5. **Delivery rules:** define `TextChannel.ShouldDeliverCallback` on the server only. It runs for each `TextSource` in the channel and returns a boolean, for example for proximity chat or to stop certain users from reaching others.
6. **Appearance:** define `TextChatService.OnIncomingMessage` on the client only and return `TextChatMessageProperties` to add colors or tags with rich text. `OnBubbleAdded` and `OnChatWindowAdded` style bubbles and the chat window separately.
7. **Migrate legacy chat:** `TextChatService.ChatVersion` is deprecated in newly created experiences, where `TextChatService` is enabled automatically. Only in older places that still show the switch, select `TextChatService` and set `ChatVersion` to `TextChatService`. Replacements: `Players:Chat()` becomes `TextChannel:SendAsync()`, legacy chat callbacks become `SendingMessage` and `OnIncomingMessage`, chat modules become `TextChatCommand`, and `ChatMakeSystemMessage` becomes `DisplaySystemMessage()`. There is no direct `SetExtraData`; use callbacks and rich text instead.

## Pitfalls
- Defining `ShouldDeliverCallback` on the client, or the display callbacks on the server.
- Yielding in a callback.
- Duplicate channel names.

```luau
--!strict
-- Script in ServerScriptService: a custom help command. /help is used by the default RBXHelpCommand.
local TextChatService = game:GetService("TextChatService")

local help = Instance.new("TextChatCommand")
help.PrimaryAlias = "/gamehelp"
help.Parent = TextChatService

help.Triggered:Connect(function(originTextSource: TextSource, unfilteredText: string)
	-- Runs where the command was triggered; show help to that user if needed.
	-- Do not log unfiltered player text or user IDs. Show trusted help text to this user if needed.
end)
```

Background and sources: [references/background.md](references/background.md).
