from flask import Flask, render_template, request, jsonify
import requests

app = Flask(__name__)

PROVIDERS = {
    "openai": {
        "url": "https://api.openai.com/v1/models",
        "headers": lambda k: {"Authorization": f"Bearer {k}"},
        "params": None,
    },
    "anthropic": {
        "url": "https://api.anthropic.com/v1/models",
        "headers": lambda k: {"x-api-key": k, "anthropic-version": "2023-06-01"},
        "params": None,
    },
    "gemini": {
        "url": "https://generativelanguage.googleapis.com/v1beta/models",
        "headers": lambda k: {},
        "params": lambda k: {"key": k},
    },
    "groq": {
        "url": "https://api.groq.com/openai/v1/models",
        "headers": lambda k: {"Authorization": f"Bearer {k}"},
        "params": None,
    },
}


def detect_provider(key):
    if key.startswith("sk-ant-"):
        return "anthropic"
    if key.startswith("gsk_"):
        return "groq"
    if key.startswith("AIza"):
        return "gemini"
    if key.startswith("sk-"):
        return "openai"
    return None


def extract_error(resp):
    try:
        body = resp.json()
    except ValueError:
        return resp.text[:300] or resp.reason

    err = body.get("error")
    if isinstance(err, dict):
        return err.get("message") or str(err)
    if isinstance(err, str):
        return err
    return str(body)[:300]


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/test", methods=["POST"])
def test_key():
    data = request.get_json(silent=True) or {}
    key = (data.get("key") or "").strip()
    provider = (data.get("provider") or "auto").strip()

    if not key:
        return jsonify({"valid": False, "error": "Chave vazia"}), 400

    if provider == "auto":
        detected = detect_provider(key)
        if not detected:
            return jsonify({"valid": False, "error": "Formato de chave não reconhecido"})
        provider = detected

    if provider not in PROVIDERS:
        return jsonify({"valid": False, "error": f"Provedor inválido: {provider}"}), 400

    cfg = PROVIDERS[provider]
    try:
        resp = requests.get(
            cfg["url"],
            headers=cfg["headers"](key),
            params=cfg["params"](key) if cfg["params"] else None,
            timeout=10,
        )
    except requests.RequestException as e:
        return jsonify({"valid": False, "provider": provider, "error": f"Erro de rede: {e}"})

    if resp.ok:
        return jsonify({"valid": True, "provider": provider})

    return jsonify({
        "valid": False,
        "provider": provider,
        "error": f"HTTP {resp.status_code}: {extract_error(resp)}",
    })


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
