import json
from pathlib import Path
import pygame

# config 
TRACK_NAME = "synth_party"  # you can change names from here of the different .wav files
AUDIO_FILE = Path(f"assets/audio/{TRACK_NAME}.wav")
OUTPUT_FILE = Path(f"assets/charts/{TRACK_NAME}.json")

KEY_TO_LANE = {
    pygame.K_d: 0,
    pygame.K_f: 1,
    pygame.K_j: 2,
    pygame.K_k: 3,
}


def main():
    pygame.init()
    pygame.mixer.init()
    screen = pygame.display.set_mode((520, 220))
    pygame.display.set_caption(f"Chart Recorder - {TRACK_NAME}")
    font = pygame.font.SysFont(None, 28)

    if not AUDIO_FILE.exists():
        print(f"Missing audio file: {AUDIO_FILE}")
        pygame.quit()
        return

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    pygame.mixer.music.load(str(AUDIO_FILE))

    notes = []
    started = False
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE and not started:
                    pygame.mixer.music.play()
                    started = True
                elif event.key == pygame.K_ESCAPE:
                    running = False
                elif started and event.key in KEY_TO_LANE:
                    pos_ms = pygame.mixer.music.get_pos()
                    if pos_ms >= 0:
                        notes.append(
                            {
                                "time": round(pos_ms / 1000.0, 3),
                                "lane": KEY_TO_LANE[event.key],
                            }
                        )

        screen.fill((18, 18, 24))
        if not started:
            msg = font.render("SPACE: Start | D F J K: Tap | ESC: Save", True, (240, 240, 240))
            sub = font.render(f"Target: {OUTPUT_FILE}", True, (165, 165, 185))
            screen.blit(msg, (22, 75))
            screen.blit(sub, (22, 120))
        else:
            pos_ms = pygame.mixer.music.get_pos()
            t = max(0.0, pos_ms / 1000.0)
            msg = font.render(f"Recording {TRACK_NAME}... {t:.2f}s | Notes: {len(notes)}", True, (120, 255, 160))
            hint = font.render("Press ESC when done to save JSON", True, (200, 200, 210))
            screen.blit(msg, (22, 75))
            screen.blit(hint, (22, 120))
            if not pygame.mixer.music.get_busy():
                running = False

        pygame.display.flip()

    notes.sort(key=lambda n: n["time"])
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(notes, f, indent=2)

    print(f"Saved {len(notes)} notes to {OUTPUT_FILE}")
    pygame.quit()


if __name__ == "__main__":
    main()