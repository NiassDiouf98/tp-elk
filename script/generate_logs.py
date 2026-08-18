import json
import random
import time
import uuid
from datetime import datetime

# Intervalle entre deux "vagues" de génération (en secondes)
INTERVAL = 5

# Nombre d'événements générés par vague (aléatoire entre ces bornes)
MIN_EVENTS_PER_CYCLE = 1
MAX_EVENTS_PER_CYCLE = 100

# Limite d'événements par fichier (par type d'event)
MAX_EVENTS_PER_FILE = 10_000

# --- Pics de trafic ---
# Probabilité qu'un cycle donné soit un pic (ex: rush après un cours, période d'exam)
SPIKE_PROBABILITY = 0.08
# Multiplicateur appliqué au nombre d'events du cycle en cas de pic
SPIKE_MULTIPLIER_RANGE = (5, 15)

# Fichiers de sortie (1 fichier par type d'event, en JSON Lines)
LOG_FILES = {
    "LOGIN": "logs/login.log",
    "QUIZ_SUBMITTED": "logs/quiz.log",
    "COURSE_VIEWED": "logs/course.jsonl",
    "VIDEO_WATCHED": "logs/video.jsonl",
}

# Données métier possibles
STUDENTS = [101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112]
QUIZZES = ["Q12", "Q45", "Q78", "Q90", "Q34", "Q56", "Q67", "Q89", "Q23",
           "Q11", "Q22", "Q33", "Q44", "Q55", "Q66", "Q77", "Q88", "Q99"]
COURSES = ["C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8"]

# Durée réelle (en secondes) de chaque vidéo du catalogue
VIDEO_DURATIONS = {
    "V01": 300, "V02": 480, "V03": 600, "V04": 720,
    "V05": 900, "V06": 1200, "V07": 360, "V08": 540,
}


def current_timestamp():
    return datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


def generate_common(event_type):
    return {
        "event_id": str(uuid.uuid4()),
        "event_type": event_type,
        "student_id": random.choice(STUDENTS),
        "timestamp": current_timestamp(),
    }


def generate_login():
    event = generate_common("LOGIN")
    event["action"] = "login"
    return event


def generate_quiz():
    event = generate_common("QUIZ_SUBMITTED")
    event["quiz_id"] = random.choice(QUIZZES)
    event["score"] = random.randint(0, 20)
    return event


def generate_course_viewed():
    event = generate_common("COURSE_VIEWED")
    event["course_id"] = random.choice(COURSES)
    event["duration_seconds"] = random.randint(30, 3600)
    return event


def generate_video_watched():
    event = generate_common("VIDEO_WATCHED")
    video_id = random.choice(list(VIDEO_DURATIONS.keys()))
    video_duration = VIDEO_DURATIONS[video_id]
    watched_seconds = random.randint(5, video_duration)
    event["video_id"] = video_id
    event["watched_seconds"] = watched_seconds
    event["video_duration_seconds"] = video_duration
    event["completion_rate"] = round(watched_seconds / video_duration, 2)
    return event


GENERATORS = {
    "LOGIN": generate_login,
    "QUIZ_SUBMITTED": generate_quiz,
    "COURSE_VIEWED": generate_course_viewed,
    "VIDEO_WATCHED": generate_video_watched,
}


def main():
    counts = {event_type: 0 for event_type in LOG_FILES}

    print(
        f"Démarrage du générateur "
        f"(limite: {MAX_EVENTS_PER_FILE} events/type, cycle: {INTERVAL}s, "
        f"proba pic: {int(SPIKE_PROBABILITY * 100)}%)"
    )

    while any(counts[t] < MAX_EVENTS_PER_FILE for t in counts):

        is_spike = random.random() < SPIKE_PROBABILITY
        nb_events = random.randint(MIN_EVENTS_PER_CYCLE, MAX_EVENTS_PER_CYCLE)

        if is_spike:
            multiplier = random.randint(*SPIKE_MULTIPLIER_RANGE)
            nb_events *= multiplier
            print(f"⚡ PIC DE TRAFIC détecté : x{multiplier} "
                  f"({nb_events} events ce cycle)")

        buffers = {event_type: [] for event_type in LOG_FILES}

        for _ in range(nb_events):
            # On ne génère plus un type d'event si sa limite est atteinte
            possible_types = [t for t in LOG_FILES if counts[t] < MAX_EVENTS_PER_FILE]

            if not possible_types:
                break

            event_type = random.choice(possible_types)
            event = GENERATORS[event_type]()
            buffers[event_type].append(event)
            counts[event_type] += 1

        for event_type, events in buffers.items():
            if events:
                with open(LOG_FILES[event_type], "a") as file:
                    for event in events:
                        line = json.dumps(event, ensure_ascii=False)
                        file.write(line + "\n")
                        print(line)

        status = " | ".join(
            f"{t}: {counts[t]}/{MAX_EVENTS_PER_FILE}" for t in counts
        )
        print(f"--- {status} ---")

        if all(counts[t] >= MAX_EVENTS_PER_FILE for t in counts):
            break

        time.sleep(INTERVAL)

    print("Limite atteinte pour tous les types d'events. Arrêt du générateur.")


if __name__ == "__main__":
    main()