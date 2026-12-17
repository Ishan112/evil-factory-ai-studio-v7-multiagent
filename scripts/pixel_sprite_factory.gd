@tool
class_name PixelSpriteFactory
extends RefCounted

# Procedural Pixel Art Generator for Evil Factory Spiritual Successor
# Generates crisp 32x32 and 64x64 ImageTextures for Player, Bombs, Bullets, and Bosses.

static func create_texture_from_grid(grid: Array, palette: Dictionary, scale: int = 2) -> ImageTexture:
	var height = grid.size()
	if height == 0:
		return null
	var width = grid[0].length()
	
	var img = Image.create_empty(width * scale, height * scale, false, Image.FORMAT_RGBA8)
	img.fill(Color(0, 0, 0, 0))
	
	for y in range(height):
		var row = grid[y]
		for x in range(width):
			var char_key = row.substr(x, 1)
			if palette.has(char_key):
				var color: Color = palette[char_key]
				if color.a > 0.0:
					for sy in range(scale):
						for sx in range(scale):
							img.set_pixel((x * scale) + sx, (y * scale) + sy, color)
							
	return ImageTexture.create_from_image(img)

static func get_player_texture() -> ImageTexture:
	var palette = {
		".": Color(0,0,0,0),
		"#": Color(0.1, 0.1, 0.15, 1.0), # Dark Outline
		"W": Color(0.9, 0.9, 0.95, 1.0), # White Suit
		"B": Color(0.2, 0.6, 1.0, 1.0),  # Blue Visor/Core
		"O": Color(1.0, 0.4, 0.1, 1.0)   # Orange Accents
	}
	var grid = [
		"............####............",
		"..........##WWWW##..........",
		".........#WWBBWWWW#.........",
		".........#WBBBBWWOW#........",
		"..........##WWWW##..........",
		"...........#WWWW#...........
",
		".........##OWWWWO##.........",
		"........#WWWWWWWWWW#........",
		"........#WWBWWWWBW#.........",
		".........#WWWWWWWW#.........",
		"..........##WWWW##..........",
		"..........#WWWWWW#..........",
		".........##WWWWWW##.........",
		"........#WW#WWWW#WW#........",
		"........###......###........",
		"............................"
	]
	return create_texture_from_grid(grid, palette, 2)

static func get_bomb_texture() -> ImageTexture:
	var palette = {
		".": Color(0,0,0,0),
		"#": Color(0.1, 0.1, 0.1, 1.0),
		"C": Color(0.3, 0.3, 0.35, 1.0),
		"R": Color(1.0, 0.2, 0.2, 1.0),
		"Y": Color(1.0, 0.9, 0.2, 1.0)
	}
	var grid = [
		"............CC............",
		"...........CYYC...........",
		".........###RR###.........",
		".......##RRRRRRRR##.......",
		"......#RRRRRRRRRRRR#......",
		".....#RRRRR#RR#RRRRR#.....",
		".....#RRRRRRRRRRRRRR#.....",
		"....#RRRRRRRRRRRRRRRR#....",
		"....#RRRRRRRRRRRRRRRR#....",
		".....#RRRRRRRRRRRRRR#.....",
		".....#RRRRRRRRRRRRRR#.....",
		"......#RRRRRRRRRRRR#......",
		".......##RRRRRRRR##.......",
		".........###RR###.........",
		"............CC............",
		"............................"
	]
	return create_texture_from_grid(grid, palette, 2)

static func get_bullet_texture() -> ImageTexture:
	var palette = {
		".": Color(0,0,0,0),
		"Y": Color(1.0, 0.95, 0.3, 1.0),
		"W": Color(1.0, 1.0, 1.0, 1.0)
	}
	var grid = [
		"....WW....",
		"...WYYW...",
		"...WYYW...",
		"...WYYW...",
		"...WYYW...",
		"...WYYW...",
		"...WYYW...",
		"...WYYW...",
		"...WYYW...",
		"....WW...."
	]
	return create_texture_from_grid(grid, palette, 2)

static func get_boss_texture(boss_name: String) -> ImageTexture:
	var palette = {
		".": Color(0,0,0,0),
		"#": Color(0.1, 0.05, 0.15, 1.0),
		"G": Color(0.2, 0.8, 0.4, 1.0),
		"P": Color(0.6, 0.2, 0.8, 1.0),
		"R": Color(0.9, 0.1, 0.2, 1.0)
	}
	var grid = [
		"................................",
		"..........############..........base",
		"........##GGGGGGGGGGGG##........",
		"......##GGPPGGGGGGPPGG##......",
		".....#GGGGPPPPPPPPGGGG#.....",
		"....#GGGGPRRRRRRRRPGGGG#....",
		"....#GGGGPRRRRRRRRPGGGG#....",
		"...#GGGGGPPPPPPPPGGGGG#...",
		"...#GGGGGGGGGGGGGGGGGG#...",
		"..##GGGGGGGGGGGGGGGGGG##..",
		"..#GGGGGGGGGGGGGGGGGGGG#..",
		"..#GGGGGGGGGGGGGGGGGGGG#..",
		"...#GGGGGGGGGGGGGGGGGG#...",
		"....#GGGGGGGGGGGGGGGG#....",
		".....##GGGGGGGGGGGG##.....",
		".......##############........"
	]
	return create_texture_from_grid(grid, palette, 2)
