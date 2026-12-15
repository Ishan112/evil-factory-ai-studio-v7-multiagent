extends Node
var mounted_packs: Dictionary = {"dlc_01_cyber_abyss": true}
func mount_dlc_pack(pack_id: String) -> bool:
	mounted_packs[pack_id] = true
	return true
func is_dlc_installed(pack_id: String) -> bool:
	return mounted_packs.get(pack_id, false)
