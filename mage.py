#!/usr/bin/env python3

"""
arch-mage – terminal AI assistant for Arch Linux
uses local ollama, stdin-aware, clipboard support
"""

import argparse
import json
import os
import sys
import subprocess
import urllib.request
import urllib.error
from pathlib import Path

CONFIG_PATH = Path.home() / ".config" / "arch-mage" / "config.json"
DEFAULT_MODEL = "llama3.2:3b"
OLLAMA_URL = "http://127.0.0.1:11434/api/generate"

SYSTEM_PROMPT = (
    "You are an assistant for an Arch Linux user. "
    "Provide concise, correct shell commands and explanations. "
    "Do not add disclaimers or fluff. "
    "If a command is requested, output it in a plain code block."
)

def load_config():
    if not CONFIG_PATH.exists():
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        default = {
            "model": DEFAULT_MODEL,
            "temperature": 0.7,
            "system_prompt": SYSTEM_PROMPT
        }
        with open(CONFIG_PATH, "w") as f:
            json.dump(default, f, indent=2)
        return default
    with open(CONFIG_PATH) as f:
        return json.load(f)

def copy_to_clipboard(text):
    for cmd in [["wl-copy"], ["xclip", "-selection", "clipboard"]]:
        try:
            subprocess.run(cmd, input=text, text=True, check=True, capture_output=True)
            return True
        except (subprocess.SubprocessError, FileNotFoundError):
            continue
    return False

def stream_ollama(prompt, model, system_prompt, temperature, raw):
    payload = {
        "model": model,
        "prompt": prompt,
        "system": system_prompt,
        "temperature": temperature,
        "stream": True
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        OLLAMA_URL,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    full_text = []
    last_command = None
    in_code_block = False
    code_buffer = []
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            for line in resp:
                line = line.decode("utf-8").strip()
                if not line:
                    continue
                try:
                    chunk = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if "response" in chunk:
                    token = chunk["response"]
                    full_text.append(token)
                    if "```" in token:
                        in_code_block = not in_code_block
                        if in_code_block:
                            code_buffer = []
                        else:
                            if code_buffer:
                                last_command = "".join(code_buffer).strip()
                            continue
                    if in_code_block:
                        code_buffer.append(token)
                    if not raw:
                        sys.stdout.write(token)
                        sys.stdout.flush()
                if chunk.get("done", False):
                    break
    except urllib.error.URLError as e:
        print(f"error: ollama not running at {OLLAMA_URL}", file=sys.stderr)
        print(f"       start it with: ollama serve", file=sys.stderr)
        sys.exit(1)
    if last_command is None and code_buffer:
        last_command = "".join(code_buffer).strip()
    return "".join(full_text), last_command

def main():
    config = load_config()
    parser = argparse.ArgumentParser(
        description="arch-mage – terminal AI assistant",
        usage="mage [options] [query...]"
    )
    parser.add_argument("query", nargs="*", help="question or command request")
    parser.add_argument("-m", "--model", default=config.get("model", DEFAULT_MODEL),
                        help="ollama model (default: %s)" % config.get("model", DEFAULT_MODEL))
    parser.add_argument("-t", "--temperature", type=float,
                        default=config.get("temperature", 0.7),
                        help="temperature (0.0–1.0)")
    parser.add_argument("-s", "--system", default=config.get("system_prompt", SYSTEM_PROMPT),
                        help="system prompt override")
    parser.add_argument("-c", "--copy", action="store_true",
                        help="copy the extracted command to clipboard")
    parser.add_argument("-r", "--raw", action="store_true",
                        help="output raw text without formatting (for piping)")
    parser.add_argument("--debug", action="store_true", help="show stack traces")
    args = parser.parse_args()
    if not args.query and not sys.stdin.isatty():
        args.query = [sys.stdin.read().strip()]
    if not args.query:
        print("usage: mage 'how to list USB devices'")
        print("       or:  dmesg | mage")
        sys.exit(1)
    prompt = " ".join(args.query).strip()
    if not args.raw:
        print("─── mage ───")
        print(f"model: {args.model}")
        print("─── response ───")
    try:
        response, command = stream_ollama(
            prompt=prompt,
            model=args.model,
            system_prompt=args.system,
            temperature=args.temperature,
            raw=args.raw
        )
    except Exception as e:
        if args.debug:
            raise
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)
    if not args.raw:
        print("\n─── end ───")
    if args.copy and command:
        if copy_to_clipboard(command):
            if not args.raw:
                print(f"copied: {command[:60]}{'…' if len(command) > 60 else ''}")
        else:
            if not args.raw:
                print("warning: no clipboard tool found (wl-copy or xclip)", file=sys.stderr)

if __name__ == "__main__":
    main()
