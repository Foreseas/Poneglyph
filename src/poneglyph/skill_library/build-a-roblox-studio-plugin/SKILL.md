---
name: build-a-roblox-studio-plugin
description: "use this when building, debugging or publishing a Roblox Studio plugin — adding a toolbar button with plugin:CreateToolbar and PluginToolbar:CreateButton, acting on the current Selection, making plugin changes undoable with ChangeHistoryService:TryBeginRecording and FinishRecording, opening a dock widget with Plugin:CreateDockWidgetPluginGuiAsync, saving settings with Plugin:GetSetting/SetSetting, cleaning up on Plugin.Unloading, debugging with PluginDebugService, and saving or publishing the plugin (Studio-Plugin, Plugin erstellen, Toolbar-Button, Dock-Widget, Rückgängig, Undo, Roblox Studio)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox live creator docs opened 2026-12-27 (markdown versions, HTTP 200): studio/plugins (Plugin Debugging Enabled, toolbar and button, Selection, Save as Local Plugin, Save and Reload, ChangeHistoryService recordings and caveats, Publish as Plugin), reference/engine/classes/Plugin (CreateDockWidgetPluginGuiAsync and deprecated CreateDockWidgetPluginGui, GetSetting/SetSetting, Unloading), reference/engine/datatypes/DockWidgetPluginGuiInfo (constructor defaults, saved enabled state), reference/engine/classes/ChangeHistoryService (TryBeginRecording returns nil on failure, FinishRecording operations, SetWaypoint deprecated soon), reference/engine/classes/Selection (Get, SelectionChanged). 2026-12-29: PluginToolbar:CreateButton parameters checked in the engine reference (buttonId, tooltip, iconname, text). Recording is closed with Cancel when the edit fails."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; plugin install, widget docking, undo/redo and publishing were not tried in Studio"
  resources: "references/background.md"
  tags: "roblox, studio, plugin, toolbar, dock-widget, change-history-service, selection, undo"
  example-task: "Build a Studio plugin with a toolbar button that sets the selected parts to Neon, can be undone with Ctrl+Z, and remembers a setting between sessions."
---
# Build a Roblox Studio plugin

## When to use / not
- Use when a repeated Studio task should become a toolbar button, a dock widget or a saved local plugin.
- Use when plugin changes cannot be undone, a plugin loses its settings, or a reloaded plugin leaves duplicates behind.
- Not for connecting an AI agent to Studio through the Studio MCP server.
- Not for game scripts that run for players; plugins run in Studio with plugin security.
- Never install or run plugin code from an unknown source without reading it first; plugins can change the open place.

## Steps
1. **Enable debugging:** turn on **Plugin Debugging Enabled** in the **Studio** section of Studio settings. This exposes `PluginDebugService`, which helps reload and save plugin code.
2. **Create the script:** insert a `Script` in `ServerStorage`, paste the plugin code, select it and choose **Save as Local Plugin** in the **Plugins** menu. Then delete the original script in `ServerStorage` and keep editing the copy inside `PluginDebugService`, otherwise changes may land in the wrong script.
3. **Add a toolbar button:** `plugin:CreateToolbar("Custom")` creates a toolbar section and Plugins menu folder; `toolbar:CreateButton(buttonId, tooltip, iconname, text?)` adds the button. The first argument is a stable ID, not the label; pass the visible label as the optional fourth argument if the button shows text. Connect `button.Click`. Set `ClickableWhenViewportHidden = true` if the button must work while the 3D viewport is hidden.
4. **Read the selection:** `Selection:Get()` returns the selected instances; use the first one or fall back to a default parent. `Selection.SelectionChanged` fires when the selection changes.
5. **Make changes undoable:** call `ChangeHistoryService:TryBeginRecording(name)` before changing the place, then `FinishRecording(recording, Enum.FinishRecordingOperation.Commit)`. `TryBeginRecording` returns `nil` if this plugin already has a recording in progress or the user is in a solo playtest; stop in that case. `Cancel` reverts the recorded changes, `Append` merges them into the previous waypoint. `SetWaypoint` will be deprecated soon in favor of `TryBeginRecording`.
6. **Add a dock widget if needed:** `plugin:CreateDockWidgetPluginGuiAsync(pluginGuiId, info)` with a unique, consistent `pluginGuiId`, which saves the widget's dock state. `CreateDockWidgetPluginGui` is deprecated and superseded by the Async version. `DockWidgetPluginGuiInfo.new(initialDockState, initialEnabled, overrideRestore, floatingX, floatingY, minWidth, minHeight)` defaults to `Enum.InitialDockState.Right` and disabled; a saved enabled state from an earlier session is restored unless `InitialEnabledShouldOverrideRestore` is true.
7. **Persist settings:** `plugin:GetSetting(key)` and `plugin:SetSetting(key, value)` store plugin settings.
8. **Clean up:** `Plugin.Unloading` fires right before the plugin stops (disabled, uninstalled, updated, place closing). Remove instances the plugin added to the DataModel; toolbars, buttons and plugin widgets are cleaned up automatically. Reloading does not cancel an ongoing recording, so store the last recording identifier in an attribute and cancel it on reload.
9. **Iterate and publish:** right-click the plugin in `PluginDebugService` and choose **Save and Reload Plugin** or **Reload Plugin**. To share it, select the plugin script and choose **Publish as Plugin**; an optional 512×512 thumbnail, name, description and creator can be set.

## Pitfalls
- Editing the original script in `ServerStorage` instead of the plugin copy in `PluginDebugService`.
- Changing the place without a recording, so Ctrl+Z cannot undo the plugin action.
- Ignoring a `nil` result from `TryBeginRecording` and calling `FinishRecording` anyway.
- Using a new `pluginGuiId` each time, which loses the saved dock state.
- Leaving plugin-created instances behind after unload or reload.

```luau
--!strict
-- Plugin script: set selected BaseParts to Neon, undoable as one step.
local ChangeHistoryService = game:GetService("ChangeHistoryService")
local Selection = game:GetService("Selection")

local toolbar = plugin:CreateToolbar("Example Plugin")
local button = toolbar:CreateButton("Neon it up", "Set selected parts to Neon", "")

button.Click:Connect(function()
	local recording = ChangeHistoryService:TryBeginRecording("Set selection to neon")
	if not recording then
		return
	end
	local ok, err = pcall(function()
		for _, instance in Selection:Get() do
			if instance:IsA("BasePart") then
				instance.Material = Enum.Material.Neon
			end
		end
	end)
	if ok then
		ChangeHistoryService:FinishRecording(recording, Enum.FinishRecordingOperation.Commit)
	else
		ChangeHistoryService:FinishRecording(recording, Enum.FinishRecordingOperation.Cancel)
		warn("Could not set selection to neon:", err)
	end
end)
```

Background, dock widget example and sources: [references/background.md](references/background.md).
