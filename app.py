from flask import Flask, render_template, request, redirect, url_for, session
from users import users



QUESTIONS = [
    {
        "question": "What is 2 + 2?",
        "choices": ["3", "4", "5", "6"],
        "answer": "4"
    },
    {
        "question": "Why is the sky blue?",
        "choices": ["The sky just likes being blue", "The particles in the sky reflect blue light", "No clue", "Because the sun is blue"],
        "answer": "The particles in the sky reflect blue light"
    },
    {
        "question": "5 x 3 = ?",
        "choices": ["8", "15", "10", "20"],
        "answer": "15"
    },
    {
        "question": "Water freezes at?",
        "choices": ["0°C", "50°C", "100°C", "10°C"],
        "answer": "0°C"
    },
    {
        "question": "HTML stands for?",
        "choices": [
            "Hyper Text Markup Language",
            "Hot Women in your Area",
            "How To Make Lasagna",
            "Hyper Trainer Machine"
        ],
        "answer": "Hyper Text Markup Language"
    },
    {
        "question": "Earth is a?",
        "choices": ["Star", "Planet", "Moon", "Asteroid"],
        "answer": "Planet"
    },
    {
        "question": "10 / 2 = ?",
        "choices": ["2", "5", "10", "20"],
        "answer": "5"
    },
    {
        "question": "Python is a?",
        "choices": ["Snake only", "Programming language", "Game", "Browser"],
        "answer": "Programming language"
    },
    {
        "question": "Sun rises in the?",
        "choices": ["West", "North", "East", "South"],
        "answer": "East"
    },
    {
        "question": "3² equals?",
        "choices": ["6", "9", "12", "3"],
        "answer": "9"
    }
]

scores = {}

app = Flask(__name__)
app.secret_key = "secret123"

ADMIN_USER = "brighterthanyou"
ADMIN_PASS = "smartpassword"


# ---------------- LOGIN ----------------
@app.route("/", methods=["GET", "POST"])
def login():
    session.clear()
    error = None

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        # admin login
        if username == ADMIN_USER and password == ADMIN_PASS:
            session["admin"] = True
            return redirect(url_for("admin"))

        # normal user login
        if username in users and users[username][0] == password:
            session["user"] = username
            return redirect(url_for("quiz"))

        # login failed
        error = "Invalid login. Please try again."

    return render_template("login.html", error=error)

@app.route("/edit_account", methods=["GET", "POST"])
def edit_account():
    if "user" not in session:
        return redirect(url_for("login"))

    current_username = session["user"]

    if request.method == "POST":
        new_username = request.form["username"].strip()
        new_password = request.form["password"].strip()

        if new_username != current_username and new_username in users:
            return render_template(
                "edit_account.html",
                error="Username already exists!"
            )

        user_data = users[current_username]

        if new_password:
            user_data[0] = new_password

        if new_username != current_username:
            users[new_username] = user_data
            del users[current_username]
            session["user"] = new_username

        return redirect(url_for("dashboard"))

    return render_template("edit_account.html")

# ---------------- REGISTER ----------------
@app.route("/register", methods=["GET", "POST"])
def register():

    error = None

    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"].strip()
        name = request.form["name"].strip()
        age = request.form["age"].strip()
        address = request.form["address"].strip()
        grade = request.form["grade"].strip()

        # ✅ username already exists
        if username in users:
            error = "Username already exists. Please choose another."
            return render_template("register.html", error=error)

        # ✅ empty field check
        if not username or not password or not name or not age or not address or not grade:
            error = "All fields are required."
            return render_template("register.html", error=error)

        # ✅ limits
        if int(age) > 18 or int(grade) > 12:
            error = "Invalid age or grade."
            return render_template("register.html", error=error)

        users[username] = [
            password,
            name,
            int(age),
            address,
            int(grade)
        ]

        return redirect(url_for("login"))

    return render_template("register.html", error=error)



# ---------------- QUIZ PAGE ----------------
@app.route("/quiz", methods=["GET", "POST"])
def quiz():

    if "user" not in session:
        return redirect(url_for("login"))

    # start quiz
    if "q_index" not in session:
        session["q_index"] = 0
        session["answers"] = []

    # user submitted answer
    if request.method == "POST":
        print("FORM DATA:", request.form)

        answer = request.form.get("answer")

        # get answers safely
        answers = session.get("answers", [])

        # add new answer
        answers.append(answer)

        # save back into session (IMPORTANT)
        session["answers"] = answers
        session["q_index"] += 1
        session.modified = True

        return redirect(url_for("quiz"))

    q_index = session["q_index"]

    # finished quiz
    if q_index >= len(QUESTIONS):
        print("SAVED ANSWERS:", session["answers"])
        score = 0
        results = []

        for i, q in enumerate(QUESTIONS):
            user_answer = session["answers"][i] if i < len(session["answers"]) else None
            correct = q["answer"]

            # normalize answers
            is_correct = str(user_answer).strip() == str(correct).strip()

            if is_correct:
                score += 1

            results.append({
                "question": q["question"],
                "user_answer": user_answer,
                "correct_answer": correct,
                "correct": is_correct
            })

            # ---------- SAVE USER SCORE ----------
            username = session["user"]

            # add score slot if missing
            if len(users[username]) < 6:
                users[username].append(score)
            else:
                users[username][5] = score


        # make sure score slot exists (for old accounts)
        if len(users[session["user"]]) < 6:
            users[session["user"]].append(0)

        # save score
        users[session["user"]][5] = score


        # reset session quiz data
        session.pop("q_index")
        session.pop("answers")

        return render_template(
            "result.html",
            score=score,
            total=len(QUESTIONS),
            results=results
        )

    # show current question
    question = QUESTIONS[q_index]

    return render_template(
        "quiz.html",
        question=question,
        q_index=q_index,
        total=len(QUESTIONS)
    )


# ---------------- ADMIN PANEL ----------------
@app.route("/admin")
@app.route("/admin")
def admin():
    if "admin" not in session:
        return redirect(url_for("login"))

    # create leaderboard
    leaderboard = sorted(
        users.items(),
        key=lambda u: u[1][5] if len(u[1]) > 5 else 0,
        reverse=True
    )

    return render_template(
        "admin.html",
        users=users,
        leaderboard=leaderboard
    )


# delete user
@app.route("/delete/<username>", methods=["POST"])
def delete_user(username):

    # safety check — must come from admin page form
    if "admin" not in session:
        return redirect(url_for("login"))

    if username in users:
        users.pop(username)

    return redirect(url_for("admin"))



# edit user
@app.route("/edit/<user>", methods=["GET", "POST"])
def edit(user):

    if request.method == "POST":

        # --- GET DATA FROM FORM ---
        name = request.form["name"].strip()
        age = request.form["age"].strip()
        address = request.form["address"].strip()
        grade = request.form["grade"].strip()

        # --- PART 3 GOES HERE ---
        # Prevent empty fields
        if not name or not age or not address or not grade:
            return "<h3>All fields are required!</h3>"

        # Prevent invalid numbers
        if int(age) > 18 or int(grade) > 12:
            return "<h3>Invalid age or grade.</h3>"

        # --- SAVE DATA ---
        users[user][1] = name
        users[user][2] = int(age)
        users[user][3] = address
        users[user][4] = int(grade)


        return redirect(url_for("admin"))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ---------------- USER PROFILE EDIT ----------------
@app.route("/profile", methods=["GET", "POST"])
def profile():

    # must be logged in
    if "user" not in session:
        return redirect(url_for("login"))

    username = session["user"]

    if request.method == "POST":

        name = request.form["name"].strip()
        age = request.form["age"].strip()
        address = request.form["address"].strip()
        grade = request.form["grade"].strip()

        # prevent empty fields
        if not name or not age or not address or not grade:
            return "<h3>All fields are required!</h3>"

        # limits
        if int(age) > 18 or int(grade) > 12:
            return "<h3>Invalid age or grade.</h3>"

        # save changes
        users[username][1] = name
        users[username][2] = int(age)
        users[username][3] = address
        users[username][4] = int(grade)

        return redirect(url_for("quiz"))

    return render_template(
        "profile.html",
        user=username,
        data=users[username]
    )

if __name__ == "__main__":
    app.run(debug=True, port=33414)