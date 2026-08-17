from flask import Flask, request, jsonify
import random
import threading
import time

app = Flask(__name__)

queue = []
matches = {}
lock = threading.Lock()

QUESTIONS = [
    {
        "q": "O‘zbekiston poytaxti qaysi?",
        "a": ["Toshkent", "Samarqand", "Buxoro", "Andijon"],
        "correct": 0
    },
    {
        "q": "Futbol jamoasida maydonda nechta futbolchi bo‘ladi?",
        "a": ["9", "10", "11", "12"],
        "correct": 2
    },
    {
        "q": "Yerning tabiiy yo‘ldoshi nima?",
        "a": ["Mars", "Oy", "Quyosh", "Venera"],
        "correct": 1
    },
    {
        "q": "1 kilometr necha metr?",
        "a": ["100", "500", "1000", "1500"],
        "correct": 2
    },
    {
        "q": "Android nima?",
        "a": [
            "Mobil operatsion tizim",
            "Brauzer",
            "Printer",
            "Kamera"
        ],
        "correct": 0
    },
    {
        "q": "Amir Temur kim bo‘lgan?",
        "a": [
            "Sarkarda va davlat arbobi",
            "Dengizchi",
            "Astronom",
            "Rassom"
        ],
        "correct": 0
    },
    {
        "q": "Dunyodagi eng katta okean qaysi?",
        "a": [
            "Atlantika",
            "Tinch okeani",
            "Hind okeani",
            "Shimoliy Muz"
        ],
        "correct": 1
    },
    {
        "q": "Haftada necha kun bor?",
        "a": ["5", "6", "7", "8"],
        "correct": 2
    },
    {
        "q": "Python nima?",
        "a": [
            "Dasturlash tili",
            "Telefon",
            "Brauzer",
            "Operatsion tizim"
        ],
        "correct": 0
    },
    {
        "q": "Suvning kimyoviy formulasi qaysi?",
        "a": ["CO2", "H2O", "O2", "NaCl"],
        "correct": 1
    }
]


def make_match(player1, player2):
    match_id = str(random.randint(100000, 999999))

    questions = random.sample(
        QUESTIONS,
        min(10, len(QUESTIONS))
    )

    match = {
        "id": match_id,
        "players": {
            player1: {
                "score": 0,
                "answered": []
            },
            player2: {
                "score": 0,
                "answered": []
            }
        },
        "questions": questions,
        "created": time.time(),
        "finished": False
    }

    matches[match_id] = match

    return match


@app.get("/")
def home():
    return jsonify({
        "success": True,
        "name": "UzQuiz Battle Server",
        "version": "2.3",
        "mode": "random_online_duel"
    })


@app.get("/health")
def health():
    return jsonify({
        "success": True
    })


@app.post("/match/find")
def find_match():

    data = request.get_json(silent=True) or {}

    player_id = str(
        data.get("player_id", "")
    ).strip()

    if not player_id:
        return jsonify({
            "success": False,
            "message": "player_id kerak"
        }), 400

    with lock:

        # Eski navbatdagi o'z yozuvini olib tashlash
        queue[:] = [
            x for x in queue
            if x != player_id
        ]

        if queue:

            opponent = queue.pop(0)

            match = make_match(
                opponent,
                player_id
            )

            return jsonify({
                "success": True,
                "status": "matched",
                "match_id": match["id"],
                "opponent": opponent
            })

        queue.append(player_id)

        return jsonify({
            "success": True,
            "status": "waiting",
            "message": "Raqib qidirilmoqda..."
        })


@app.get("/match/status")
def match_status():

    player_id = request.args.get(
        "player_id",
        ""
    )

    with lock:

        for match_id, match in matches.items():

            if player_id in match["players"]:

                opponent = [
                    p for p in match["players"]
                    if p != player_id
                ][0]

                return jsonify({
                    "success": True,
                    "status": "matched",
                    "match_id": match_id,
                    "opponent": opponent
                })

    return jsonify({
        "success": True,
        "status": "waiting"
    })


@app.get("/match/<match_id>")
def get_match(match_id):

    match = matches.get(match_id)

    if not match:
        return jsonify({
            "success": False,
            "message": "Match topilmadi"
        }), 404

    safe_questions = []

    for q in match["questions"]:

        safe_questions.append({
            "q": q["q"],
            "a": q["a"]
        })

    return jsonify({
        "success": True,
        "match_id": match_id,
        "questions": safe_questions,
        "players": list(
            match["players"].keys()
        )
    })


@app.post("/match/<match_id>/answer")
def answer(match_id):

    data = request.get_json(silent=True) or {}

    player_id = str(
        data.get("player_id", "")
    )

    question_index = int(
        data.get("question", -1)
    )

    answer = int(
        data.get("answer", -1)
    )

    match = matches.get(match_id)

    if not match:
        return jsonify({
            "success": False,
            "message": "Match topilmadi"
        }), 404

    if player_id not in match["players"]:
        return jsonify({
            "success": False,
            "message": "O‘yinchi matchda yo‘q"
        }), 403

    if question_index < 0 or \
       question_index >= len(match["questions"]):

        return jsonify({
            "success": False,
            "message": "Savol noto‘g‘ri"
        }), 400

    player = match["players"][player_id]

    if question_index in player["answered"]:

        return jsonify({
            "success": False,
            "message": "Bu savolga allaqachon javob berilgan"
        }), 400

    correct = (
        match["questions"]
        [question_index]
        ["correct"]
    )

    is_correct = (
        answer == correct
    )

    if is_correct:
        player["score"] += 10

    player["answered"].append(
        question_index
    )

    return jsonify({
        "success": True,
        "correct": is_correct,
        "score": player["score"]
    })


@app.get("/match/<match_id>/result")
def result(match_id):

    match = matches.get(match_id)

    if not match:
        return jsonify({
            "success": False,
            "message": "Match topilmadi"
        }), 404

    result_data = []

    for player_id, data in \
            match["players"].items():

        result_data.append({
            "player_id": player_id,
            "score": data["score"],
            "answered": len(
                data["answered"]
            )
        })

    result_data.sort(
        key=lambda x: x["score"],
        reverse=True
    )

    if result_data[0]["score"] == \
       result_data[1]["score"]:

        winner = "draw"

    else:
        winner = result_data[0]["player_id"]

    return jsonify({
        "success": True,
        "winner": winner,
        "players": result_data
    })


if __name__ == "__main__":

    print("=" * 45)
    print(" UzQuiz Battle Server 2.3")
    print(" Random Online Duel")
    print("=" * 45)

    app.run(
        host="0.0.0.0",
        port=8080
    )
