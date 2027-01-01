
import json, os, re, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
PROMPT = ("Tu es un médiateur bienveillant. Identifie l'émotion et le besoin derrière la colère, "
 "réécris le message sans insulte, à la première personne, honnête et respectueux, dans la MÊME langue que le message. "
 "Réponds en JSON: {\"emotion\":..., \"doux\":..., \"neutre\":..., \"ferme\":...}")
def llm(text):
    key = os.getenv("LLM_API_KEY")
    if not key: return None
    url = os.getenv("LLM_URL", "https://api.openai.com/v1/chat/completions")
    body = {"model": os.getenv("LLM_MODEL", "gpt-4o-mini"), "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": PROMPT}, {"role": "user", "content": text}]}
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", "Authorization": "Bearer " + key})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(json.loads(r.read())["choices"][0]["message"]["content"])
INSULTS = r"\b(nul(le)?|idiot(e)?|con(ne)?|imbécile|stupide|débile|crétin(e)?)\b"
def fallback(text):
    t = text.strip()
    if re.search(r"jamais.*(écout|ecout)", t, re.I):
        core = "Je me sens ignoré(e) quand je parle. J'aimerais que tu m'accordes plus d'attention."
    elif re.search(INSULTS, t, re.I) or "!" in t:
        core = "Je suis en colère et blessé(e) en ce moment. J'ai besoin qu'on en parle calmement."
    else:
        core = t
    return {"emotion": "colère / besoin d'être entendu(e)", "doux": core + " Merci de me comprendre.", "neutre": core, "ferme": core + " C'est important pour moi."}
def transform(text):
    try:
        r = llm(text)
        if r: return r
    except Exception: pass
    return fallback(text)

import mimetypes
STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        p = self.path.split("?")[0]; p = "/index.html" if p == "/" else p
        f = os.path.normpath(os.path.join(STATIC, p.lstrip("/")))
        if not f.startswith(STATIC) or not os.path.isfile(f):
            self.send_response(404); self.end_headers(); return
        self.send_response(200); self.send_header("Content-Type", mimetypes.guess_type(f)[0] or "text/plain"); self.end_headers()
        self.wfile.write(open(f, "rb").read())
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0)); text = json.loads(self.rfile.read(n)).get("text", "")[:2000]
        out = json.dumps(transform(text), ensure_ascii=False).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(out)
    def log_message(self, *a): pass
if __name__ == "__main__":
    HTTPServer(("0.0.0.0", int(os.getenv("PORT", 8000))), H).serve_forever()
