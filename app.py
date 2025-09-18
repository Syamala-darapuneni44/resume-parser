from flask import Flask, render_template, request
import os
from utils.parser import parse_resume

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = "uploads"
ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route("/", methods=["GET", "POST"])
def index():
    extracted_data = None
    if request.method == "POST":
        if "resume" not in request.files:
            return "No file uploaded"
        file = request.files["resume"]
        if file.filename == "":
            return "No selected file"
        if not allowed_file(file.filename):
            return "File type not allowed. Please upload PDF/DOCX/TXT."

        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
        file.save(filepath)

        extracted_data = parse_resume(filepath)

    return render_template("index.html", extracted_data=extracted_data)

if __name__ == "__main__":
    app.run(debug=True)
