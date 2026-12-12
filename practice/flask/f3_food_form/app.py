from flask import Flask, render_template, request

app = Flask(__name__)


@app.route("/", methods=["GET", "POST"])
def index():
  food = None
  meal = None

  if request.method == "POST":
    food = request.form.get("food", "").strip()
    meal = request.form.get("meal", "").strip()

  return render_template("food.html", food=food, meal=meal)


if __name__ == "__main__":
  app.run(debug=True, port=8000)