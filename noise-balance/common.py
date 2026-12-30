"""Shared settings and helpers. Every number that defines the study is here."""
import hashlib, json, os, re, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LABELS = ["World", "Sports", "Business", "Sci/Tech"]          # AG News label ids 0..3
CONDS = ["F", "B", "C", "D"]
PRIMARY = ["B", "C"]

N_SPLIT = 10                     # blocks 0 to 9: all four sets are trained
N_BLOCKS = 15                    # blocks 10 to 14: only B and C, for the primary comparison
SMOKE_BLOCK = 90                 # extra block, used only to test the pipeline
PER_CLASS = 500                  # training articles per class and block (2,000 per block)
TEST_PER_CLASS = 250             # 1,000 new test articles
NOISE_RATE = 0.40
DESIGN_SEED = 20261230           # article draws
NOISE_SEED = 1000                # + block
SET_SEED = 2000                  # + block
TRAIN_SEED = 100                 # + block, the same for all conditions of a block
NEAR_DUP = 0.30                  # drop a training article if it shares this much with a test article

DATASET = "fancyzhx/ag_news"
DATASET_REV = "eb185aade064a813bc0b7f42de02595523103ca4"
STUDENT = "mlx-community/Qwen2.5-0.5B-Instruct-4bit"
STUDENT_REV = "a5339a4131f135d0fdc6a5c8b5bbed2753bbe0f3"
JUDGE = "mlx-community/Qwen2.5-3B-Instruct-4bit"
JUDGE_REV = "4f83f8f146fdf28b512a06562b671d7af4fab457"

# Same training settings as the first report (its adapter_config.json), without validation.
TRAIN = dict(num_layers=16, batch_size=8, iters=500, learning_rate=1e-4, max_seq_length=512,
             mask_prompt=True, fine_tune_type="lora", optimizer="adam",
             lora_parameters={"rank": 8, "dropout": 0.0, "scale": 20.0})
MAX_NEW_TOKENS = 8
MAX_FAILS = 3                    # a run that crashes this often takes its block out
G4_MIN = 0.10                    # gate G4: least share of articles in C for which the judge does not return the label

PROMPT = (
    "Classify the news article into exactly one category: World, Sports, Business, Sci/Tech.\n"
    "Answer with the category name only.\n\nArticle: {text}"
)


def conds_of(b):
    """The sets that are trained in block b."""
    return PRIMARY if N_SPLIT <= b < N_BLOCKS else CONDS


def parse(output):
    """Label or None, with the same lenient rule as the first report."""
    out = output.strip()
    if out in LABELS:
        return out, True
    low = out.lower()
    for lab in LABELS:
        if low.startswith(lab.lower()) or low.startswith(lab.split("/")[0].lower()):
            return lab, False
    return None, False


def norm(t):
    return re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()


def text_hash(t):
    return hashlib.sha256(norm(t).encode()).hexdigest()


def sha_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def write_atomic(path, text):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8"); os.replace(tmp, path)


def write_json(path, obj):
    write_atomic(path, json.dumps(obj, indent=1, ensure_ascii=False) + "\n")


def write_jsonl(path, rows):
    write_atomic(path, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_jsonl(path):
    return [json.loads(l) for l in open(path, encoding="utf-8")]


def load_ag_news(split):
    """Rows of the original split, in the original order, so a row number is an id."""
    import pyarrow.parquet as pq
    from huggingface_hub import hf_hub_download
    p = hf_hub_download(DATASET, f"data/{split}-00000-of-00001.parquet", repo_type="dataset",
                        revision=DATASET_REV)
    t = pq.read_table(p).to_pydict()
    return t["text"], [LABELS[i] for i in t["label"]]


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")
