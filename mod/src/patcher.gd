extends RefCounted
# Edits the game's own scripts in memory. Nothing on disk is changed.

var errors: Array[String] = []

const S := "res://Scripts/"

# path -> list of [old, new]; every "old" must appear exactly once.
const EDITS := {
	"Autoloads/State.gd": [
		["const path: String = \"user://game.sav\"", "var path: String = \"user://ap_saves/none.sav\""],
		["\tprestiges = 0\n\t_reset_prestige()\n\tStats.reset()\n",
			"\tprestiges = 0\n\t_reset_prestige()\n\tStats.reset()\n\tAPMod.clear_progress()\n"],
		["\t\tStats.process_upgrade(upgrade, i)", "\t\tAPMod.bought(\"shop\", upgrade.id, i+1)"],
		["\t\tStats.process_dream_upgrade(upgrade, i)", "\t\tAPMod.bought(\"dream\", upgrade.id, i+1)"],
		["\tif not Stats.retain_location_unlocks:\n\t\tunlocked_locations = 1\n", ""],
		["\t\"version\": 0,", "\t\"version\": 0,\n\t\t\"ap\": APMod.get_save_data(),"],
		["\t\tcompleted_dialogues = save.completed_dialogues\n",
			"\t\tcompleted_dialogues = save.completed_dialogues\n\t\tAPMod.set_save_data(save.get(\"ap\", {}))\n"],
		["\t\tunlocked_locations = save.unlocked_locations\n", ""],
		["\tif owned_relics.is_empty():\n", "\tAPMod.check(\"relic:\" + relic.id)\n\tif owned_relics.is_empty():\n"],
	],
	"Autoloads/Stats.gd": [
		["gold_per_min = gold_per_person*get_total_people_per_min()",
			"gold_per_min = gold_per_person*get_total_people_per_min()*APMod.gold_multiplier"],
		["func get_upgrade_desc(upgrade: Upgrade, curr_level: int) -> String:\n",
			"func get_upgrade_desc(upgrade: Upgrade, curr_level: int) -> String:\n\tif upgrade.id != \"Wish\" and upgrade.id != \"Prestige\": return APMod.describe(\"shop\", upgrade.id, curr_level+1)\n"],
		["func get_dream_upgrade_desc(upgrade: DreamUpgrade, curr_level: int) -> String:\n",
			"func get_dream_upgrade_desc(upgrade: DreamUpgrade, curr_level: int) -> String:\n\treturn APMod.describe(\"dream\", upgrade.id, curr_level+1)\n"],
	],
	"DreamTree/DreamTreeNode.gd": [
		["func refresh_ui() -> void:\n", "func refresh_ui() -> void:\n\tAPMod.tint_tile(self)\n"],
	],
	"DreamTree/DreamTree.gd": [
		["\tRefs.dream_tooltip.load_node(node)\n", "\tAPMod.wrap_tooltip(Refs.dream_tooltip)\n\tRefs.dream_tooltip.load_node(node)\n"],
	],
	"MainMenu.gd": [
		["\tcontinue_btn.visible = State.has_save()", "\tAPMod.menu_opened(self)"],
		["\tvar curr_scn_str: String = State.load_save()",
			"\tif not APMod.begin_play(): return\n\tvar curr_scn_str: String = State.load_save()\n\tAPMod.play_loaded()"],
	],
	"Upgrades/UpgradeEntry.gd": [
		["\tbuy_btn.pressed.connect(_on_buy_btn_pressed)\n",
			"\tbuy_btn.pressed.connect(_on_buy_btn_pressed)\n\tupgrade_details.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART\n\tupgrade_details.custom_minimum_size.x = 200\n"],
		["\"[center]%s[/center]\"%upgrade.name", "\"[center]%s[/center]\"%APMod.shop_title(upgrade)"],
	],
	"Upgrades/UpgradesPopup.gd": [
		["\tvar cost: int = entry.get_cost()", "\tvar cost: float = entry.get_cost()"],
	],
	"Locations/LocationPicker.gd": [
		["\tif State.unlocked_locations < locations.size():\n\t\tvar next_loc: Location = locations[State.unlocked_locations]\n\t\tvar entry: LocationEntry = _add_location(next_loc)\n\t\tgrid.move_child(entry, 0)\n\t\tentry.set_locked()\n",
			"\t_ap_add_funding()\n"],
		["\t\tfee_popup.load_unlock_location(entry.location)\n\t\tawait Defer.new_frame\n",
			"\t\tfee_popup.load_unlock_location(entry.location)\n\t\tawait Defer.new_frame\n\t\tawait Defer.new_frame\n\t\tfee_popup.reset_size()\n"],
		["\t\tState.unlocked_locations += 1\n", "\t\tAPMod.fund_site(entry.location.id)\n"],
		["\t\tentry.unlock()\n", "\t\tRefs.location_tooltip.hide()\n\t\tentry.queue_free()\n\t\t_ap_add_funding()\n"],
		["func _add_location(location: Location, parent",
			"func _ap_add_funding() -> void:\n\tvar next_loc: Location = APMod.next_funding()\n\tif next_loc:\n\t\tvar entry: LocationEntry = _add_location(next_loc)\n\t\tgrid.move_child(entry, 0)\n\t\tentry.set_locked()\n\nfunc _add_location(location: Location, parent"],
	],
	"Locations/LocationEntry.gd": [
		["\"[center]???\\n%s[/center]\"", "\"[center]Fund Site\\n%s[/center]\""],
	],
	"Museum/ExcavationFeePopup.gd": [
		["\tlabel.text = \"[center]Pay %s to unlock %s?[/center]\" % [\n\t\tUtils.gold(location.unlock_cost),\n\t\tUtils.colored(location.name, MyColors.BLUE),\n\t]",
			"\tlabel.text = \"[center]Pay %s to fund %s?\\n%s[/center]\" % [\n\t\tUtils.gold(location.unlock_cost),\n\t\tUtils.colored(location.name, MyColors.BLUE),\n\t\tAPMod.reward_text(\"fund:\" + location.id),\n\t]\n\tlabel.custom_minimum_size.x = 130"],
	],
	"Digging/DigScene.gd": [
		["\tState.add_location_xp(location, found_relics.size())",
			"\tState.add_location_xp(location, found_relics.size())\n\tAPMod.dig_finished(location)"],
		["func _ending() -> void:\n", "func _ending() -> void:\n\tAPMod.nightmare_found()\n"],
	],
}

const PRESTIGE := "func prestige() -> void:\n\t_reset_prestige()\n\tAPMod.rebuild()\n\n"
# These autoloads already have a node, so the node gets a new script instead of a reload.
const LIVE := {"Autoloads/State.gd": "State", "Autoloads/Stats.gd": "Stats"}


func apply(tree: SceneTree) -> bool:
	var sources := {}
	for file: String in EDITS:
		var script: GDScript = load(S + file)
		var source: String = script.source_code.replace("\r\n", "\n")
		for edit: Array in EDITS[file]:
			if source.count(edit[0]) != 1:
				errors.append("%s: %s" % [file, edit[0].strip_edges().left(50)])
			source = source.replace(edit[0], edit[1])
		if file == "Autoloads/State.gd":
			var from := source.find("func prestige() -> void:")
			var to := source.find("# Called after you exit Dream Tree.")
			if from < 0 or to < from: errors.append("State.gd: prestige")
			else: source = source.substr(0, from) + PRESTIGE + source.substr(to)
		sources[file] = source
	if errors: return false

	for file: String in EDITS:
		if file in LIVE:
			var script := GDScript.new()
			script.source_code = sources[file]
			if script.reload() != OK: errors.append(file + ": reload")
			else: tree.root.get_node(LIVE[file]).set_script(script)
		else:
			var script: GDScript = load(S + file)
			script.source_code = sources[file]
			if script.reload() != OK: errors.append(file + ": reload")
	# Multipliers and sent items make Steam achievements meaningless, so leave them alone.
	var steam := GDScript.new()
	steam.source_code = "extends \"res://Scripts/Autoloads/MySteam.gd\"\nfunc set_achievement(_id: String, _store: bool = true) -> void: pass\n"
	if steam.reload() == OK: tree.root.get_node("MySteam").set_script(steam)
	return errors.is_empty()
