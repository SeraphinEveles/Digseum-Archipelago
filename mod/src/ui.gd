extends CanvasLayer
# Connection panel on the main menu, item messages, and the status line.

const SETTINGS := "user://ap_connect.json"

var panel: PanelContainer
var status: Label
var address: LineEdit
var slot: LineEdit
var password: LineEdit
var toasts: VBoxContainer
var offline: Label
var _queue: Array[String] = []
var _cooldown := 0.0


func _init() -> void:
	layer = 20

func _make_label(text: String) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_color_override("font_outline_color", Color.BLACK)
	label.add_theme_constant_override("outline_size", 4)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return label

func _make_field(box: Container, hint: String, value: String) -> LineEdit:
	var field := LineEdit.new()
	field.placeholder_text = hint
	field.text = value
	field.custom_minimum_size = Vector2(130, 0)
	field.text_submitted.connect(func(_t): _connect())
	box.add_child(field)
	return field

func ready_ui() -> void:
	toasts = VBoxContainer.new()
	toasts.mouse_filter = Control.MOUSE_FILTER_IGNORE
	toasts.position = Vector2(6, 40)
	add_child(toasts)
	offline = _make_label("AP: reconnecting...")
	offline.position = Vector2(6, 24)
	offline.modulate = Color("ff8080")
	offline.hide()
	add_child(offline)

	var saved = {}
	if FileAccess.file_exists(SETTINGS):
		saved = JSON.parse_string(FileAccess.get_file_as_string(SETTINGS))
		if not saved is Dictionary: saved = {}
	panel = PanelContainer.new()
	add_child(panel)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 3)
	panel.add_child(box)
	box.add_child(_make_label("Archipelago"))
	address = _make_field(box, "Address:port", saved.get("address", "archipelago.gg:"))
	slot = _make_field(box, "Slot name", saved.get("slot", ""))
	password = _make_field(box, "Password", "")
	password.secret = true
	var button := Button.new()
	button.text = "Connect"
	button.pressed.connect(_connect)
	box.add_child(button)
	status = _make_label("Not connected")
	status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	status.custom_minimum_size = Vector2(130, 0)
	box.add_child(status)
	panel.position = Vector2(8, 8)
	panel.hide()

func _connect() -> void:
	if slot.text.strip_edges().is_empty():
		set_status("Enter your slot name.")
		return
	var file := FileAccess.open(SETTINGS, FileAccess.WRITE)
	if file: file.store_string(JSON.stringify({"address": address.text, "slot": slot.text}))
	set_status("Connecting...")
	APMod.connect_to(address.text, slot.text, password.text)

func show_panel(on: bool) -> void:
	if panel: panel.visible = on

func set_status(text: String) -> void:
	if status: status.text = text

func toast(text: String) -> void:
	_queue.append(text)

func fail(text: String) -> void:
	var label := _make_label(text)
	label.position = Vector2(8, 8)
	add_child(label)

func _process(delta: float) -> void:
	if not toasts: return
	offline.visible = APMod.playing and not APMod.connected
	_cooldown -= delta
	if _queue.is_empty() or _cooldown > 0 or toasts.get_child_count() >= 6: return
	_cooldown = 0.25
	var label := _make_label(_queue.pop_front())
	toasts.add_child(label)
	var tween := label.create_tween()
	tween.tween_interval(4.0)
	tween.tween_property(label, "modulate:a", 0.0, 0.6)
	tween.tween_callback(label.queue_free)

func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_F1:
		if Archipelago.output_console: Archipelago.close_console()
		else:
			get_tree().root.gui_embed_subwindows = false
			Archipelago.open_console()
