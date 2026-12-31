import json
from pathlib import Path
import pygame

#wooo

# windows and layout
WIDTH, HEIGHT = 640, 720
FPS = 60
LANE_COUNT = 4
LANE_WIDTH = 100
BOARD_X = (WIDTH - LANE_WIDTH * LANE_COUNT) // 2
HIT_LINE_Y = HEIGHT - 120
SCROLL_SPEED = 520  

# audio and track list
AUDIO_DIR = Path("assets/audio")
CHARTS_DIR = Path("assets/charts")
MENU_AUDIO = AUDIO_DIR / "menu_opening.wav"

TRACKS = [
    {"id": "borrowed_umbrella", "title": "1. borrowed umbrella"},
    {"id": "synth_party", "title": "2. synth_party"},
    {"id": "iron_protocol", "title": "3. iron_protocol"},
    {"id": "come_and_dance", "title": "4. come_and_dance"},
]

LANE_KEYS = {
    pygame.K_d: 0,
    pygame.K_f: 1,
    pygame.K_j: 2,
    pygame.K_k: 3,
}
LANE_LABELS = ["D", "F", "J", "K"]
LANE_COLORS = [
    (255, 95, 135),
    (100, 220, 255),
    (140, 255, 150),
    (255, 210, 90),
]

PERFECT_W = 0.055
GOOD_W = 0.110
OKAY_W = 0.160


def find_font_file():
    for candidate in (
        CHARTS_DIR / "fonts" / "SHPinscher-Regular.otf",
        CHARTS_DIR / "fonts" / "SHPinscher-Regular.ttf",
    ):
        if candidate.exists():
            return candidate
    return None


def load_chart(track_id):
    path = CHARTS_DIR / f"{track_id}.json"
    if not path.exists():
        return [{"time": i * 0.5, "lane": i % 4, "hit": False, "missed": False} for i in range(1, 25)]
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return [{"time": n["time"], "lane": n["lane"], "hit": False, "missed": False} for n in data]


def get_rank(accuracy):
    if accuracy >= 95:
        return "S"
    if accuracy >= 85:
        return "A"
    if accuracy >= 70:
        return "B"
    return "C"


def draw_trail(surface, lane, ny, hit_y, color):
    if ny < hit_y - 95:
        return
    h = max(0, min(90, int(hit_y - ny + 10)))
    if h <= 4:
        return
    trail = pygame.Surface((LANE_WIDTH - 28, h), pygame.SRCALPHA)
    for y in range(h):
        alpha = int(48 * (y / h) ** 1.5)
        pygame.draw.line(trail, (*color, alpha), (0, y), (trail.get_width(), y))
    surface.blit(trail, (BOARD_X + lane * LANE_WIDTH + 14, int(ny) - h + 10))


def main():
    pygame.init()
    pygame.mixer.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("4-Key Rhythm Game — Stage 2")
    clock = pygame.time.Clock()

    font_path = find_font_file()
    if font_path:
        font_lg = pygame.font.Font(str(font_path), 44)
        font_md = pygame.font.Font(str(font_path), 28)
        font_sm = pygame.font.Font(str(font_path), 20)
    else:
        font_lg = pygame.font.SysFont(None, 48)
        font_md = pygame.font.SysFont(None, 30)
        font_sm = pygame.font.SysFont(None, 22)

    state = "menu"   
    paused = False
    current_music = None
    selected_idx = 0
    offset = 0.0
    song_clock_base = 0.0
    song_start_ticks = 0
    paused_song_time = 0.0

    notes = []
    score = combo = max_combo = 0
    counts = {"PERFECT": 0, "GOOD": 0, "OKAY": 0, "MISS": 0}
    feedback_text = ""
    feedback_ms = ""
    feedback_color = (255, 255, 255)
    feedback_timer = 0.0
    lane_flash = [0.0] * LANE_COUNT

    def get_song_time():
        if paused:
            return paused_song_time
        pos_ms = pygame.mixer.music.get_pos()
        if pos_ms >= 0:
            return (pos_ms / 1000.0) + offset
        elapsed = (pygame.time.get_ticks() - song_start_ticks) / 1000.0
        return song_clock_base + elapsed + offset

    def set_paused(flag):
        nonlocal paused, paused_song_time, song_start_ticks, song_clock_base
        if flag == paused:
            return
        if flag:
            paused_song_time = get_song_time()
            paused = True
            pygame.mixer.music.pause()
        else:
            song_clock_base = paused_song_time - offset
            song_start_ticks = pygame.time.get_ticks()
            paused = False
            pygame.mixer.music.unpause()

    def play_menu_music():
        nonlocal current_music
        if not MENU_AUDIO.exists():
            return
        if current_music != "menu" or not pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()
            pygame.mixer.music.load(str(MENU_AUDIO))
            pygame.mixer.music.play(-1)
            current_music = "menu"

    def start_track(idx):
        nonlocal selected_idx, notes, score, combo, max_combo, counts
        nonlocal feedback_text, feedback_ms, feedback_timer, state, current_music
        nonlocal paused, song_clock_base, song_start_ticks, paused_song_time

        selected_idx = idx
        track_id = TRACKS[idx]["id"]
        audio_path = AUDIO_DIR / f"{track_id}.wav"

        notes = load_chart(track_id)
        score = combo = max_combo = 0
        counts = {"PERFECT": 0, "GOOD": 0, "OKAY": 0, "MISS": 0}
        feedback_text = feedback_ms = ""
        feedback_timer = 0.0
        paused = False
        paused_song_time = 0.0
        song_clock_base = 0.0
        song_start_ticks = pygame.time.get_ticks()

        pygame.mixer.music.stop()
        current_music = None
        if audio_path.exists():
            pygame.mixer.music.load(str(audio_path))
            pygame.mixer.music.play()
            current_music = track_id
        state = "playing"

    play_menu_music()

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        if not paused:
            for i in range(LANE_COUNT):
                lane_flash[i] = max(0.0, lane_flash[i] - dt * 6)
            if feedback_timer > 0:
                feedback_timer -= dt

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_LEFTBRACKET:
                    offset = round(offset - 0.01, 2)
                elif event.key == pygame.K_RIGHTBRACKET:
                    offset = round(offset + 0.01, 2)

                elif state == "menu":
                    if event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                        start_track(event.key - pygame.K_1)
                    elif event.key == pygame.K_SPACE:
                        start_track(selected_idx)

                elif state == "playing":
                    if event.key == pygame.K_p:
                        set_paused(not paused)
                    elif event.key == pygame.K_r:
                        start_track(selected_idx)
                    elif event.key == pygame.K_ESCAPE:
                        paused = False
                        pygame.mixer.music.stop()
                        current_music = None
                        state = "menu"
                        play_menu_music()
                    elif not paused and event.key in LANE_KEYS:
                        lane = LANE_KEYS[event.key]
                        lane_flash[lane] = 1.0
                        song_time = get_song_time()

                        best_note = None
                        best_diff = 999.0
                        best_delta = 0.0
                        for n in notes:
                            if not n["hit"] and not n["missed"] and n["lane"] == lane:
                                delta = song_time - n["time"]
                                d = abs(delta)
                                if d < best_diff:
                                    best_diff = d
                                    best_delta = delta
                                    best_note = n

                        if best_note and best_diff <= OKAY_W:
                            best_note["hit"] = True
                            feedback_ms = f"{int(round(best_delta * 1000)):+d}ms"
                            if best_diff <= PERFECT_W:
                                score += 300
                                combo += 1
                                counts["PERFECT"] += 1
                                feedback_text, feedback_color = "PERFECT", (120, 255, 170)
                            elif best_diff <= GOOD_W:
                                score += 100
                                combo += 1
                                counts["GOOD"] += 1
                                feedback_text, feedback_color = "GOOD", (120, 220, 255)
                            else:
                                score += 50
                                combo += 1
                                counts["OKAY"] += 1
                                feedback_text, feedback_color = "OKAY", (255, 220, 110)
                            max_combo = max(max_combo, combo)
                            feedback_timer = 0.45

                elif state == "results":
                    if event.key == pygame.K_r:
                        start_track(selected_idx)
                    elif event.key in (pygame.K_ESCAPE, pygame.K_SPACE):
                        state = "menu"
                        play_menu_music()

        # draw
        screen.fill((14, 14, 20))

        if state == "menu":
            play_menu_music()
            title = font_lg.render("4-KEY RHYTHM", True, (255, 255, 255))
            screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 120))
            sub = font_sm.render("Press 1-4 to play | D F J K | P Pause | [ ] Offset", True, (170, 170, 185))
            screen.blit(sub, (WIDTH // 2 - sub.get_width() // 2, 180))

            for i, tr in enumerate(TRACKS):
                y = 260 + i * 65
                rect = pygame.Rect(140, y, 360, 48)
                pygame.draw.rect(screen, (30, 30, 44), rect, border_radius=8)
                pygame.draw.rect(screen, LANE_COLORS[i], rect, 2, border_radius=8)
                label = font_md.render(tr["title"], True, (240, 240, 245))
                screen.blit(label, (rect.x + 18, rect.y + 10))

        elif state == "playing":
            song_time = get_song_time()

            for lane in range(LANE_COUNT):
                lx = BOARD_X + lane * LANE_WIDTH
                pygame.draw.rect(screen, (22, 22, 32), (lx, 0, LANE_WIDTH, HEIGHT))
                if lane_flash[lane] > 0:
                    flash_surf = pygame.Surface((LANE_WIDTH, HEIGHT), pygame.SRCALPHA)
                    alpha = int(lane_flash[lane] * 70)
                    flash_surf.fill((*LANE_COLORS[lane], alpha))
                    screen.blit(flash_surf, (lx, 0))
                pygame.draw.rect(screen, (45, 45, 62), (lx, 0, LANE_WIDTH, HEIGHT), 1)

                key_txt = font_md.render(LANE_LABELS[lane], True, LANE_COLORS[lane])
                screen.blit(key_txt, (lx + LANE_WIDTH // 2 - key_txt.get_width() // 2, HIT_LINE_Y + 22))

            pygame.draw.line(
                screen,
                (240, 240, 255),
                (BOARD_X, HIT_LINE_Y),
                (BOARD_X + LANE_WIDTH * LANE_COUNT, HIT_LINE_Y),
                3,
            )

            for n in notes:
                if n["hit"] or n["missed"]:
                    continue
                if not paused and song_time - n["time"] > OKAY_W:
                    n["missed"] = True
                    combo = 0
                    counts["MISS"] += 1
                    feedback_text, feedback_ms, feedback_color = "MISS", "", (255, 85, 85)
                    feedback_timer = 0.45
                    continue

                time_until = n["time"] - song_time
                ny = HIT_LINE_Y - (time_until * SCROLL_SPEED)
                if -40 <= ny <= HEIGHT + 40:
                    draw_trail(screen, n["lane"], ny, HIT_LINE_Y, LANE_COLORS[n["lane"]])
                    nx = BOARD_X + n["lane"] * LANE_WIDTH + 10
                    pygame.draw.rect(
                        screen,
                        LANE_COLORS[n["lane"]],
                        (nx, ny - 12, LANE_WIDTH - 20, 24),
                        border_radius=5,
                    )

            hud_score = font_md.render(f"SCORE {score}", True, (255, 255, 255))
            hud_combo = font_md.render(f"{combo}x", True, (255, 220, 120))
            hud_off = font_sm.render(f"Offset: {offset:+.2f}s ([ / ]) | P: Pause | R: Restart", True, (150, 150, 170))
            screen.blit(hud_score, (20, 20))
            screen.blit(hud_combo, (WIDTH - hud_combo.get_width() - 20, 20))
            screen.blit(hud_off, (20, HEIGHT - 32))

            if feedback_timer > 0 and not paused:
                fb = font_lg.render(feedback_text, True, feedback_color)
                screen.blit(fb, (WIDTH // 2 - fb.get_width() // 2, HIT_LINE_Y - 120))
                if feedback_ms:
                    mt = font_sm.render(feedback_ms, True, (220, 225, 235))
                    screen.blit(mt, (WIDTH // 2 - mt.get_width() // 2, HIT_LINE_Y - 76))

            if paused:
                overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                overlay.fill((10, 12, 18, 160))
                screen.blit(overlay, (0, 0))
                pt = font_lg.render("PAUSED", True, (255, 255, 255))
                screen.blit(pt, (WIDTH // 2 - pt.get_width() // 2, 310))
                sub = font_sm.render("P: Resume  |  R: Restart  |  ESC: Menu", True, (185, 195, 215))
                screen.blit(sub, (WIDTH // 2 - sub.get_width() // 2, 368))

            all_done = all(n["hit"] or n["missed"] for n in notes)
            if not paused and all_done and not pygame.mixer.music.get_busy():
                state = "results"

        elif state == "results":
            total = max(1, sum(counts.values()))
            weighted = counts["PERFECT"] * 1.0 + counts["GOOD"] * 0.7 + counts["OKAY"] * 0.4
            acc = (weighted / total) * 100
            rank = get_rank(acc)

            title = font_lg.render(f"RANK: {rank}", True, (120, 255, 170))
            screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 140))

            lines = [
                f"Score: {score}",
                f"Accuracy: {acc:.1f}%",
                f"Max Combo: {max_combo}",
                f"Perfect: {counts['PERFECT']}  |  Good: {counts['GOOD']}",
                f"Okay: {counts['OKAY']}  |  Miss: {counts['MISS']}",
                "",
                "R: Replay  |  SPACE / ESC: Menu",
            ]
            for i, line in enumerate(lines):
                t = font_md.render(line, True, (235, 235, 245))
                screen.blit(t, (WIDTH // 2 - t.get_width() // 2, 240 + i * 44))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()