extends Node
# Loads the mod's data pack before the autoloads that live inside it.

func _init() -> void:
	var pack: String = get_script().resource_path.get_base_dir().path_join("digseum_ap.pck")
	if not ProjectSettings.load_resource_pack(pack, false):
		push_error("Digseum Archipelago: could not load " + pack)
