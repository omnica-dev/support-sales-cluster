"""CLI: demo | ask | chat | serve | stats | export | seed-demo | reset-demo.

Everything runs offline. Nothing is sent; sends are simulated and labeled.
"""
import argparse
import csv
import io
import json
import os
import sys

from .orchestrator import Cluster
from .server import serve

DEMO_SCRIPT = [
    ("How much is a landing page for my cleaning company this month? Budget under $600.",
     "Demo Visitor", ""),
    ("My site is not working and shows an error — urgent, please help with support.",
     "Demo Visitor", ""),
    ("What is the weather on Mars tomorrow?", "Demo Visitor", ""),
]


def print_run(result):
    print(f"\n=== run #{result['run_id']} route={result['route']} "
          f"turns={result['turns']} token_estimate={result['token_estimate']} "
          f"stopped={result['stopped_reason']} ===")
    for m in result["transcript"]:
        print(f"{m['sender']} -> {m['recipient']} [{m['kind']}]\n  {m['content']}")
    print(f"\nANSWER:\n{result['answer']}")
    print(f"\nticket={result['ticket_id']} lead={result['lead_id']} "
          f"approval={result['approval_id']} sent={result['sent']}")
    print(result["note"])


def main(argv=None):
    parser = argparse.ArgumentParser(prog="support-sales-cluster")
    parser.add_argument("--db", default=os.environ.get(
        "CLUSTER_DB", os.path.join("data", "cluster.db")),
        help="SQLite path (default data/cluster.db)")
    parser.add_argument("--kb", default=None, help="knowledge base JSON path")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo", help="scripted multi-bot run, offline")
    ask = sub.add_parser("ask", help="ask one question")
    ask.add_argument("message")
    ask.add_argument("--name", default="")
    ask.add_argument("--email", default="")
    sub.add_parser("chat", help="interactive chat (Ctrl-C / 'quit' to exit)")
    srv = sub.add_parser("serve", help="watch-it-work local UI")
    srv.add_argument("--port", type=int, default=8765)
    sub.add_parser("stats")
    exp = sub.add_parser("export", help="export leads or tickets")
    exp.add_argument("what", choices=["leads", "tickets"])
    exp.add_argument("--format", choices=["json", "csv"], default="json")
    exp.add_argument("--out", default=None)
    sub.add_parser("seed-demo")
    sub.add_parser("reset-demo")
    ap = sub.add_parser("approvals", help="list / approve / reject / simulate-send")
    ap.add_argument("action", choices=["list", "approve", "reject", "simulate-send"])
    ap.add_argument("id", nargs="?", type=int)

    args = parser.parse_args(argv)
    if args.db != ":memory:":
        os.makedirs(os.path.dirname(os.path.abspath(args.db)), exist_ok=True)
    cluster = Cluster(kb_path=args.kb, db_path=args.db)

    if args.cmd == "demo":
        print("Support & Sales cluster demo — deterministic, offline, no live AI model, nothing sent.")
        for message, name, email in DEMO_SCRIPT:
            print_run(cluster.run(message, name, email))
        print("\nStats:", json.dumps(cluster.store.stats(), indent=2))
        print("Approval queue:", len(cluster.store.approvals()),
              "draft(s) waiting for human approval. Nothing was sent.")
    elif args.cmd == "ask":
        print_run(cluster.run(args.message, args.name, args.email))
    elif args.cmd == "chat":
        print("Chat with the cluster. Type 'quit' to exit. Nothing is sent.")
        while True:
            try:
                message = input("\nyou> ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if message.lower() in ("quit", "exit"):
                break
            if message:
                print_run(cluster.run(message))
    elif args.cmd == "serve":
        serve(cluster, port=args.port)
    elif args.cmd == "stats":
        print(json.dumps(cluster.store.stats(), indent=2))
    elif args.cmd == "export":
        rows = cluster.store.leads() if args.what == "leads" else cluster.store.tickets()
        if args.format == "json":
            text = json.dumps(rows, indent=2)
        else:
            buf = io.StringIO()
            if rows:
                writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
                writer.writeheader()
                writer.writerows(rows)
            text = buf.getvalue()
        if args.out:
            with open(args.out, "w", encoding="utf-8") as fh:
                fh.write(text)
            print(f"Wrote {len(rows)} {args.what} to {args.out}")
        else:
            print(text)
    elif args.cmd == "seed-demo":
        print("Seeded labeled demo data, run", cluster.store.seed_demo())
    elif args.cmd == "reset-demo":
        print("Removed demo rows:", cluster.store.reset_demo())
    elif args.cmd == "approvals":
        if args.action == "list":
            print(json.dumps(cluster.store.approvals(), indent=2))
        elif args.action == "approve":
            cluster.approve_draft(args.id)
            print(f"Draft #{args.id} approved. Still not sent.")
        elif args.action == "reject":
            cluster.reject_draft(args.id)
            print(f"Draft #{args.id} rejected.")
        elif args.action == "simulate-send":
            print(json.dumps(cluster.simulate_send(args.id), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
