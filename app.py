
from flask import Flask, jsonify, render_template, request
from config import Config
from backend import auth, certificates, verification
from backend.database import close_db, init_db


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    app.teardown_appcontext(close_db)

    for module in (auth, certificates, verification):
        app.register_blueprint(module.bp)

    init_db(app)

    @app.context_processor
    def inject_user():
        u = auth.current_user()
        return {
            "user": auth.public_user(u) if u else None,
            "storage_mode": "Amazon S3" if app.config["USE_S3"] else "Local storage"
        }

    @app.after_request
    def headers(resp):

        # Fix JavaScript MIME type
        if request.path.endswith(".js"):
            resp.headers["Content-Type"] = "text/javascript; charset=utf-8"

        # Security headers
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"

        return resp

    @app.errorhandler(413)
    def too_big(_e):
        return jsonify(error="The file is larger than the 10 MB limit."), 413

    @app.errorhandler(404)
    def not_found(_e):
        if request.path.startswith("/api/"):
            return jsonify(error="Endpoint not found."), 404
        return render_template("index.html"), 404

    @app.errorhandler(500)
    def server_error(_e):
        return jsonify(error="Something went wrong on the server."), 500

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/login")
    def login_page():
        return render_template("login.html")

    @app.get("/register")
    def register_page():
        return render_template("register.html")

    @app.get("/verify")
    def verify_page():
        return render_template("verify.html", token="")

    @app.get("/v/<token>")
    def verify_token_page(token):
        return render_template("verify.html", token=token)

    @app.get("/dashboard")
    @auth.page_guard()
    def dashboard_page():
        return render_template("dashboard.html")

    @app.get("/certificates")
    @auth.page_guard("organization", "admin")
    def certificates_page():
        return render_template("certificates.html")

    @app.get("/certificates/new")
    @auth.page_guard("organization", "admin")
    def issue_page():
        return render_template("issue.html")

    @app.get("/history")
    @auth.page_guard()
    def history_page():
        return render_template("history.html")

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
