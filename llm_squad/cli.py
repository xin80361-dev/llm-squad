"""Command line interface for llm-squad."""
import argparse
import json
import os
import sys
import time

from . import __version__
from .client import ProviderError, balance, chat, squad
from .providers import PROVIDERS


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="llm-squad",
        description="Dispatch tasks to multiple LLM providers from one CLI.",
    )
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="list providers and whether their key is set")

    ask = sub.add_parser("ask", help="send a prompt to one provider")
    ask.add_argument("provider")
    ask.add_argument("prompt")
    ask.add_argument("--model")
    ask.add_argument("--system", default="")
    ask.add_argument("--retries", type=int, default=2,
                     help="extra attempts on rate-limit/server/network errors")

    sq = sub.add_parser("squad", help="ask several providers the same prompt, in parallel")
    sq.add_argument("prompt")
    sq.add_argument("--providers", default="gemini,deepseek",
                    help="comma-separated provider names")
    sq.add_argument("--system", default="")
    sq.add_argument("--retries", type=int, default=2,
                    help="extra attempts on rate-limit/server/network errors")
    sq.add_argument("--serial", action="store_true",
                    help="ask providers one by one instead of in parallel")

    bal = sub.add_parser("balance", help="check balance where supported")
    bal.add_argument("provider")

    args = parser.parse_args(argv)
    try:
        if args.cmd == "list":
            for name, p in sorted(PROVIDERS.items()):
                state = "key set" if os.environ.get(p.env_key) else "no key"
                print(f"{name:<10} {p.default_model:<22} {state}  ({p.env_key})")
        elif args.cmd == "ask":
            print(chat(args.provider, args.prompt, model=args.model,
                       system=args.system, retries=args.retries))
        elif args.cmd == "squad":
            names = [n.strip() for n in args.providers.split(",") if n.strip()]
            start = time.monotonic()
            results = squad(names, args.prompt, system=args.system,
                            retries=args.retries, parallel=not args.serial)
            for name, text, elapsed in results:
                print(f"=== {name} ({elapsed:.1f}s) ===")
                print(text)
                print()
            print(f"--- {len(results)} providers in {time.monotonic() - start:.1f}s ---")
        elif args.cmd == "balance":
            print(json.dumps(balance(args.provider), ensure_ascii=False, indent=2))
    except (ProviderError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
