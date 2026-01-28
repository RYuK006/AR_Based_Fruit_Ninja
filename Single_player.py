import cv2
import mediapipe as mp
import numpy as np
import random
import time
from collections import deque

# --- 1. CONFIGURATION ---
WIDTH, HEIGHT = 1280, 720 
GRAVITY = 0.4
BLADE_LENGTH = 15
SPAWN_RATE = 0.8
GAME_DURATION = 90
HIT_RADIUS = 40
MIN_SPEED = 18 
MAX_SPEED = 25 
HAND_LOCK_THRESHOLD = 200 

# Power Up Config
POWERUP_CHANCE = 0.05 
BLITZ_DURATION = 5    

# Colors
COLOR_WHITE = (255, 255, 255)
COLOR_BLACK = (0, 0, 0)
COLOR_GREEN = (0, 255, 0)
COLOR_RED = (0, 0, 255)
COLOR_CYAN = (255, 255, 0)
COLOR_YELLOW = (0, 255, 255)
COLOR_GOLD = (0, 215, 255)
COLOR_PURPLE = (255, 0, 255)

FRUIT_LIST = ['watermelon', 'apple', 'orange', 'mango', 'banana', 'pomegranate']

# --- 2. ASSET LOADING & HELPERS ---
def load_asset(path, scale=1.0):
    try:
        img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
        if img is None: return None
        if scale != 1.0:
            new_w = int(img.shape[1] * scale)
            new_h = int(img.shape[0] * scale)
            img = cv2.resize(img, (new_w, new_h))
        return img
    except:
        return None

def dim_image(image, factor=0.6):
    if image is None: return None
    b, g, r, a = cv2.split(image)
    return cv2.merge((
        np.clip(b.astype(np.float32) * factor, 0, 255).astype(np.uint8),
        np.clip(g.astype(np.float32) * factor, 0, 255).astype(np.uint8),
        np.clip(r.astype(np.float32) * factor, 0, 255).astype(np.uint8),
        a
    ))

def rotate_image(image, angle):
    if image is None: return None
    (h, w) = image.shape[:2]
    (cX, cY) = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D((cX, cY), angle, 1.0)
    cos, sin = np.abs(M[0, 0]), np.abs(M[0, 1])
    nW, nH = int((h * sin) + (w * cos)), int((h * cos) + (w * sin))
    M[0, 2] += (nW / 2) - cX
    M[1, 2] += (nH / 2) - cY
    return cv2.warpAffine(image, M, (nW, nH), borderMode=cv2.BORDER_CONSTANT, borderValue=(0,0,0,0))

def overlay_transparent(background, overlay, x, y, alpha_master=1.0):
    if overlay is None: return
    bg_h, bg_w, _ = background.shape
    ol_h, ol_w, _ = overlay.shape
    x, y = int(x - ol_w / 2), int(y - ol_h / 2)
    y1, y2 = max(0, y), min(bg_h, y + ol_h)
    x1, x2 = max(0, x), min(bg_w, x + ol_w)
    y1o, y2o = max(0, -y), min(ol_h, bg_h - y)
    x1o, x2o = max(0, -x), min(ol_w, bg_w - x)
    if y1 >= y2 or x1 >= x2 or y1o >= y2o or x1o >= x2o: return
    
    alpha_s = (overlay[y1o:y2o, x1o:x2o, 3] / 255.0) * alpha_master
    alpha_l = 1.0 - alpha_s
    for c in range(3):
        background[y1:y2, x1:x2, c] = (alpha_s * overlay[y1o:y2o, x1o:x2o, c] +
                                       alpha_l * background[y1:y2, x1:x2, c])

# --- ASSET LOADING ---
fruit_assets = {}
img_bomb = load_asset('bomb.png', scale=0.8)
img_explosion = load_asset('explosion.png', scale=1.0)
img_ice = load_asset('ice_bottle.png', scale=0.8)
img_blitz = load_asset('colored_bomb.png', scale=0.8)
img_gold = load_asset('golden_pineapple.png', scale=0.8)

for fruit in FRUIT_LIST:
    raw_half_1 = load_asset(f'{fruit}_half_1.png', scale=0.8)
    raw_half_2 = load_asset(f'{fruit}_half_2.png', scale=0.8)
    fruit_assets[fruit] = {
        'whole': load_asset(f'{fruit}.png', scale=0.8),
        'half_1': dim_image(raw_half_1, factor=0.6),
        'half_2': dim_image(raw_half_2, factor=0.6),
        'splash': load_asset(f'{fruit}_splash.png', scale=0.8)
    }

# --- 3. CLASS DEFINITIONS ---

class Button:
    def __init__(self, x, y, w, h, text, color=COLOR_GREEN):
        self.rect = (x, y, w, h)
        self.text = text
        self.color = color
        self.hover_color = (min(255, color[0]+50), min(255, color[1]+50), min(255, color[2]+50))
        self.is_hovered = False

    def draw(self, frame):
        x, y, w, h = self.rect
        c = self.hover_color if self.is_hovered else self.color
        cv2.rectangle(frame, (x, y), (x + w, y + h), c, -1)
        cv2.rectangle(frame, (x, y), (x + w, y + h), COLOR_WHITE, 3)
        font = cv2.FONT_HERSHEY_SIMPLEX
        text_size = cv2.getTextSize(self.text, font, 1.5, 3)[0]
        text_x = x + (w - text_size[0]) // 2
        text_y = y + (h + text_size[1]) // 2
        cv2.putText(frame, self.text, (text_x, text_y), font, 1.5, COLOR_BLACK, 3)

    def is_clicked(self, mouse_x, mouse_y, clicked_state):
        x, y, w, h = self.rect
        if x < mouse_x < x + w and y < mouse_y < y + h:
            self.is_hovered = True
            if clicked_state: return True
        else:
            self.is_hovered = False
        return False

class GameObject:
    def __init__(self, img, x, y, vx, vy, obj_type, fruit_name=None):
        self.img = img
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.type = obj_type 
        self.fruit_name = fruit_name
        self.active = True
        self.alpha = 1.0
        self.angle = 0
        self.angular_velocity = random.uniform(-10, 10)
        
        if img is not None:
            self.width, self.height = img.shape[1], img.shape[0]
            self.radius = max(self.width, self.height) // 2
        else:
            self.radius = 40

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += GRAVITY 
        self.angle += self.angular_velocity
        if self.y > HEIGHT + 100: self.active = False

    def draw(self, frame):
        if not self.active: return
        if self.img is not None:
            rotated_img = rotate_image(self.img, self.angle)
            overlay_transparent(frame, rotated_img, self.x, self.y, self.alpha)
        else:
            # Fallback Shapes
            c = COLOR_GREEN
            if self.type == "bomb": c = COLOR_BLACK
            elif self.type == "ice": c = COLOR_CYAN
            elif self.type == "blitz": c = COLOR_PURPLE
            elif self.type == "gold": c = COLOR_GOLD
            cv2.circle(frame, (int(self.x), int(self.y)), self.radius, c, -1)
            cv2.circle(frame, (int(self.x), int(self.y)), self.radius, COLOR_WHITE, 2)
            label = self.type.upper() if self.type != "fruit" else ""
            if label:
                cv2.putText(frame, label, (int(self.x)-30, int(self.y)+5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, COLOR_WHITE, 2)

class Particle(GameObject):
    def __init__(self, img, x, y, vx, vy, lifetime=20, apply_gravity=True, spin=False, fade_speed=0.0):
        super().__init__(img, x, y, vx, vy, "particle")
        self.lifetime = lifetime
        self.age = 0
        self.apply_gravity = apply_gravity
        self.fade_speed = fade_speed
        if not spin: self.angular_velocity = 0

    def update(self):
        if self.apply_gravity: super().update()
        else:
            self.x += self.vx
            self.y += self.vy
        self.age += 1
        if self.lifetime and self.age > self.lifetime: self.active = False
        if self.fade_speed > 0:
            self.alpha -= self.fade_speed
            if self.alpha <= 0: self.active = False

# --- 4. GAME STATE & LEADERBOARD ---

mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7)
cap = cv2.VideoCapture(0)
cap.set(3, 1280); cap.set(4, 720)
WIDTH = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
HEIGHT = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

# Mouse State
mouse_pos = (0, 0)
mouse_clicked = False

def mouse_callback(event, x, y, flags, param):
    global mouse_pos, mouse_clicked
    if event == cv2.EVENT_MOUSEMOVE:
        mouse_pos = (x, y)
    elif event == cv2.EVENT_LBUTTONDOWN:
        mouse_clicked = True

cv2.namedWindow("AR Fruit Ninja")
cv2.setMouseCallback("AR Fruit Ninja", mouse_callback)

# Game Variables
state = "MENU"
objects, particles = [], []
blade_points = deque(maxlen=BLADE_LENGTH)
score = 0
lives = 3
start_time = 0
last_spawn = 0
blitz_end_time = 0  
popup_text = ""     
popup_timer = 0

# UI Components
btn_start = Button(WIDTH//2 - 150, HEIGHT//2 - 50, 300, 100, "START", COLOR_GREEN)
btn_restart = Button(WIDTH//2 - 150, HEIGHT - 150, 300, 100, "RESTART", COLOR_CYAN)

leaderboard = []
current_player_id = 1
score_saved = False

spawned_gold = False
spawned_ice = False
spawned_blitz = False

def reset_game():
    global score, lives, start_time, last_spawn, objects, particles, blitz_end_time, score_saved
    global spawned_gold, spawned_ice, spawned_blitz
    score, lives = 0, 3
    start_time = time.time()
    last_spawn = time.time()
    blitz_end_time = 0
    score_saved = False
    objects.clear(); particles.clear()
    spawned_gold = spawned_ice = spawned_blitz = False

def save_score():
    global current_player_id, score_saved
    if not score_saved:
        leaderboard.append({'id': current_player_id, 'score': score})
        leaderboard.sort(key=lambda x: x['score'], reverse=True)
        current_player_id += 1
        score_saved = True

def draw_leaderboard(frame):
    overlay = frame.copy()
    cv2.rectangle(overlay, (WIDTH//2 - 200, 150), (WIDTH//2 + 200, 500), COLOR_BLACK, -1)
    cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)
    cv2.putText(frame, "LEADERBOARD (TOP 5)", (WIDTH//2 - 180, 190), 
                cv2.FONT_HERSHEY_SIMPLEX, 1, COLOR_YELLOW, 2)
    
    count = 0
    for i, entry in enumerate(leaderboard):
        if count >= 5: break
        text = f"#{i+1} Player {entry['id']} : {entry['score']}"
        cv2.putText(frame, text, (WIDTH//2 - 150, 240 + (i*50)), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1, COLOR_WHITE, 2)
        count += 1

def create_slice_particles(obj):
    global particles
    downward_push = random.uniform(8, 15)
    
    if obj.type == "fruit":
        f_name = obj.fruit_name
        half1 = fruit_assets[f_name]['half_1']
        half2 = fruit_assets[f_name]['half_2']
        splash = fruit_assets[f_name]['splash']
        
        if splash is not None:
             particles.append(Particle(splash, obj.x, obj.y, obj.vx*0.5, 0, lifetime=None, apply_gravity=True, spin=False, fade_speed=0.05))
        
        if half1 is not None:
            p1 = Particle(half1, obj.x, obj.y, obj.vx + random.uniform(-8, -3), max(0, obj.vy) + downward_push, None, True, True, 0.01)
            p1.angular_velocity = -20
            particles.append(p1)
        if half2 is not None:
            p2 = Particle(half2, obj.x, obj.y, obj.vx + random.uniform(3, 8), max(0, obj.vy) + downward_push, None, True, True, 0.01)
            p2.angular_velocity = 20
            particles.append(p2)

    elif obj.type in ["ice", "blitz", "gold"]:
        color_img = img_explosion # Default
        if obj.type == "ice": color_img = dim_image(img_explosion, 0.8) 
        if color_img is not None:
             particles.append(Particle(color_img, obj.x, obj.y, 0, 0, 20, False, False, 0.1))

# --- 5. MAIN LOOP ---
while cap.isOpened():
    ret, frame = cap.read()
    if not ret: break
    frame = cv2.flip(frame, 1)
    
    # Capture inputs
    current_click = mouse_clicked
    mouse_clicked = False 
    
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = hands.process(rgb)
    
    finger_pos = None
    if results.multi_hand_landmarks:
        lm = results.multi_hand_landmarks[0].landmark
        finger_pos = (int(lm[8].x * WIDTH), int(lm[8].y * HEIGHT))
        blade_points.append(finger_pos)
    else:
        blade_points.clear()

    # --- STATE: MENU ---
    if state == "MENU":
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (WIDTH, HEIGHT), (50, 50, 50), -1)
        cv2.addWeighted(overlay, 0.8, frame, 0.2, 0, frame)
        
        cv2.putText(frame, "AR FRUIT NINJA", (WIDTH//2 - 300, 200), cv2.FONT_HERSHEY_SIMPLEX, 3, COLOR_RED, 5)
        
        btn_start.draw(frame)
        if btn_start.is_clicked(mouse_pos[0], mouse_pos[1], current_click):
            reset_game()
            state = "PLAYING"

    # --- STATE: PLAYING ---
    elif state == "PLAYING":
        current_time = time.time()
        time_elapsed = current_time - start_time
        time_remaining = max(0, int(GAME_DURATION - time_elapsed))
        
        is_blitz = current_time < blitz_end_time
        if is_blitz:
            overlay = frame.copy()
            cv2.rectangle(overlay, (0,0), (WIDTH, HEIGHT), COLOR_PURPLE, 20)
            cv2.addWeighted(overlay, 0.3, frame, 0.7, 0, frame)
            cv2.putText(frame, "!!! BLITZ MODE !!!", (WIDTH//2 - 200, 150), cv2.FONT_HERSHEY_SIMPLEX, 1.5, random.choice([COLOR_CYAN, COLOR_YELLOW]), 3)

        spawn_rate_final = 0.2 if is_blitz else SPAWN_RATE

        if current_time - last_spawn > spawn_rate_final:
            last_spawn = current_time
            sx = random.randint(200, WIDTH - 200)
            sy = HEIGHT + 50
            vx = random.randint(-10, 10)
            vy = random.randint(-MAX_SPEED, -MIN_SPEED)
            
            obj_type = "fruit"
            f_name = random.choice(FRUIT_LIST)
            img = fruit_assets[f_name]['whole']
            
            rand_val = random.random()
            
            # Guaranteed Drops Logic
            forced_drop = False
            if time_remaining < 60 and not spawned_gold and rand_val < 0.2:
                obj_type, img, f_name = "gold", img_gold, None
                spawned_gold = True
                forced_drop = True
            elif time_remaining < 40 and not spawned_blitz and rand_val < 0.2:
                obj_type, img, f_name = "blitz", img_blitz, None
                spawned_blitz = True
                forced_drop = True
            elif time_remaining < 20 and not spawned_ice and rand_val < 0.2:
                obj_type, img, f_name = "ice", img_ice, None
                spawned_ice = True
                forced_drop = True

            if not forced_drop:
                if rand_val < 0.1: 
                    obj_type, img, f_name = "bomb", img_bomb, None
                elif rand_val < 0.15: 
                    pu_roll = random.random()
                    if pu_roll < 0.33: obj_type, img, f_name = "ice", img_ice, None
                    elif pu_roll < 0.66: obj_type, img, f_name = "blitz", img_blitz, None
                    else: obj_type, img, f_name = "gold", img_gold, None
            
            obj = GameObject(img, sx, sy, vx, vy, obj_type, f_name)
            if obj_type != "fruit": obj.angular_velocity = 15
            objects.append(obj)

        for obj in objects: obj.update()
        objects = [o for o in objects if o.active]
        for p in particles: p.update()
        particles = [p for p in particles if p.active]

        for obj in objects:
            if not obj.active: continue
            hit = False
            hit_source = "finger"
            
            if finger_pos:
                dist = np.linalg.norm(np.array(finger_pos) - np.array([obj.x, obj.y]))
                if dist < (obj.radius + HIT_RADIUS): hit = True
            
            if is_blitz and obj.y < HEIGHT - 50 and obj.type != "bomb":
                hit = True
                hit_source = "blitz"
                cv2.line(frame, (WIDTH//2, HEIGHT//2), (int(obj.x), int(obj.y)), COLOR_PURPLE, 5)

            if hit:
                obj.active = False
                create_slice_particles(obj)
                
                if obj.type == "fruit": score += 10
                elif obj.type == "bomb":
                    if hit_source == "finger":
                        lives -= 1
                        particles.append(Particle(img_explosion, obj.x, obj.y, 0,0, 20, False, False, 0.05))
                elif obj.type == "ice":
                    start_time += 5 
                    popup_text = "+5 SECONDS!"; popup_timer = 30
                elif obj.type == "gold":
                    score += 100
                    popup_text = "+100 PTS!"; popup_timer = 30
                elif obj.type == "blitz":
                    blitz_end_time = time.time() + BLITZ_DURATION
                    popup_text = "BLITZ MODE!"; popup_timer = 30

        if lives <= 0 or time_remaining == 0:
            save_score()
            state = "GAMEOVER"

        for obj in objects: obj.draw(frame)
        for p in particles: p.draw(frame)
        
        if len(blade_points) > 1:
            for i in range(1, len(blade_points)):
                thk = int(np.sqrt(i) * 4)
                cv2.line(frame, blade_points[i-1], blade_points[i], COLOR_WHITE, thk)
                
        cv2.putText(frame, f"SCORE: {score}", (30, 60), cv2.FONT_HERSHEY_SIMPLEX, 1.5, COLOR_YELLOW, 3)
        t_color = COLOR_YELLOW
        if popup_text == "+5 SECONDS!" and popup_timer > 0: t_color = COLOR_CYAN
        mins, secs = divmod(time_remaining, 60)
        cv2.putText(frame, f"TIME: {mins:02}:{secs:02}", (WIDTH - 250, 60), cv2.FONT_HERSHEY_SIMPLEX, 1.5, t_color, 3)
        cv2.putText(frame, "LIVES: " + "<3 "*lives, (30, 120), cv2.FONT_HERSHEY_SIMPLEX, 1, COLOR_RED, 2)

        if popup_timer > 0:
            scale = 1.0 + (popup_timer/60.0)
            cv2.putText(frame, popup_text, (WIDTH//2 - 150, HEIGHT//2), cv2.FONT_HERSHEY_SIMPLEX, scale, COLOR_WHITE, 3)
            popup_timer -= 1

    # --- STATE: GAMEOVER ---
    elif state == "GAMEOVER":
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (WIDTH, HEIGHT), (0,0,0), -1)
        cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)
        cv2.putText(frame, "GAME OVER", (WIDTH//2 - 200, 80), cv2.FONT_HERSHEY_SIMPLEX, 2, COLOR_RED, 4)
        cv2.putText(frame, f"YOUR SCORE: {score}", (WIDTH//2 - 150, 130), cv2.FONT_HERSHEY_SIMPLEX, 1.2, COLOR_WHITE, 2)
        
        draw_leaderboard(frame)
        
        btn_restart.draw(frame)
        if btn_restart.is_clicked(mouse_pos[0], mouse_pos[1], current_click):
            reset_game()
            state = "PLAYING"

    # Draw Finger
    if finger_pos: cv2.circle(frame, finger_pos, 10, COLOR_WHITE, -1)
    
    cv2.imshow("AR Fruit Ninja", frame)
    if cv2.waitKey(1) & 0xFF == 27: break

cap.release()
cv2.destroyAllWindows()