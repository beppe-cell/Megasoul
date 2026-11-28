#!/usr/bin/env python3
"""Generate or edit MEGASOUL art with Gemini image models (Nano Banana) via generateContent.

Every call bills per image. Each output gets a .json sidecar with prompt, model, references and
date, which feeds the provenance fields of art/asset-manifest.json.

Key: GEMINI_API_KEY env var. In a Claude cloud session the proxy can inject a saved credential
for generativelanguage.googleapis.com instead; then any placeholder value works.

Examples:
  python tools/nanobanana.py --prompt-file art/prompts/player-seed.txt --out art/raw/player-seed.png
  python tools/nanobanana.py --prompt-file art/prompts/player-turnaround.txt \
      --ref art/raw/player-seed.png --out art/raw/player-turnaround.png --aspect 16:9
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import mimetypes
import os
import sys
import urllib.error
import urllib.request

API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
DEFAULT_MODEL = os.environ.get("NANOBANANA_MODEL", "gemini-3.1-flash-image")
STYLE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "art", "prompts", "_style.txt")


def build_prompt(args) -> str:
    text = args.prompt or ""
    if args.prompt_file:
        with open(args.prompt_file, encoding="utf-8") as fh:
            text = fh.read().strip() + ("\n" + text if text else "")
    if not text:
        sys.exit("give --prompt or --prompt-file")
    for pair in args.var:
        k, _, v = pair.partition("=")
        text = text.replace("{" + k + "}", v)
    if "{" in text and "}" in text:
        print("warning: prompt still has {PLACEHOLDERS}; pass --var NAME=value", file=sys.stderr)
    if not args.no_style and os.path.exists(STYLE_FILE):
        with open(STYLE_FILE, encoding="utf-8") as fh:
            text = fh.read().strip() + "\n\n" + text
    return text


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prompt", default="")
    ap.add_argument("--prompt-file")
    ap.add_argument("--var", action="append", default=[], help="NAME=value for {NAME} in the prompt")
    ap.add_argument("--ref", action="append", default=[], help="reference/edit image, repeatable")
    ap.add_argument("--out", required=True, help="output .png; with --n > 1 gets -1, -2 ...")
    ap.add_argument("--n", type=int, default=1, help="number of separate calls (each is billed)")
    ap.add_argument("--aspect", default="1:1", help="1:1, 16:9, 9:16, 4:3, 3:4 ...")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--no-style", action="store_true", help="skip art/prompts/_style.txt")
    ap.add_argument("--dry-run", action="store_true", help="print the request, send nothing")
    args = ap.parse_args()

    prompt = build_prompt(args)
    parts = [{"text": prompt}]
    for ref in args.ref:
        mime = mimetypes.guess_type(ref)[0] or "image/png"
        with open(ref, "rb") as fh:
            parts.append({"inline_data": {"mime_type": mime, "data": base64.b64encode(fh.read()).decode()}})
    body = {
        "contents": [{"parts": parts}],
        "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": args.aspect}},
    }
    if args.dry_run:
        print(f"model: {args.model}\nrefs: {args.ref}\naspect: {args.aspect}\n---\n{prompt}")
        return
    key = os.environ.get("GEMINI_API_KEY", "proxy-injected")
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    for k in range(args.n):
        req = urllib.request.Request(
            API.format(model=args.model), data=json.dumps(body).encode(), method="POST",
            headers={"Content-Type": "application/json", "x-goog-api-key": key})
        try:
            with urllib.request.urlopen(req, timeout=180) as resp:
                data = json.load(resp)
        except urllib.error.HTTPError as err:
            sys.exit(f"HTTP {err.code}: {err.read().decode(errors='replace')[:600]}")
        images = [p["inlineData"] for c in data.get("candidates", [])
                  for p in c.get("content", {}).get("parts", []) if "inlineData" in p]
        if not images:
            reason = [c.get("finishReason") for c in data.get("candidates", [])]
            sys.exit(f"no image returned (finishReason={reason}); rephrase the prompt")
        out = args.out if args.n == 1 else args.out.replace(".png", f"-{k + 1}.png")
        with open(out, "wb") as fh:
            fh.write(base64.b64decode(images[0]["data"]))
        with open(out + ".json", "w", encoding="utf-8") as fh:
            json.dump({"tool": "Gemini API generateContent", "model": args.model, "prompt": prompt,
                       "references": args.ref, "aspect": args.aspect,
                       "created_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                       "kind": "ai-generated"}, fh, indent=2, ensure_ascii=False)
        print(out)


if __name__ == "__main__":
    main()
