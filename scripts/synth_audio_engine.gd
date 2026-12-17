extends Node

# Procedural Audio Engine for Evil Factory Mobile
# Generates zero-copyright 140 BPM Dark Synthwave music & retro SFX using AudioStreamGenerator

class_name SynthAudioEngine

@export var sample_rate: float = 44100.0
@export var music_volume_db: float = -6.0
@export var sfx_volume_db: float = -3.0

var music_player: AudioStreamPlayer
var sfx_player: AudioStreamPlayer

var music_generator: AudioStreamGenerator
var music_playback: AudioStreamGeneratorPlayback

var sfx_generator: AudioStreamGenerator
var sfx_playback: AudioStreamGeneratorPlayback

# Music state (140 BPM)
var bpm: float = 140.0
var step_time: float = 60.0 / (140.0 * 4.0) # 16th notes
var current_step: int = 0
var music_timer: float = 0.0
var is_music_playing: bool = false

var phase_bass: float = 0.0
var phase_lead: float = 0.0
var env_bass: float = 0.0
var env_lead: float = 0.0
var env_kick: float = 0.0
var env_snare: float = 0.0
var freq_kick: float = 150.0
var noise_seed: float = 12345.0

# Dark Synthwave Pitch Frequencies (E Minor / Phrygian scale in Hz)
const NOTE_FREQS: Array[float] = [
	41.20,  # E1
	49.00,  # G1
	55.00,  # A1
	58.27,  # A#1/Bb1
	61.74,  # B1
	73.42,  # D2
	82.41,  # E2
	98.00,  # G2
	110.00, # A2
	116.54, # Bb2
	123.47, # B2
	146.83, # D3
	164.81, # E3
	196.00, # G3
	220.00, # A3
	233.08  # Bb3
]

# 16-step patterns
const BASS_PATTERN: Array[int] = [0, 0, 4, 0, 2, 0, 3, 0, 0, 0, 4, 0, 2, 3, 1, 0]
const LEAD_PATTERN: Array[int] = [12, -1, 14, 15, -1, 12, -1, 10, 12, -1, 14, -1, 15, 14, 12, 10]
const KICK_PATTERN: Array[bool] = [true, false, false, false, true, false, false, false, true, false, false, false, true, false, false, false]
const SNARE_PATTERN: Array[bool] = [false, false, false, false, true, false, false, false, false, false, false, false, true, false, false, false]
const HAT_PATTERN: Array[bool] = [true, true, true, true, true, true, true, true, true, true, true, true, true, true, true, true]

func _ready() -> void:
	_setup_audio_players()
	start_boss_music()

func _setup_audio_players() -> void:
	# Setup Music Player
	music_player = AudioStreamPlayer.new()
	music_player.name = "MusicPlayer"
	music_player.volume_db = music_volume_db
	music_player.bus = &"Master"
	add_child(music_player)

	music_generator = AudioStreamGenerator.new()
	music_generator.mix_rate = sample_rate
	music_generator.buffer_length = 0.1
	music_player.stream = music_generator

	# Setup SFX Player
	sfx_player = AudioStreamPlayer.new()
	sfx_player.name = "SFXPlayer"
	sfx_player.volume_db = sfx_volume_db
	sfx_player.bus = &"Master"
	add_child(sfx_player)

	sfx_generator = AudioStreamGenerator.new()
	sfx_generator.mix_rate = sample_rate
	sfx_generator.buffer_length = 0.25
	sfx_player.stream = sfx_generator

func start_boss_music() -> void:
	if not music_player.playing:
		music_player.play()
		music_playback = music_player.get_stream_playback() as AudioStreamGeneratorPlayback
		is_music_playing = true

func stop_boss_music() -> void:
	is_music_playing = false
	if music_player.playing:
		music_player.stop()

func _process(delta: float) -> void:
	if is_music_playing and music_playback:
		_fill_music_buffer()

func _fill_music_buffer() -> void:
	if not music_playback:
		return

	var frames_to_fill = music_playback.get_frames_available()
	if frames_to_fill <= 0:
		return

	for i in range(frames_to_fill):
		# Advance beat clock
		music_timer += 1.0 / sample_rate
		if music_timer >= step_time:
			music_timer -= step_time
			current_step = (current_step + 1) % 16
			_trigger_step(current_step)

		# Synthesize frame
		var frame = _render_music_sample()
		music_playback.push_frame(frame)

func _trigger_step(step: int) -> void:
	# Bass note trigger
	var bass_idx = BASS_PATTERN[step]
	if bass_idx >= 0 and bass_idx < NOTE_FREQS.size():
		env_bass = 1.0

	# Lead note trigger
	var lead_idx = LEAD_PATTERN[step]
	if lead_idx >= 0 and lead_idx < NOTE_FREQS.size():
		env_lead = 1.0

	# Drums
	if KICK_PATTERN[step]:
		env_kick = 1.0
		freq_kick = 160.0
	if SNARE_PATTERN[step]:
		env_snare = 1.0

func _render_music_sample() -> Vector2:
	# Envelopes decay
	env_bass *= 0.9995
	env_lead *= 0.9992
	env_kick *= 0.9985
	freq_kick *= 0.9990
	env_snare *= 0.9990

	# Bass synth (Sawtooth)
	var bass_idx = BASS_PATTERN[current_step]
	var bass_freq = NOTE_FREQS[bass_idx] if (bass_idx >= 0 and bass_idx < NOTE_FREQS.size()) else 41.2
	phase_bass += bass_freq / sample_rate
	if phase_bass >= 1.0:
		phase_bass -= 1.0
	var bass_wave = (phase_bass * 2.0 - 1.0) * env_bass * 0.35

	# Lead synth (Square wave with octave lift)
	var lead_idx = LEAD_PATTERN[current_step]
	var lead_freq = NOTE_FREQS[lead_idx] if (lead_idx >= 0 and lead_idx < NOTE_FREQS.size()) else 164.81
	phase_lead += lead_freq / sample_rate
	if phase_lead >= 1.0:
		phase_lead -= 1.0
	var lead_wave = (1.0 if phase_lead > 0.5 else -1.0) * env_lead * 0.2

	# Kick (Pitch-dropped sine wave)
	var kick_wave = sin(phase_bass * TAU * (freq_kick / max(1.0, bass_freq))) * env_kick * 0.5

	# Snare / HiHat (White noise generator)
	noise_seed = fmod(noise_seed * 1103515245.0 + 12345.0, 2147483647.0)
	var noise = (noise_seed / 1073741823.5) - 1.0
	var snare_wave = noise * env_snare * 0.25

	# HiHat (Short noise burst)
	var hat_env = 0.1 if HAT_PATTERN[current_step] and fmod(music_timer, step_time) < 0.02 else 0.0
	var hat_wave = noise * hat_env * 0.15

	var mix = bass_wave + lead_wave + kick_wave + snare_wave + hat_wave
	mix = clamp(mix, -1.0, 1.0)

	return Vector2(mix, mix)

# ==================== SFX PROCEDURAL GENERATORS ====================

func play_explosion_sfx() -> void:
	_play_custom_sfx(func(t: float, _dur: float) -> float:
		var env = exp(-t * 6.0)
		var noise = randf_range(-1.0, 1.0)
		var sub = sin(t * 50.0 * TAU) * exp(-t * 10.0)
		return (noise * 0.7 + sub * 0.3) * env
	, 0.4)

func play_boss_hit_sfx() -> void:
	_play_custom_sfx(func(t: float, _dur: float) -> float:
		var env = exp(-t * 12.0)
		var freq = max(50.0, 300.0 - t * 800.0)
		var square = 1.0 if sin(t * freq * TAU) > 0 else -1.0
		var noise = randf_range(-0.5, 0.5)
		return (square * 0.6 + noise * 0.4) * env
	, 0.2)

func play_player_hit_sfx() -> void:
	_play_custom_sfx(func(t: float, _dur: float) -> float:
		var env = exp(-t * 15.0)
		var freq = 150.0 + sin(t * 40.0) * 50.0
		var saw = (fmod(t * freq, 1.0) * 2.0 - 1.0)
		return saw * env * 0.8
	, 0.15)

func play_bomb_plant_sfx() -> void:
	_play_custom_sfx(func(t: float, _dur: float) -> float:
		var env = exp(-t * 20.0)
		var freq = 440.0 + t * 1200.0
		var sine = sin(t * freq * TAU)
		return sine * env * 0.5
	, 0.1)

func play_laser_sfx() -> void:
	_play_custom_sfx(func(t: float, _dur: float) -> float:
		var env = exp(-t * 18.0)
		var freq = max(100.0, 800.0 - t * 3000.0)
		var saw = (fmod(t * freq, 1.0) * 2.0 - 1.0)
		return saw * env * 0.5
	, 0.12)

func play_powerup_sfx() -> void:
	_play_custom_sfx(func(t: float, _dur: float) -> float:
		var env = exp(-t * 8.0)
		var note_idx = int(t * 20.0) % 4
		var freq = 440.0 * pow(2.0, float(note_idx * 3) / 12.0)
		var sine = sin(t * freq * TAU)
		return sine * env * 0.6
	, 0.25)

func play_button_click_sfx() -> void:
	_play_custom_sfx(func(t: float, _dur: float) -> float:
		var env = exp(-t * 40.0)
		var sine = sin(t * 800.0 * TAU)
		return sine * env * 0.4
	, 0.05)

func _play_custom_sfx(generator_func: Callable, duration: float) -> void:
	if not sfx_player.playing:
		sfx_player.play()

	sfx_playback = sfx_player.get_stream_playback() as AudioStreamGeneratorPlayback
	if not sfx_playback:
		return

	var num_frames = int(sample_rate * duration)
	var available = sfx_playback.get_frames_available()
	num_frames = min(num_frames, available)

	for i in range(num_frames):
		var t = float(i) / sample_rate
		var sample_val = generator_func.call(t, duration)
		sample_val = clamp(sample_val, -1.0, 1.0)
		sfx_playback.push_frame(Vector2(sample_val, sample_val))
