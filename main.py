import pygame
import random
from pygame.locals import QUIT, KEYDOWN, K_SPACE, K_r, K_UP

# -----------------------
# 基本設定
# -----------------------
WIDTH, HEIGHT = 360, 640
FPS = 60

WALL_THICK = 60
PLAYER_SIZE = 28
PLAYER_SPEED_X = 5

JUMP_POWER_X = 10
JUMP_POWER_Y = -15
GRAVITY = 0.6

SCROLL_TRIGGER_Y = HEIGHT * 0.4
SURVIVE_TIME = 20.0  # 逃げ切り秒数

# 水スピード（時間経過で加速: あなた指定の最終値）
WATER_SPEED_MIN = 2.0
WATER_SPEED_MAX = 5.2

# 色系
COLOR_BG_TOP = (25, 30, 60)        # 背景 上
COLOR_BG_BOTTOM = (10, 10, 25)     # 背景 下

COLOR_WALL_LEFT_TOP = (70, 70, 120)
COLOR_WALL_LEFT_BOTTOM = (30, 30, 50)
COLOR_WALL_RIGHT_TOP = (30, 30, 50)
COLOR_WALL_RIGHT_BOTTOM = (70, 70, 120)

COLOR_WALL_EDGE_LIGHT = (180, 180, 220)
COLOR_WALL_EDGE_DARK = (10, 10, 20)

COLOR_PLAYER_TOP = (230, 60, 60)
COLOR_PLAYER_BOTTOM = (120, 20, 20)
COLOR_PLAYER_EDGE = (255, 200, 200)
COLOR_PLAYER_HIGHLIGHT = (255, 255, 255, 60)  # うっすら光

COLOR_WATER_FILL = (50, 120, 200, 140)        # 水の本体
COLOR_WATER_LINE = (180, 220, 255, 180)       # 水面の光ライン

COLOR_TEXT = (230, 230, 240)
COLOR_TEXT_CLEAR = (120, 220, 255)

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("NINJA CLIMB")
clock = pygame.time.Clock()

def jp_font(size):
    path = pygame.font.match_font('meiryo,ms gothic,arial unicode ms')
    return pygame.font.Font(path, size) if path else pygame.font.SysFont(None, size)

FONT_SMALL = jp_font(14)
FONT_MED = jp_font(18)
FONT_BIG = jp_font(28)

# -----------------------
# 汎用：縦グラデ塗りつぶし
# -----------------------
def draw_vertical_gradient(surface, rect, top_color, bottom_color):
    for y in range(rect.height):
        ratio = y / rect.height
        r = int(top_color[0] * (1 - ratio) + bottom_color[0] * ratio)
        g = int(top_color[1] * (1 - ratio) + bottom_color[1] * ratio)
        b = int(top_color[2] * (1 - ratio) + bottom_color[2] * ratio)
        pygame.draw.line(surface, (r, g, b),
                         (rect.x, rect.y + y),
                         (rect.x + rect.width, rect.y + y))

# -----------------------
# 忍者
# -----------------------
class Player:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.vx = 0
        self.vy = 0
        self.stick_side = "left"  # "left", "right", None(空中)

    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), PLAYER_SIZE, PLAYER_SIZE)

    def update(self, keys, pressed_jump):
        if self.stick_side in ("left", "right"):
            self.vx = 0
            self.vy = 0
            if self.stick_side == "left":
                self.x = WALL_THICK + 10
            else:
                self.x = WIDTH - WALL_THICK - PLAYER_SIZE - 10

            if pressed_jump:
                self.vx = +JUMP_POWER_X if self.stick_side == "left" else -JUMP_POWER_X
                self.vy = JUMP_POWER_Y
                self.stick_side = None
        else:
            self.vy += GRAVITY
            if keys[pygame.K_LEFT]:
                self.vx -= 0.3
            if keys[pygame.K_RIGHT]:
                self.vx += 0.3
            if self.vx > PLAYER_SPEED_X:
                self.vx = PLAYER_SPEED_X
            if self.vx < -PLAYER_SPEED_X:
                self.vx = -PLAYER_SPEED_X

        self.x += self.vx
        self.y += self.vy

        # 壁に触れたら再び貼りつく
        if self.x <= WALL_THICK + 10:
            self.x = WALL_THICK + 10
            self.vx = 0
            self.vy = 0
            self.stick_side = "left"
        if self.x + PLAYER_SIZE >= WIDTH - WALL_THICK - 10:
            self.x = WIDTH - WALL_THICK - PLAYER_SIZE - 10
            self.vx = 0
            self.vy = 0
            self.stick_side = "right"

    def draw(self, surf, cam_y):
        r = self.rect()
        draw_rect = pygame.Rect(r.x, r.y - cam_y, r.w, r.h)

        # 本体グラデ
        body = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
        draw_vertical_gradient(body, body.get_rect(),
                               COLOR_PLAYER_TOP, COLOR_PLAYER_BOTTOM)

        # 擬似ハイライト（左上に白っぽい細い三角形）
        highlight = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
        pygame.draw.polygon(
            highlight,
            COLOR_PLAYER_HIGHLIGHT,
            [
                (0, 0),
                (r.w * 0.6, 0),
                (0, r.h * 0.6),
            ]
        )
        body.blit(highlight, (0, 0))

        surf.blit(body, draw_rect)
        pygame.draw.rect(surf, COLOR_PLAYER_EDGE,
                         draw_rect, 2, border_radius=6)

# -----------------------
# 背景（豪華版）
# -----------------------
def draw_background(surf):
    # 1) 背景ベース（深い紺〜黒のグラデ）
    draw_vertical_gradient(
        surf,
        pygame.Rect(0, 0, WIDTH, HEIGHT),
        COLOR_BG_TOP, COLOR_BG_BOTTOM
    )

    # 2) 遠景の「縦の光筋」(塔の奥に差し込むライトっぽい)
    #    細い縦の半透明ラインをいくつか描く
    for i in range(3):
        line_x = WIDTH // 2 + (i - 1) * 40  # 中央付近に3本
        glow = pygame.Surface((6, HEIGHT), pygame.SRCALPHA)
        # 上の方が明るく下に行くほど消える感じ
        for y in range(HEIGHT):
            alpha_ratio = max(0, 1 - y / HEIGHT)
            alpha = int(40 * alpha_ratio)
            pygame.draw.line(glow, (200, 200, 255, alpha), (3, y), (3, y))
        surf.blit(glow, (line_x - 3, 0))

    # 3) 星のきらめきっぽい小さな点（高級感ある微小な光）
    #    ランダム配置にすると毎フレーム変わってチカチカするので、固定シードを使う
    random.seed(42)
    for _ in range(25):
        sx = random.randint(WALL_THICK + 10, WIDTH - WALL_THICK - 10)
        sy = random.randint(0, HEIGHT // 2)
        radius = random.choice([1, 1, 2])  # 小さめ
        alpha = random.randint(80, 140)
        star = pygame.Surface((radius*2+1, radius*2+1), pygame.SRCALPHA)
        pygame.draw.circle(star, (255, 255, 240, alpha),
                           (radius, radius), radius)
        surf.blit(star, (sx - radius, sy - radius))

    # 4) 左右の壁（グラデ＋フチ光）
    left_wall = pygame.Surface((WALL_THICK, HEIGHT), pygame.SRCALPHA)
    draw_vertical_gradient(
        left_wall,
        left_wall.get_rect(),
        COLOR_WALL_LEFT_TOP, COLOR_WALL_LEFT_BOTTOM
    )
    # 左壁の内側右フチを少し明るく
    pygame.draw.line(left_wall, COLOR_WALL_EDGE_LIGHT,
                     (WALL_THICK-2, 0), (WALL_THICK-2, HEIGHT), 2)
    # 左壁の外側左フチを暗く
    pygame.draw.line(left_wall, COLOR_WALL_EDGE_DARK,
                     (0, 0), (0, HEIGHT), 2)
    surf.blit(left_wall, (0, 0))

    right_wall = pygame.Surface((WALL_THICK, HEIGHT), pygame.SRCALPHA)
    draw_vertical_gradient(
        right_wall,
        right_wall.get_rect(),
        COLOR_WALL_RIGHT_TOP, COLOR_WALL_RIGHT_BOTTOM
    )
    # 右壁の内側左フチを少し明るく
    pygame.draw.line(right_wall, COLOR_WALL_EDGE_LIGHT,
                     (2, 0), (2, HEIGHT), 2)
    # 右壁の外側右フチを暗く
    pygame.draw.line(right_wall, COLOR_WALL_EDGE_DARK,
                     (WALL_THICK-1, 0), (WALL_THICK-1, HEIGHT), 2)
    surf.blit(right_wall, (WIDTH - WALL_THICK, 0))

# -----------------------
# 水
# -----------------------
def draw_water(surf, cam_y, water_world_y):
    # 水の上端(世界座標→画面座標)
    water_screen_top = water_world_y - cam_y
    if water_screen_top < HEIGHT:
        fill_height = HEIGHT - water_screen_top
        if fill_height > 0:
            # 水面下の塗り
            water_surface = pygame.Surface((WIDTH, int(fill_height)), pygame.SRCALPHA)
            water_surface.fill(COLOR_WATER_FILL)
            surf.blit(water_surface, (0, int(water_screen_top)))

            # 水面の光るライン
            line_y = int(water_screen_top)
            if 0 <= line_y < HEIGHT:
                line_surf = pygame.Surface((WIDTH, 2), pygame.SRCALPHA)
                pygame.draw.rect(line_surf, COLOR_WATER_LINE, (0, 0, WIDTH, 2))
                surf.blit(line_surf, (0, line_y))

# -----------------------
# テキスト中央揃えユーティリティ
# -----------------------
def blit_center(surf, font_surface, center_x, top_y):
    x = center_x - font_surface.get_width() // 2
    surf.blit(font_surface, (x, top_y))

# -----------------------
# UI
# -----------------------
def draw_ui(surf, state, height_m, time_left):
    # 左上ステータス
    txt_h = f"HEIGHT: {int(height_m)} m"
    surf.blit(FONT_SMALL.render(txt_h, True, COLOR_TEXT), (WALL_THICK + 8, 8))

    txt_t = f"TIME: {max(0.0, time_left):04.1f}s"
    surf.blit(FONT_SMALL.render(txt_t, True, COLOR_TEXT), (WALL_THICK + 8, 28))

    # 画面中央メッセージ
    cx = WIDTH // 2

    if state == "title":
        title_img = FONT_BIG.render("NINJA CLIMB", True, COLOR_TEXT)
        msg_img = FONT_MED.render("スペースでスタート", True, COLOR_TEXT)
        blit_center(surf, title_img, cx, HEIGHT//2 - 80)
        blit_center(surf, msg_img,   cx, HEIGHT//2 - 25)

    elif state == "gameover":
        over_img = FONT_BIG.render("GAME OVER", True, COLOR_TEXT)
        again_img = FONT_MED.render("R でもう一度", True, COLOR_TEXT)
        blit_center(surf, over_img,  cx, HEIGHT//2 - 80)
        blit_center(surf, again_img, cx, HEIGHT//2 - 25)

    elif state == "clear":
        clear_img = FONT_BIG.render("CLEAR!", True, COLOR_TEXT_CLEAR)
        survive_img = FONT_MED.render("20秒逃げ切り成功", True, COLOR_TEXT_CLEAR)
        again_img = FONT_MED.render("R でもう一度", True, COLOR_TEXT)
        blit_center(surf, clear_img,    cx, HEIGHT//2 - 100)
        blit_center(surf, survive_img,  cx, HEIGHT//2 - 60)
        blit_center(surf, again_img,    cx, HEIGHT//2 - 20)

# -----------------------
# メインループ
# -----------------------
def run_game():
    state = "title"

    cam_y = 0
    player = Player(WALL_THICK + 10, HEIGHT - PLAYER_SIZE - 40)
    best_height_y = player.y

    time_left = SURVIVE_TIME
    water_y = player.y + 220
    start_time = pygame.time.get_ticks()

    while True:
        dt = clock.tick(FPS)
        pressed_jump = False

        for event in pygame.event.get():
            if event.type == QUIT:
                pygame.quit()
                return

            if event.type == KEYDOWN:
                if event.key in (K_SPACE, K_UP):
                    if state == "title":
                        state = "play"
                        cam_y = 0
                        player = Player(WALL_THICK + 10, HEIGHT - PLAYER_SIZE - 40)
                        best_height_y = player.y
                        start_time = pygame.time.get_ticks()
                        time_left = SURVIVE_TIME
                        water_y = player.y + 220
                    elif state == "play":
                        pressed_jump = True

                if event.key == K_r and state in ("gameover", "clear"):
                    state = "play"
                    cam_y = 0
                    player = Player(WALL_THICK + 10, HEIGHT - PLAYER_SIZE - 40)
                    best_height_y = player.y
                    start_time = pygame.time.get_ticks()
                    time_left = SURVIVE_TIME
                    water_y = player.y + 220

        keys = pygame.key.get_pressed()

        if state == "play":
            # 時間計算
            elapsed_s = (pygame.time.get_ticks() - start_time) / 1000.0
            time_left = max(0.0, SURVIVE_TIME - elapsed_s)

            # プレイヤー更新
            player.update(keys, pressed_jump)

            # 一番上に行った位置を記録（yが小さいほど高い）
            if player.y < best_height_y:
                best_height_y = player.y

            # カメラ追従（上昇に合わせてスクロール）
            player_screen_y = player.y - cam_y
            if player_screen_y < SCROLL_TRIGGER_Y:
                cam_y -= (SCROLL_TRIGGER_Y - player_screen_y)

            # 水は時間経過でどんどん加速
            progress = (SURVIVE_TIME - time_left) / SURVIVE_TIME  # 0.0→1.0
            current_water_speed = WATER_SPEED_MIN + (WATER_SPEED_MAX - WATER_SPEED_MIN) * progress
            water_y -= current_water_speed

            # ゲームオーバー判定: 水に飲まれた
            if player.y + PLAYER_SIZE > water_y:
                state = "gameover"

            # 時間切れまで逃げ切りならクリア
            if time_left <= 0.0:
                state = "clear"

            # 下に落ちすぎてもアウト
            if player.y - cam_y > HEIGHT + 50:
                state = "gameover"

        # 描画
        draw_background(screen)
        player.draw(screen, cam_y)
        draw_water(screen, cam_y, water_y)

        climbed_px = (HEIGHT - PLAYER_SIZE - 40) - best_height_y
        height_m = climbed_px * 0.1

        draw_ui(screen, state, height_m, time_left)

        pygame.display.flip()

if __name__ == "__main__":
    run_game()
