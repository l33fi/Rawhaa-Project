from flask import Flask

app = Flask(__name__)

# Home Route
@app.route("/")
def home():
    return "Rawhaa Web Is Running !"

if __name__ == "__main__": 
    app.run(debug=True)
