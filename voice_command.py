import pygame
import numpy as np
import speech_recognition as sr
import joblib
import hashlib
import threading

VECTOR_SIZE = 64

# =============================
# VECTOR FUNCTION
# =============================

def text_to_vector(text, n=3, dim=VECTOR_SIZE):
    text = text.lower()
    vec = np.zeros(dim)

    for i in range(len(text) - n + 1):
        ngram = text[i:i+n]
        h = hashlib.md5(ngram.encode()).hexdigest()
        idx = int(h,16) % dim
        vec[idx] += 1

    return vec


# =============================
# LOAD MODELS
# =============================

intent_model = joblib.load("intent_model.pkl")
speed_model = joblib.load("speed_model.pkl")

intent_map = {
0:"STOP",
1:"FORWARD",
2:"BACKWARD",
3:"LEFT",
4:"RIGHT"
}

speed_map = {
0:2,
1:4,
2:6
}


# =============================
# GLOBAL STATE
# =============================

command_text = ""
current_action = "STOP"

direction = "UP"
speed_value = 3

robot_x = 350
robot_y = 350


# =============================
# STOP FUNCTION
# =============================

def stop_robot():

    global current_action

    current_action = "STOP"

    print("Robot stopped")


# =============================
# SPEECH THREAD
# =============================

def listen_command():

    global command_text

    r = sr.Recognizer()

    with sr.Microphone() as source:

        r.adjust_for_ambient_noise(source)

        while True:
            try:

                print("\nSay command...")
                audio = r.listen(source)

                text = r.recognize_google(audio)
                text = text.lower()

                print("You said:", text)

                command_text = text

            except:
                pass


# =============================
# PREDICT COMMAND
# =============================

def predict_command(text):

    vec = text_to_vector(text)
    vec = vec.reshape(1,-1)

    intent = intent_model.predict(vec)[0]
    speed = speed_model.predict(vec)[0]

    return intent, speed


# =============================
# PYGAME SETUP
# =============================

pygame.init()

WIDTH = 700
HEIGHT = 700

screen = pygame.display.set_mode((WIDTH,HEIGHT))
pygame.display.set_caption("Speech Robot Simulation")

clock = pygame.time.Clock()


# =============================
# ROBOT SETTINGS
# =============================

robot_size = 30

obstacles = [
pygame.Rect(350,200,60,60),
pygame.Rect(450,250,60,60),
pygame.Rect(250,500,60,60)
]


# =============================
# COLLISION CHECK
# =============================

def check_collision(rect):

    if rect.left < 0 or rect.right > WIDTH or rect.top < 0 or rect.bottom > HEIGHT:
        return True

    for obs in obstacles:
        if rect.colliderect(obs):
            return True

    return False


# =============================
# MOVEMENT
# =============================

def move_forward():

    global robot_x, robot_y

    new_x = robot_x
    new_y = robot_y

    if direction == "UP":
        new_y -= speed_value

    elif direction == "DOWN":
        new_y += speed_value

    elif direction == "LEFT":
        new_x -= speed_value

    elif direction == "RIGHT":
        new_x += speed_value

    rect = pygame.Rect(new_x,new_y,robot_size,robot_size)

    if not check_collision(rect):
        robot_x = new_x
        robot_y = new_y


def move_backward():

    global robot_x, robot_y

    new_x = robot_x
    new_y = robot_y

    if direction == "UP":
        new_y += speed_value

    elif direction == "DOWN":
        new_y -= speed_value

    elif direction == "LEFT":
        new_x += speed_value

    elif direction == "RIGHT":
        new_x -= speed_value

    rect = pygame.Rect(new_x,new_y,robot_size,robot_size)

    if not check_collision(rect):
        robot_x = new_x
        robot_y = new_y


def turn_left():

    global direction

    dirs = ["UP","LEFT","DOWN","RIGHT"]
    direction = dirs[(dirs.index(direction)+1)%4]

    print("Turning Left ->",direction)


def turn_right():

    global direction

    dirs = ["UP","RIGHT","DOWN","LEFT"]
    direction = dirs[(dirs.index(direction)+1)%4]

    print("Turning Right ->",direction)


# =============================
# START VOICE THREAD
# =============================

threading.Thread(target=listen_command, daemon=True).start()


# =============================
# MAIN LOOP
# =============================

running = True

while running:

    screen.fill((25,25,25))

    # grid
    for x in range(0, WIDTH, 40):
        pygame.draw.line(screen,(50,50,50),(x,0),(x,HEIGHT))

    for y in range(0, HEIGHT, 40):
        pygame.draw.line(screen,(50,50,50),(0,y),(WIDTH,y))


    # wall border
    pygame.draw.rect(screen,(180,180,180),(0,0,WIDTH,HEIGHT),6)


    # obstacles
    for obs in obstacles:
        pygame.draw.rect(screen,(220,80,80),obs)


    # robot
    robot_rect = pygame.Rect(robot_x,robot_y,robot_size,robot_size)
    pygame.draw.rect(screen,(70,170,255),robot_rect)


    # direction arrow
    cx = robot_x + robot_size//2
    cy = robot_y + robot_size//2

    if direction == "UP":
        pygame.draw.line(screen,(255,255,0),(cx,cy),(cx,cy-20),3)

    elif direction == "DOWN":
        pygame.draw.line(screen,(255,255,0),(cx,cy),(cx,cy+20),3)

    elif direction == "LEFT":
        pygame.draw.line(screen,(255,255,0),(cx,cy),(cx-20,cy),3)

    elif direction == "RIGHT":
        pygame.draw.line(screen,(255,255,0),(cx,cy),(cx+20,cy),3)


    pygame.display.update()
    clock.tick(60)


    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False


    # =========================
    # VOICE COMMAND PROCESSING
    # =========================

    if command_text != "":

        intent, speed = predict_command(command_text)

        speed_value = speed_map[speed]
        intent_name = intent_map[intent]

        print("Intent:",intent_name,"Speed:",speed)

        if intent_name == "FORWARD":
            current_action = "FORWARD"

        elif intent_name == "BACKWARD":
            current_action = "BACKWARD"

        elif intent_name == "LEFT":
            turn_left()

        elif intent_name == "RIGHT":
            turn_right()

        elif intent_name == "STOP":
            stop_robot()

        command_text = ""


    # =========================
    # CONTINUOUS MOVEMENT
    # =========================

    if current_action == "FORWARD":
        move_forward()

    elif current_action == "BACKWARD":
        move_backward()


pygame.quit()