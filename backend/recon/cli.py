"""Command line: `recon mcp | ui | validate | ask | reply`."""

from __future__ import annotations

import argparse
import sys

from . import config


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="recon")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("validate", help="check Northwind's policy files for errors and conflicts")
    sub.add_parser("mcp", help="run the MCP server on stdio")
    ui = sub.add_parser("ui", aliases=["api"], help="serve the activity log and connect guide (and the HTTP API)")
    ui.add_argument("--port", type=int, default=8790)
    ui.add_argument("--no-browser", action="store_true", help="don't open the browser")
    ask = sub.add_parser("ask", help="run recon_consult from the terminal")
    ask.add_argument("question")
    ask.add_argument("--user", default="unknown")
    ask.add_argument("--context", default="")
    ask.add_argument("--project", default="", help="add this project's rules (default: $RECON_PROJECT)")
    rep = sub.add_parser("reply", help="run recon_reply from the terminal")
    rep.add_argument("check_id")
    rep.add_argument("answers")
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    if args.command == "validate":
        from .policy import load_policies
        store = load_policies(config.policy_dir())
        issues = store.validate(config.now().date())
        for issue in issues:
            print(f"{issue.level.upper():8} {issue.code:30} {issue.message}")
        errors = [i for i in issues if i.level == "error"]
        company = [r for r in store.all_rules() if r.scope == "company"]
        print(f"{len(company)} company rules, {len(store.all_rules()) - len(company)} project rules "
              f"({', '.join(store.projects) or 'no projects'}), {len(store.pages)} files: "
              f"{len(errors)} errors, {len(issues) - len(errors)} warnings.")
        return 1 if errors else 0
    if args.command == "mcp":
        from .mcp_server import main as run_mcp
        run_mcp()
        return 0
    if args.command in ("ui", "api"):
        import threading
        import webbrowser

        import uvicorn
        from .api import create_app
        url = f"http://127.0.0.1:{args.port}"
        print(f"Recon UI at {url} (check log: {config.db_path()})")
        if not args.no_browser:
            threading.Timer(1.5, webbrowser.open, args=(url,)).start()
        uvicorn.run(create_app(), host="127.0.0.1", port=args.port)
        return 0
    from .pipeline import Recon
    recon = Recon.from_env()
    if args.command == "ask":
        print(recon.consult(args.question, user=args.user, context=args.context, project=args.project)["message"])
    else:
        print(recon.follow_up(args.check_id, args.answers)["message"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
