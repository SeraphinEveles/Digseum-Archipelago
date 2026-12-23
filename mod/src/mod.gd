extends Node
# Connects Digseum to Archipelago. Bought levels are checks; effects come only from received items.

const Patcher = preload("res://digseum_ap/patcher.gd")
const Ui = preload("res://digseum_ap/ui.gd")
const GOAL_NIGHTMARE := 0
const GOAL_ASTRAL := 1
const GOAL_DREAM_TREE := 2

var loc_ids := {}    # key -> location id
var loc_keys := {}   # location id -> key
var item_keys := {}  # item id -> key
var dream_goal: Array = []

var gold_multiplier: int = 1
var fragment_multiplier: int = 1
var goal: int = 0

var connected := false   # talking to the server right now
var has_slot := false    # connected at least once, so slot data is known
var playing := false     # a slot's save is loaded
var slot_id := ""
var items: Array = []    # keys of received items, in order
var item_from: Array = []

# Saved with the game
var checked := {}        # keys of checks done here
var items_used: int = 0  # how many received items have had one-time effects applied
var goal_done := false

var ui: CanvasLayer
var menu: Node


func _ready() -> void:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://digseum_ap/data.json"))
	for key: String in data.locations:
		loc_ids[key] = int(data.locations[key])
		loc_keys[int(data.locations[key])] = key
		if key.begins_with("dream:"): dream_goal.append(key)
	for key: String in data.items: item_keys[int(data.items[key])] = key

	ui = Ui.new()
	add_child(ui)
	var patcher = Patcher.new()
	if not patcher.apply(get_tree()):
		ui.fail("This version of Digseum isn't supported by the\nArchipelago mod, so the game may not work properly.\n" + "\n".join(patcher.errors.slice(0, 3)))
		for e in patcher.errors: push_error("Digseum Archipelago: " + e)
		return
	DirAccess.make_dir_recursive_absolute("user://ap_saves")

	Archipelago.AP_GAME_NAME = "Digseum"
	Archipelago.AP_CLIENT_VERSION = Version.val(0, 1, 0)
	Archipelago.connected.connect(_on_connected)
	Archipelago.disconnected.connect(_on_disconnected)
	Archipelago.connectionrefused.connect(func(_c, json): ui.set_status("Refused: " + ", ".join(json.get("errors", ["unknown"]))))
	Archipelago.connect_step.connect(func(text):
		if not text.begins_with("ERR"): ui.set_status(text))
	Archipelago.status_updated.connect(func():
		if connected and Archipelago.status != AP.APStatus.PLAYING: _on_disconnected())
	Archipelago.remove_location.connect(func(_id): _merge_soon())
	ui.ready_ui()


# --- Connection ---------------------------------------------------------------

func connect_to(address: String, slot: String, password: String) -> void:
	address = address.strip_edges().trim_prefix("wss://").trim_prefix("ws://").trim_prefix("archipelago://")
	var port := "38281"
	var colon := address.rfind(":")
	if colon >= 0:
		port = address.substr(colon + 1)
		address = address.substr(0, colon)
	Archipelago.ap_connect(address, port, slot.strip_edges(), password)

func _on_connected(conn: ConnectionInfo, _json: Dictionary) -> void:
	var id := "%s_%d_%d" % [conn.seed_name.validate_filename(), conn.team_id, conn.player_id]
	if playing and id != slot_id:
		ui.set_status("That is a different slot or seed.")
		ui.toast("Return to the main menu to change slots.")
		Archipelago.ap_disconnect()
		return
	var slot: Dictionary = conn.slot_data
	if int(slot.get("format", 0)) != 1:
		ui.set_status("This seed needs a different mod version.")
		Archipelago.ap_disconnect()
		return
	if id != slot_id:
		items = []
		item_from = []
	slot_id = id
	gold_multiplier = int(slot.gold_multiplier)
	fragment_multiplier = int(slot.dream_fragment_multiplier)
	goal = int(slot.goal)
	connected = true
	has_slot = true
	conn.obtained_items.connect(func(_new): _items_changed(conn))
	conn.force_scout_all()
	ui.set_status("Connected as " + conn.get_player_name(-1, false))
	_refresh_menu()
	if playing:
		_merge_server()
		_send_missing()
		Archipelago.set_client_status(AP.ClientStatus.CLIENT_PLAYING)

func _on_disconnected() -> void:
	connected = false
	ui.set_status("Disconnected")
	_refresh_menu()

func _items_changed(conn: ConnectionInfo) -> void:
	var before := items.size()
	items = []
	item_from = []
	for item: NetworkItem in conn.received_items:
		items.append(item_keys.get(item.id, ""))
		item_from.append([item.get_name(), conn.get_player_name(item.src_player_id, false),
				item.src_player_id == conn.player_id])
	if not playing: return
	if items.size() > before: _announce(before)
	rebuild()
	_use_items()

func _announce(from: int) -> void:
	if items.size() - from > 6:
		ui.toast("Received %d items" % (items.size() - from))
		return
	for i in range(from, items.size()):
		ui.toast("Got %s" % item_from[i][0] if item_from[i][2] else "Got %s from %s" % [item_from[i][0], item_from[i][1]])


# --- Menu and saves -----------------------------------------------------------

func menu_opened(scene: Node) -> void:
	menu = scene
	playing = false
	menu.new_game_btn.hide()
	menu.continue_btn.string = "Play"
	ui.show_panel(true)
	_refresh_menu()

func _refresh_menu() -> void:
	if is_instance_valid(menu): menu.continue_btn.visible = connected

func begin_play() -> bool:
	if not connected: return false
	State.set("path", "user://ap_saves/%s.sav" % slot_id)
	return true

func clear_progress() -> void:
	checked = {}
	items_used = 0
	goal_done = false

func get_save_data() -> Dictionary:
	return {"checked": checked.keys(), "items_used": items_used, "goal_done": goal_done}

func set_save_data(data: Dictionary) -> void:
	for key: String in data.get("checked", []): checked[key] = true
	items_used = data.get("items_used", 0)
	goal_done = data.get("goal_done", false)

func play_loaded() -> void:
	playing = true
	ui.show_panel(false)
	rebuild()
	if items.size() > items_used: _announce(items_used)
	_use_items()
	_merge_server()
	_send_missing()
	if connected: Archipelago.set_client_status(AP.ClientStatus.CLIENT_PLAYING)
	_check_tree_goal()


# --- Received items -----------------------------------------------------------

# Recalculate every stat from scratch, from the received items.
func rebuild() -> void:
	Stats.reset()
	var counts := {}
	for key: String in items: counts[key] = counts.get(key, 0) + 1
	for key: String in counts:
		if key.begins_with("shop:"):
			var upgrade: Upgrade = UpgradeStore.search(key.trim_prefix("shop:"))
			for i in mini(counts[key], upgrade.max_level()): Stats.process_upgrade(upgrade, i)
		elif key.begins_with("dream:"):
			var upgrade: DreamUpgrade = UpgradeStore.search_dream(key.trim_prefix("dream:"))
			for i in mini(counts[key], upgrade.get_max_level()): Stats.process_dream_upgrade(upgrade, i)
	State.unlocked_locations = 1 + mini(counts.get("site", 0), 12)
	Stats.dream_frag_value *= fragment_multiplier
	State.recalculate_gold_per_person()

# One-time effects, tracked in the save so they are never applied twice.
func _use_items() -> void:
	while items_used < items.size():
		match items[items_used]:
			"filler:Gold Pouch":
				var income: float = Stats.gold_per_person * Stats.get_total_people_per_min() * gold_multiplier
				State.gold += maxf(income * 5, 100.0 * gold_multiplier)
			"filler:Dream Fragment Bundle": State.gain_dream_frag(2 * Stats.dream_frag_value)
			"filler:Relic Polish": State.increment_all_relics(3 * Stats.relic_level_gain)
		items_used += 1


# --- Checks -------------------------------------------------------------------

func check(key: String) -> void:
	if checked.has(key) or not loc_ids.has(key): return
	checked[key] = true
	if not connected or not Archipelago.location_exists(loc_ids[key]): return
	if Archipelago.location_checked(loc_ids[key]): return
	var item := _scouted(key)
	if item and item.dest_player_id != Archipelago.conn.player_id:
		ui.toast("Sent " + reward_text(key))
	Archipelago.collect_location(loc_ids[key])

func bought(kind: String, id: String, level: int) -> void:
	check("%s:%s:%d" % [kind, id, level])
	if kind == "dream" and playing: _check_tree_goal()

func fund_site(id: String) -> void:
	check("fund:" + id)

# The next site whose funding hasn't been paid, or null.
func next_funding() -> Location:
	for loc: Location in LocationStore.data.slice(1, 13):
		if not checked.has("fund:" + loc.id): return loc
	return null

func dig_finished(location: Location) -> void:
	for level in range(5, mini(location.get_level(), 20) + 1, 5):
		check("level:%s:%d" % [location.id, level])
	if location.id == "AstralPlane" and goal == GOAL_ASTRAL: _win()

func nightmare_found() -> void:
	if goal == GOAL_NIGHTMARE: _win()

func _check_tree_goal() -> void:
	if goal != GOAL_DREAM_TREE: return
	for key: String in dream_goal:
		if not checked.has(key): return
	_win()

func _win() -> void:
	if not goal_done: ui.toast("Goal complete!")
	goal_done = true
	if connected: Archipelago.set_client_status(AP.ClientStatus.CLIENT_GOAL)

func _send_missing() -> void:
	if not connected: return
	var missing: Array[int] = []
	for key: String in checked:
		var id: int = loc_ids[key]
		if Archipelago.location_exists(id) and not Archipelago.location_checked(id): missing.append(id)
	Archipelago.collect_locations(missing)
	if goal_done: Archipelago.set_client_status(AP.ClientStatus.CLIENT_GOAL)

var _merge_queued := false
func _merge_soon() -> void:
	if _merge_queued or not playing: return
	_merge_queued = true
	(func():
		_merge_queued = false
		_merge_server()).call_deferred()

# Anything the server already counts as checked never has to be bought here.
func _merge_server() -> void:
	if not connected or not playing: return
	for id: int in Archipelago.conn.slot_locations:
		if Archipelago.conn.slot_locations[id] and loc_keys.has(id): checked[loc_keys[id]] = true
	for upgrade: Upgrade in UpgradeStore.data:
		_merge_levels(State.upgrade_levels, upgrade, "shop", upgrade.max_level())
	for upgrade: DreamUpgrade in UpgradeStore.dream_upgrades:
		_merge_levels(State.dream_upgrade_levels, upgrade, "dream", upgrade.get_max_level())

func _merge_levels(levels: Dictionary, upgrade, kind: String, limit: int) -> void:
	var level: int = levels.get(upgrade, 0)
	while level < limit and checked.has("%s:%s:%d" % [kind, upgrade.id, level + 1]): level += 1
	if level > 0: levels[upgrade] = level


# --- Text ---------------------------------------------------------------------

func _scouted(key: String) -> NetworkItem:
	if not Archipelago.conn or not loc_ids.has(key): return null
	return Archipelago.conn._scout_cache.get(loc_ids[key])

func reward_text(key: String) -> String:
	var item := _scouted(key)
	if not item: return "No check here" if connected and not Archipelago.location_exists(loc_ids.get(key, 0)) else "Unknown item"
	var text := item.get_name()
	if item.dest_player_id != Archipelago.conn.player_id:
		text += " for " + Archipelago.conn.get_player_name(item.dest_player_id, false)
	return text.replace("[", "(").replace("]", ")")

func describe(kind: String, id: String, level: int) -> String:
	var key := "%s:%s:%d" % [kind, id, level]
	var limit: int = UpgradeStore.search(id).max_level() if kind == "shop" else UpgradeStore.search_dream(id).get_max_level()
	var owned := "Received %d / %d" % [mini(items.count("%s:%s" % [kind, id]), limit), limit]
	if level > limit: return owned
	return "%s\n%s" % [reward_text(key), owned]
