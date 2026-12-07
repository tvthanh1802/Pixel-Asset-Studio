"""Portable Godot editor bridge; exports only, never edits a game project."""
import json
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from src.core.registry import validate
from src.quality.acceptance import acceptance_report

ADDON = "addons/pixel_asset_bridge/"
CATALOG_VERSION = 1
MAX_CATALOG = 16 * 1024 * 1024
PLUGIN_CFG = '''[plugin]
name="Pixel Asset Bridge"
description="Read-only asset production catalog and navigation"
author="Pixel Asset Studio"
version="1.0"
script="bridge.gd"
'''
PLUGIN_SCRIPT = '''@tool
extends EditorPlugin

var panel: VBoxContainer
var summary: Label
var search: LineEdit
var only_issues: CheckButton
var listing: ItemList
var dialog: FileDialog
var rows: Array = []
var visible_rows: Array = []
var page := 0
const PAGE_SIZE := 100
const MAX_BYTES := 16777216

func _enter_tree() -> void:
	panel = VBoxContainer.new()
	panel.name = "Pixel Assets"
	panel.custom_minimum_size = Vector2(340, 260)
	var toolbar := HBoxContainer.new()
	panel.add_child(toolbar)
	var load_button := Button.new()
	load_button.text = "Load catalog"
	toolbar.add_child(load_button)
	load_button.pressed.connect(func(): dialog.popup_centered_ratio(0.75))
	dialog = FileDialog.new()
	dialog.file_mode = FileDialog.FILE_MODE_OPEN_FILE
	dialog.access = FileDialog.ACCESS_FILESYSTEM
	dialog.filters = PackedStringArray(["*.json ; Pixel asset catalog"])
	panel.add_child(dialog)
	dialog.file_selected.connect(_load_catalog)
	search = LineEdit.new()
	search.placeholder_text = "Search asset / sheet"
	panel.add_child(search)
	search.text_changed.connect(func(_value): page = 0; _render())
	only_issues = CheckButton.new()
	only_issues.text = "Only issues"
	panel.add_child(only_issues)
	only_issues.toggled.connect(func(_value): page = 0; _render())
	summary = Label.new()
	summary.text = "Load a catalog exported from Pixel Asset Studio."
	summary.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	panel.add_child(summary)
	listing = ItemList.new()
	listing.size_flags_vertical = Control.SIZE_EXPAND_FILL
	panel.add_child(listing)
	listing.item_activated.connect(_navigate)
	var pager := HBoxContainer.new()
	panel.add_child(pager)
	for step in [-1, 1]:
		var button := Button.new()
		button.text = "Previous" if step < 0 else "Next"
		pager.add_child(button)
		button.pressed.connect(_move.bind(step))
	add_control_to_dock(DOCK_SLOT_RIGHT_BL, panel)

func _exit_tree() -> void:
	if is_instance_valid(panel):
		remove_control_from_docks(panel)
		panel.queue_free()
	rows.clear()
	visible_rows.clear()

func _load_catalog(path: String) -> void:
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null or file.get_length() > MAX_BYTES:
		summary.text = "Cannot read catalog (maximum 16 MB)."
		return
	var parsed: Variant = JSON.parse_string(file.get_as_text())
	if not parsed is Dictionary:
		summary.text = "Invalid catalog JSON."
		return
	if parsed.get("schema") != 1 or not parsed.get("assets") is Array:
		summary.text = "Unsupported catalog schema."
		return
	var next_rows: Array = []
	var project_name: String = str(parsed.get("project_name", ""))
	if project_name != str(ProjectSettings.get_setting("application/config/name", "")):
		summary.text = "Project name differs. Check the catalog source."
		# Don't accept a catalog for another project.
		return
	var pattern := RegEx.new()
	pattern.compile("^assets/(sprites|tilesets)/([a-z0-9_-]+/)*[a-z0-9_-]+[.]png$")
	for entry in parsed["assets"]:
		if not entry is Dictionary:
			continue
		if not entry.get("path") is String or pattern.search(entry["path"]) == null:
			continue
		next_rows.append(entry)
	rows = next_rows
	page = 0
	_render()

func _move(step: int) -> void:
	page += step
	_render()

func _render() -> void:
	var filtered: Array = []
	var query := search.text.to_lower()
	for entry in rows:
		var label := str(entry.get("path", "")) + " " + str(entry.get("sheet", ""))
		if not query.is_empty() and not label.to_lower().contains(query):
			continue
		if only_issues.button_pressed and entry.get("state") == "match" and FileAccess.file_exists("res://" + entry["path"]):
			continue
		filtered.append(entry)
	var pages := maxi(1, ceili(float(filtered.size()) / PAGE_SIZE))
	page = clampi(page, 0, pages - 1)
	visible_rows = filtered.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE)
	listing.clear()
	for entry in visible_rows:
		var status := str(entry.get("state", "unknown"))
		if not FileAccess.file_exists("res://" + entry["path"]):
			status = "missing now"
		listing.add_item("[%s] %s" % [status, entry["path"]])
	summary.text = "%d assets | Page %d/%d | Hash status is a Studio snapshot" % [filtered.size(), page + 1, pages]

func _navigate(index: int) -> void:
	if index < 0 or index >= visible_rows.size():
		return
	var resource := "res://" + str(visible_rows[index]["path"])
	if FileAccess.file_exists(resource):
		get_editor_interface().get_file_system_dock().navigate_to_path(resource)
	else:
		summary.text = "Asset missing: " + resource
'''

def project_name(root):
    # Godot config/name is an optional quoted string. Match the editor default if absent.
    for line in (root/"project.godot").read_text(encoding="utf-8-sig").splitlines():
        m=re.fullmatch(r'\s*config/name\s*=\s*("(?:[^"\\]|\\.)*")\s*',line)
        if m:
            try:return json.loads(m.group(1))
            except ValueError:break
    return ""

def catalog(reg,project):
    report=acceptance_report(reg,project)
    statuses={(r["sheet"],r["path"]):r["state"] for r in report["records"] if r["state"] not in ("reference_missing","reference_unsafe")}
    assets=[]
    for row in reg.rows():
        spec=validate(json.loads(row["spec"]))
        for cell in spec["cells"]:
            assets.append(dict(path=cell["path"],sheet=row["id"],name=cell["name"],
                               width=spec["width"],height=spec["height"],
                               state=statuses.get((row["id"],cell["path"]),row["status"])))
    return dict(schema=CATALOG_VERSION,project_name=project_name(Path(report["project"])),
                created=datetime.now(timezone.utc).isoformat(),assets=assets,
                static_pass=report["static_pass"],runtime_verified=False)

def export_catalog(reg,project,dest):
    data=catalog(reg,project)
    raw=json.dumps(data,ensure_ascii=False,indent=2).encode()
    if len(raw)>MAX_CATALOG:raise ValueError("Catalog exceeds 16 MB")
    with Path(dest).open("xb") as f:f.write(raw)
    return len(data["assets"])

def export_addon(dest):
    with Path(dest).open("xb") as out:
        with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as z:
            z.writestr(ADDON+"plugin.cfg",PLUGIN_CFG)
            z.writestr(ADDON+"bridge.gd",PLUGIN_SCRIPT)
