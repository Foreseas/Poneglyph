# Build a Roblox Studio plugin — Background

## What a plugin is
A plugin extends Studio. Community plugins can be installed from the Creator Store; own plugins are saved locally or published to the inventory and Toolbox. Plugins distributed on the Creator Store can be free or sold.

## Development loop
1. Enable **Plugin Debugging Enabled** (Studio settings, **Studio** section) to expose `PluginDebugService`.
2. Insert a `Script` in `ServerStorage`, add the code, select it, **Plugins** > **Save as Local Plugin**, **Save**.
3. The plugin appears in `PluginDebugService` and starts running.
4. Delete the original in `ServerStorage` and work on the copy in `PluginDebugService`.
5. Right-click the plugin: **Save and Reload Plugin** to save edits, **Reload Plugin** to reload without saving (for example to step through with a breakpoint). Right-click `PluginDebugService`: **Save and Reload All Plugins in Debugger** (`Ctrl+Shift+L` / `⌘+Shift+L`).

## Toolbar and selection
- `plugin:CreateToolbar(name)` creates a section in the **Plugins** tab and a folder in the Plugins menu.
- `PluginToolbar:CreateButton(buttonId, tooltip, iconname, text?)` creates the button; the first argument is the button ID, and the optional `text` is the label; `Click` fires when it is clicked. `ClickableWhenViewportHidden` lets it be clicked while the 3D viewport is hidden.
- `Selection:Get()` returns selected instances. `Selection:Set()`, `Add()` and `Remove()` change the selection; `SelectionChanged` fires on changes.
- The global `plugin` object is available in plugin scripts.

## Undo and redo
`ChangeHistoryService:TryBeginRecording(name, displayName?)` starts a recording and returns an identifier, or `nil` if the plugin already has a recording in progress or the user is in a solo playtest. Call it before making changes. `FinishRecording(identifier, operation, finalOptions?)` completes it:
- `Enum.FinishRecordingOperation.Commit`: adds the changes as a new waypoint.
- `Enum.FinishRecordingOperation.Cancel`: discards the recording and reverts its changes; the identifier is ignored, so a plugin can cancel its own recording without knowing it.
- `Enum.FinishRecordingOperation.Append`: merges into the preceding waypoint.

Only one recording per plugin can be active at a time. Reloading a plugin does not cancel its ongoing recordings; store the last identifier in an attribute so the plugin can cancel it when it reloads. The multi-line Command Bar also uses recordings.

`SetWaypoint` will be deprecated soon in favor of `TryBeginRecording`.

## Dock widgets
`Plugin:CreateDockWidgetPluginGuiAsync(pluginGuiId, dockWidgetPluginGuiInfo)` yields and returns a `DockWidgetPluginGui`. `pluginGuiId` should be unique and consistent; it saves the dock state and other details. The older `CreateDockWidgetPluginGui` is deprecated and superseded by the Async version.

`DockWidgetPluginGuiInfo.new(InitialDockState?, InitialEnabled?, InitialEnabledShouldOverrideRestore?, FloatingXSize?, FloatingYSize?, MinWidth?, MinHeight?)`:
- `InitialDockState` defaults to `Enum.InitialDockState.Right`; `InitialEnabled` defaults to false.
- If a widget with the same `pluginGuiId` existed in an earlier Studio session, its saved enabled state is reloaded unless `InitialEnabledShouldOverrideRestore` is true.
- `FloatingXSize`/`FloatingYSize` apply when the initial state is floating. Each platform enforces its own absolute minimum size.

Parent UI elements such as frames and buttons to the returned widget and toggle `widget.Enabled`.

## Settings and cleanup
- `Plugin:GetSetting(key)` / `Plugin:SetSetting(key, value)` persist plugin settings.
- `Plugin.Unloading` fires immediately before the plugin stops (disabled, uninstalled, about to be updated, place closing). Remove instances the plugin added to the DataModel. Plugin toolbars, toolbar buttons and plugin GUIs are cleaned up automatically.

## Publishing
Select the plugin script, **Plugins** > **Publish as Plugin**. Optionally set a 512×512 thumbnail, name, description and creator, then **Submit**. It appears in the Toolbox under **Inventory** and **Creations**.

## Dock widget example (`--!strict`)
```luau
--!strict
-- Plugin script: toolbar button toggles a dock widget that shows the selection count.
local Selection = game:GetService("Selection")

local toolbar = plugin:CreateToolbar("Selection Tools")
local toggle = toolbar:CreateButton("Selection Info", "Show or hide the selection panel", "")
toggle.ClickableWhenViewportHidden = true

local info = DockWidgetPluginGuiInfo.new(Enum.InitialDockState.Right, false, false, 240, 120, 160, 80)
local widget = plugin:CreateDockWidgetPluginGuiAsync("SelectionInfoWidget_v1", info)
widget.Title = "Selection Info"

local label = Instance.new("TextLabel")
label.Size = UDim2.fromScale(1, 1)
label.BackgroundTransparency = 1
label.Parent = widget

local function refresh()
	label.Text = string.format("%d selected", #Selection:Get())
end

toggle.Click:Connect(function()
	widget.Enabled = not widget.Enabled
	toggle:SetActive(widget.Enabled)
	refresh()
end)

Selection.SelectionChanged:Connect(refresh)

plugin.Unloading:Connect(function()
	plugin:SetSetting("SelectionInfoEnabled", widget.Enabled)
end)

refresh()
```

## Sources
- https://create.roblox.com/docs/studio/plugins
- https://create.roblox.com/docs/reference/engine/classes/Plugin
- https://create.roblox.com/docs/reference/engine/datatypes/DockWidgetPluginGuiInfo
- https://create.roblox.com/docs/reference/engine/classes/ChangeHistoryService
- https://create.roblox.com/docs/reference/engine/classes/Selection
