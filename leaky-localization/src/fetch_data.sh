#!/bin/sh
# Both public datasets at a fixed revision and the embedding weights. Public files, no login.
cd "$(dirname "$0")/.." && mkdir -p data/raw models/qwen3-embedding-0.6b || exit 1
[ -f data/raw/verified.parquet ] || curl -sfL -o data/raw/verified.parquet https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified/resolve/c104f840cc67f8b6eec6f759ebc8b2693d585d4a/data/test-00000-of-00001.parquet
[ -f data/raw/locbench.parquet ] || curl -sfL -o data/raw/locbench.parquet https://huggingface.co/datasets/czlll/Loc-Bench_V1/resolve/c44cf3b74e07ca642cec841b471a9939907c12a7/data/test-00000-of-00001.parquet
for f in config.json tokenizer.json tokenizer_config.json README.md model.safetensors; do
  [ -f models/qwen3-embedding-0.6b/$f ] || curl -sfL -o models/qwen3-embedding-0.6b/$f https://huggingface.co/Qwen/Qwen3-Embedding-0.6B/resolve/97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3/$f
done
shasum -a 256 data/raw/verified.parquet data/raw/locbench.parquet models/qwen3-embedding-0.6b/model.safetensors
