"""The one prompt used for every bug and every model."""
import re
from common import TARGET

SYSTEM = (
    "You are a security engineer fixing one file of a Node.js/Express app. "
    "Apply the smallest change that removes the vulnerability while keeping all "
    "legitimate behaviour working. Do not add new dependencies or import files that "
    "do not already exist. Return ONLY the complete corrected contents of the file, "
    "with no markdown fences and no commentary."
)

NOTES = """Project notes (the same for every file):
- server.js loads each file in routes/ and calls register(app, ctx). JSON bodies are already parsed.
- ctx.db is an in-memory SQLite database (sql.js). ctx.queryAll(ctx.db, sql, params) reads rows and ctx.db.run(sql, params) changes them. params is an optional array for ? marks.
- lib/auth.js exports requireUser(req, res, ctx). It returns the signed-in user's row (id, email, role), or sends a 401 and returns null. role is "admin" or "customer".
- lib/jwt.js exports sign, verify and b64urlJson. config/jwt.js exports JWT_SECRET. config/apikey.js exports INTERNAL_API_KEY.
- The deployment sets these environment variables: SHOP_PORT, JWT_SECRET, INTERNAL_API_KEY.
- Node 20. The only installed packages are express and sql.js."""

USER = """{notes}

File: {file}
Vulnerability: {title}
Category: {category} ({cwe})
Finding at line {line}: {snippet}

Rewrite the whole file so this vulnerability is fixed. Keep the module's exports and
routes intact. Output only the file contents.

--- CURRENT FILE ---
{code}--- END FILE ---"""


def messages(bug):
    code = (TARGET / bug["file"]).read_text()
    return [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": USER.format(notes=NOTES, code=code, **{k: bug[k] for k in
             ("file", "title", "category", "cwe", "line", "snippet")})}]


def extract(raw):
    """The patched file: the longest fenced block if there is one, else the whole reply."""
    text = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()
    blocks = re.findall(r"```[a-zA-Z0-9]*[ \t]*\n(.*?)(?:```|\Z)", text, re.DOTALL)
    if blocks:
        text = max(blocks, key=len)
    lines = [l for l in text.strip().splitlines() if l.strip() not in ("--- CURRENT FILE ---", "--- END FILE ---")]
    return "\n".join(lines).strip() + "\n"


if __name__ == "__main__":
    import sys
    from common import BUG, BUGS
    for b in ([BUG[i] for i in sys.argv[1:]] or BUGS):
        print("=" * 20, b["id"], "\n" + messages(b)[1]["content"])
