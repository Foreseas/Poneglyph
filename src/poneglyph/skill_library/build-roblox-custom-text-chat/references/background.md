# Build custom Roblox text chat — Background

## Callbacks
| Callback | Where | Returns |
| --- | --- | --- |
| TextChannel.ShouldDeliverCallback | server only | boolean |
| TextChatService.OnIncomingMessage | client only | TextChatMessageProperties |
| TextChannel.OnIncomingMessage | client only | TextChatMessageProperties |
| TextChatService.OnBubbleAdded | client only | BubbleChatMessageProperties |
| TextChatService.OnChatWindowAdded | client only | ChatWindowMessageProperties |

All callbacks must be non-yielding.

## Message flow
The sending client calls `TextChannel:SendAsync()`. A command fires `TextChatCommand.Triggered` and stops there. A normal message fires `SendingMessage` locally and goes to the server, which uses `ShouldDeliverCallback` and then filtering before delivery.

## UI configuration
`ChatWindowConfiguration`, `ChatInputBarConfiguration`, `ChannelTabsConfiguration` and `BubbleChatConfiguration` control the default UI. `ChatWindowConfiguration.Enabled` hides the chat window.

## Sources
- https://create.roblox.com/docs/chat/in-experience-text-chat
