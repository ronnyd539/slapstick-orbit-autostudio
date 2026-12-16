extends Node2D

const W := 720.0
const H := 1280.0
const DURATION := 18.0
const CHAR_SIZE := Vector2(590.0, 590.0)

var elapsed := 0.0
var episode: Dictionary = {}
var background: Texture2D
var poses: Dictionary = {}
var font: Font
var petals: Array[Vector3] = []

func _ready() -> void:
    var episode_path := "res://episode.json"
    if not FileAccess.file_exists(episode_path):
        push_error("Missing res://episode.json. The producer must write it before rendering.")
        get_tree().quit(2)
        return
    var file := FileAccess.open(episode_path, FileAccess.READ)
    var parsed = JSON.parse_string(file.get_as_text())
    if typeof(parsed) != TYPE_DICTIONARY:
        push_error("episode.json is not a valid JSON object")
        get_tree().quit(2)
        return
    episode = parsed
    background = load("res://assets/backgrounds/park_cinematic.png")
    font = ThemeDB.fallback_font
    for pose_name in ["idle", "proud", "wave", "worried", "shocked", "run_a", "run_b", "slip", "fall", "dazed", "recover", "celebrate", "selfie", "reach", "dizzy"]:
        var path := "res://assets/mascot/%s.png" % pose_name
        if ResourceLoader.exists(path):
            poses[pose_name] = load(path)
    if poses.is_empty() or background == null:
        push_error("Required mascot or park artwork is missing")
        get_tree().quit(2)
        return
    for i in range(32):
        petals.append(Vector3(float((i * 73) % 720), float((i * 113) % 1280), float(i) * 0.71))
    print("ORBIT_RENDER_READY episode=", episode.get("episode_id", "unknown"), " gag=", episode.get("gag", "unknown"))

func _process(delta: float) -> void:
    elapsed += delta
    queue_redraw()
    if elapsed >= DURATION:
        set_process(false)
        get_tree().quit(0)

func _draw() -> void:
    _draw_background()
    _draw_sun_dust()
    _draw_prop_scene()
    _draw_mascot()
    _draw_caption()
    _draw_branding()
    _draw_action_fx()

func _draw_background() -> void:
    var zoom := 1.025 + 0.018 * sin(elapsed * 0.72)
    var size := Vector2(W, H) * zoom
    var offset := (Vector2(W, H) - size) * 0.5
    offset.x += sin(elapsed * 0.35) * 5.0
    offset.y += cos(elapsed * 0.28) * 4.0
    draw_texture_rect(background, Rect2(offset, size), false)
    draw_rect(Rect2(0, 0, W, H), Color(0.04, 0.10, 0.13, 0.045), true)

func _draw_sun_dust() -> void:
    for i in range(petals.size()):
        var p: Vector3 = petals[i]
        var x := fposmod(p.x + sin(elapsed * 0.55 + p.z) * 25.0, W)
        var y := fposmod(p.y + elapsed * (13.0 + float(i % 4) * 3.0), H)
        var alpha := 0.14 + 0.12 * (0.5 + 0.5 * sin(elapsed + p.z))
        draw_circle(Vector2(x, y), 1.5 + float(i % 3) * 0.45, Color(1.0, 0.94, 0.7, alpha))

func _draw_mascot() -> void:
    var gag := str(episode.get("gag", "pizza"))
    var pose := "idle"
    var x := 365.0
    var y := 870.0
    var angle := 0.0
    var scale := 1.0
    if elapsed < 2.6:
        pose = "proud"
        y -= sin(elapsed * 2.7) * 7.0
    elif elapsed < 5.2:
        pose = "wave" if gag != "selfie" else "selfie"
        x += sin(elapsed * 2.2) * 13.0
        y -= 10.0
    elif elapsed < 7.5:
        pose = "worried" if gag in ["banana", "pizza", "selfie", "balloon"] else "shocked"
        angle = sin(elapsed * 4.0) * 0.035
    elif elapsed < 10.2:
        pose = "run_a" if int(elapsed * 3.8) % 2 == 0 else "run_b"
        x += sin(elapsed * 5.0) * 34.0
        y -= abs(sin(elapsed * 5.5)) * 28.0
        angle = sin(elapsed * 5.0) * 0.055
        scale = 1.025
    elif elapsed < 12.5:
        pose = "slip"
        x += 16.0
        y += sin((elapsed - 10.2) * 4.0) * 26.0
        angle = -0.20 - (elapsed - 10.2) * 0.12
    elif elapsed < 14.8:
        pose = "fall" if elapsed < 13.4 else "dazed"
        y += 35.0 + sin(elapsed * 8.0) * 12.0
        angle = -0.22 if elapsed < 13.4 else 0.025 * sin(elapsed * 8.0)
        scale = 1.02
    elif elapsed < 16.4:
        pose = "recover"
        y -= 8.0
        angle = 0.035 * sin(elapsed * 5.0)
    else:
        pose = "celebrate"
        y -= abs(sin(elapsed * 6.0)) * 18.0
        scale = 1.035
    var tex: Texture2D = poses.get(pose, poses.get("idle"))
    var rect := Rect2(-CHAR_SIZE * 0.5, CHAR_SIZE)
    draw_set_transform(Vector2(x, y), angle, Vector2(scale, scale))
    draw_texture_rect(tex, rect, false)
    draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

func _draw_prop_scene() -> void:
    var gag := str(episode.get("gag", "pizza"))
    if gag == "pizza":
        _draw_drone()
        _draw_pizza_box()
    elif gag == "selfie":
        _draw_phone()
    elif gag == "banana":
        _draw_banana()
    elif gag == "umbrella":
        _draw_umbrella()
    elif gag == "balloon":
        _draw_balloon()
    elif gag == "remote":
        _draw_remote()
    elif gag == "snack":
        _draw_snack()
    elif gag == "skate":
        _draw_skateboard()
    elif gag == "hat":
        _draw_hat()
    elif gag == "cone":
        _draw_cone()
    elif gag in ["chair", "dogtoy"]:
        _draw_bench_prop()

func _draw_drone() -> void:
    var arrive := clampf((elapsed - 1.8) / 2.3, 0.0, 1.0)
    var leave := 1.0 - clampf((elapsed - 15.2) / 1.8, 0.0, 1.0)
    var x := lerpf(825.0, 485.0, arrive) + sin(elapsed * 5.5) * 10.0
    var y := 305.0 + sin(elapsed * 4.0) * 13.0
    var alpha := clampf(arrive * leave, 0.0, 1.0)
    var c := Color(0.93, 0.98, 1.0, alpha)
    draw_line(Vector2(x - 85, y - 12), Vector2(x + 85, y - 12), Color(0.08, 0.17, 0.23, alpha), 11.0, true)
    draw_circle(Vector2(x, y), 38.0, c)
    draw_circle(Vector2(x, y), 19.0, Color(0.03, 0.26, 0.42, alpha))
    draw_circle(Vector2(x, y), 8.0, Color(0.1, 0.9, 1.0, alpha))
    for side in [-1.0, 1.0]:
        var rx: float = x + float(side) * 102.0
        draw_line(Vector2(x + side * 25.0, y - 8), Vector2(rx, y - 20), Color(0.92, 0.98, 1.0, alpha), 7.0, true)
        draw_arc(Vector2(rx, y - 27), 42.0, 0.0, TAU, 48, Color(0.2, 0.86, 1.0, alpha * 0.72), 5.0, true)
        draw_circle(Vector2(rx, y - 27), 7.0, Color(0.16, 0.9, 1.0, alpha))
    draw_circle(Vector2(x - 19, y - 2), 5.0, Color(1.0, 0.25, 0.16, alpha))
    draw_circle(Vector2(x + 19, y - 2), 5.0, Color(1.0, 0.25, 0.16, alpha))

func _draw_pizza_box() -> void:
    var progress := clampf((elapsed - 8.0) / 5.3, 0.0, 1.0)
    var x := lerpf(485.0, 365.0, progress)
    var y := lerpf(385.0, 420.0, progress) + sin(elapsed * 5.0) * 8.0
    if elapsed < 4.0 or elapsed > 16.5:
        return
    var box_rect := Rect2(x - 88, y - 45, 176, 104)
    draw_rect(box_rect, Color(0.79, 0.39, 0.12), true)
    draw_rect(box_rect, Color(0.31, 0.13, 0.055), false, 5.0)
    draw_rect(Rect2(x - 88, y - 45, 176, 26), Color(0.96, 0.64, 0.26), true)
    draw_rect(Rect2(x - 88, y - 45, 176, 26), Color(0.31, 0.13, 0.055), false, 3.0)
    draw_string_outline(font, Vector2(x - 52, y + 19), "PIZZA!", HORIZONTAL_ALIGNMENT_CENTER, 104.0, 27, 3, Color(0.25, 0.08, 0.02))
    draw_string(font, Vector2(x - 52, y + 19), "PIZZA!", HORIZONTAL_ALIGNMENT_CENTER, 104.0, 27, Color(1.0, 0.91, 0.65))
    if elapsed > 11.0:
        for i in range(7):
            var a := float(i) * TAU / 7.0
            var p1 := Vector2(x, y + 68) + Vector2(cos(a), sin(a)) * 62.0
            var p2 := Vector2(x, y + 68) + Vector2(cos(a), sin(a)) * (82.0 + 12.0 * sin(elapsed * 11.0 + float(i)))
            draw_line(p1, p2, Color(1.0, 0.88, 0.26, 0.85), 5.0, true)

func _draw_phone() -> void:
    var x := 520.0 + sin(elapsed * 3.0) * 18.0
    var y := 650.0 - clampf((elapsed - 2.0) / 4.0, 0.0, 1.0) * 40.0
    draw_rect(Rect2(x - 34, y - 62, 68, 124), Color(0.025, 0.045, 0.07), true)
    draw_rect(Rect2(x - 27, y - 52, 54, 96), Color(0.12, 0.49, 0.78), true)
    draw_circle(Vector2(x, y + 52), 5.0, Color.WHITE)
    if elapsed > 7.0 and elapsed < 10.0:
        draw_circle(Vector2(x - 78, y - 78), 48.0, Color(1.0, 0.97, 0.72, 0.28))
        draw_line(Vector2(x - 110, y - 78), Vector2(x - 46, y - 78), Color.WHITE, 6.0, true)
        draw_line(Vector2(x - 78, y - 110), Vector2(x - 78, y - 46), Color.WHITE, 6.0, true)

func _draw_banana() -> void:
    var y := 1080.0
    draw_arc(Vector2(350, y), 48.0, 0.2, 2.95, 32, Color(1.0, 0.78, 0.08), 14.0, true)
    draw_arc(Vector2(350, y), 28.0, 0.2, 2.95, 32, Color(1.0, 0.93, 0.36), 7.0, true)
    for x in [296.0, 404.0]:
        draw_circle(Vector2(x, y + 10), 9.0, Color(0.34, 0.16, 0.035))

func _draw_umbrella() -> void:
    var x := 540.0 + sin(elapsed * 4.0) * 45.0
    var y := 515.0 + sin(elapsed * 3.0) * 35.0
    draw_arc(Vector2(x, y), 92.0, PI, TAU, 48, Color(0.92, 0.12, 0.2), 14.0, true)
    draw_line(Vector2(x, y), Vector2(x, y + 170), Color(0.18, 0.09, 0.055), 9.0, true)
    for a in [PI, PI * 1.33, PI * 1.66, TAU]:
        draw_line(Vector2(x, y), Vector2(x + cos(a) * 90, y + sin(a) * 65), Color(1.0, 0.74, 0.76), 3.0, true)

func _draw_balloon() -> void:
    var p := Vector2(525.0 + sin(elapsed * 2.8) * 100.0, 430.0 - clampf((elapsed - 3.0) / 12.0, 0.0, 1.0) * 210.0)
    draw_circle(p, 54.0, Color(0.92, 0.13, 0.24))
    draw_circle(p + Vector2(-16, -17), 12.0, Color(1.0, 0.72, 0.75, 0.8))
    draw_line(p + Vector2(0, 53), p + Vector2(16, 130), Color.WHITE, 2.0, true)

func _draw_remote() -> void:
    var x := 560.0; var y := 880.0 - sin(elapsed * 3.0) * 25.0
    draw_rect(Rect2(x - 30, y - 82, 60, 164), Color(0.13, 0.16, 0.2), true)
    draw_rect(Rect2(x - 30, y - 82, 60, 164), Color(0.02, 0.04, 0.07), false, 4.0)
    for i in range(5): draw_circle(Vector2(x, y - 48 + i * 24), 8.0, Color(0.92, 0.13, 0.12) if i == 0 else Color(0.76, 0.83, 0.88))

func _draw_snack() -> void:
    var p := Vector2(520.0 + sin(elapsed * 4.3) * 95.0, 700.0 - maxf(0.0, elapsed - 5.0) * 36.0)
    draw_circle(p, 32.0, Color(1.0, 0.64, 0.08))
    draw_circle(p + Vector2(-8, -9), 8.0, Color(1.0, 0.88, 0.52))

func _draw_skateboard() -> void:
    var x := 455.0 + sin(elapsed * 4.0) * 110.0
    var y: float = 1070.0 - absf(sin(elapsed * 5.0)) * 42.0
    draw_rect(Rect2(x - 95, y - 15, 190, 28), Color(0.12, 0.24, 0.58), true)
    draw_circle(Vector2(x - 58, y + 18), 12.0, Color(0.07, 0.07, 0.08))
    draw_circle(Vector2(x + 58, y + 18), 12.0, Color(0.07, 0.07, 0.08))

func _draw_hat() -> void:
    var x := 520.0 + sin(elapsed * 4.0) * 90.0
    var y := 430.0 + cos(elapsed * 2.0) * 30.0
    draw_arc(Vector2(x, y), 46, PI, TAU, 48, Color(0.9, 0.12, 0.09), 22, true)
    draw_line(Vector2(x - 66, y + 1), Vector2(x + 66, y + 1), Color(0.7, 0.07, 0.04), 12, true)

func _draw_cone() -> void:
    var x := 535.0; var y := 1040.0
    draw_colored_polygon(PackedVector2Array([Vector2(x, y - 88), Vector2(x - 48, y + 10), Vector2(x + 48, y + 10)]), Color(1.0, 0.32, 0.035))
    draw_rect(Rect2(x - 55, y + 8, 110, 18), Color(0.93, 0.93, 0.87), true)

func _draw_bench_prop() -> void:
    draw_rect(Rect2(470, 970, 180, 24), Color(0.33, 0.13, 0.05), true)
    draw_rect(Rect2(480, 990, 12, 65), Color(0.08, 0.11, 0.12), true)
    draw_rect(Rect2(628, 990, 12, 65), Color(0.08, 0.11, 0.12), true)

func _draw_caption() -> void:
    var text := str(episode.get("short_title", "ORBIT'S BIG ADVENTURE")).to_upper()
    var captions: Array = episode.get("captions", [])
    for row in captions:
        if elapsed >= float(row[0]) and elapsed < float(row[1]):
            text = str(row[2])
            break
    draw_rect(Rect2(34, 76, 652, 112), Color(0.025, 0.07, 0.13, 0.83), true)
    draw_rect(Rect2(34, 76, 652, 112), Color(0.95, 0.78, 0.25, 0.95), false, 4.0)
    draw_string_outline(font, Vector2(58, 145), text, HORIZONTAL_ALIGNMENT_CENTER, 604.0, 35, 4, Color(0.02, 0.04, 0.07))
    draw_string(font, Vector2(58, 145), text, HORIZONTAL_ALIGNMENT_CENTER, 604.0, 35, Color(1.0, 0.98, 0.89))

func _draw_branding() -> void:
    draw_rect(Rect2(190, 1218, 340, 42), Color(0.02, 0.07, 0.12, 0.78), true)
    draw_string(font, Vector2(210, 1247), "SLAPSTICK ORBIT  •  LAUGH. ENJOY. REPEAT.", HORIZONTAL_ALIGNMENT_CENTER, 300.0, 16, Color(1.0, 0.9, 0.55))

func _draw_action_fx() -> void:
    if elapsed > 10.7 and elapsed < 13.8:
        var center := Vector2(370, 660)
        for i in range(12):
            var a := TAU * float(i) / 12.0
            var r1 := 115.0
            var r2 := 160.0 + 12.0 * sin(elapsed * 12.0 + float(i))
            draw_line(center + Vector2(cos(a), sin(a)) * r1, center + Vector2(cos(a), sin(a)) * r2, Color(1.0, 0.82, 0.15, 0.88), 6.0, true)
        draw_string_outline(font, Vector2(255, 510), "OOPS!", HORIZONTAL_ALIGNMENT_CENTER, 210.0, 52, 5, Color(0.18, 0.03, 0.02))
        draw_string(font, Vector2(255, 510), "OOPS!", HORIZONTAL_ALIGNMENT_CENTER, 210.0, 52, Color(1.0, 0.2, 0.12))
