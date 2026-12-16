"""Console entry for inf-vein-swind SDK. Every command returns Fate's integrated result."""
from __future__ import annotations

import argparse
import json
import sys


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    p = argparse.ArgumentParser(prog="inf-vein-swind", description="inf-vein x s-wind SDK")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("recognize", help="Recognize industry pack from brief (through Fate)")
    r.add_argument("brief")
    r.add_argument("--json", action="store_true")

    s = sub.add_parser("science", help="Science field signals (through Fate)")
    s.add_argument("brief")

    a = sub.add_parser("analyze", help="Recognize + draft IndustryRequest (through Fate)")
    a.add_argument("brief")
    a.add_argument("--customer-id", default="cust-infvein")
    a.add_argument("--case-id", default="case-001")

    v = sub.add_parser("solve", help="Analyze brief into an IndustryRequest (through Fate)")
    v.add_argument("brief")
    v.add_argument("--customer-id", default="cust-infvein")
    v.add_argument("--case-id", default="case-001")

    i = sub.add_parser("install-fate", help="Register ops into host inf-vein (runtime only)")
    i.add_argument("--swind-bin", default=None)

    args = p.parse_args(argv)
    from .client import Client
    from .fate_adapter import FateExecutionError, FateUnavailableError

    sdk_client = Client(swind_bin=getattr(args, "swind_bin", None))
    try:
        if args.cmd == "recognize":
            out = sdk_client.recognize(args.brief)
        elif args.cmd == "science":
            out = sdk_client.science(args.brief)
        elif args.cmd == "analyze":
            out = sdk_client.analyze(args.brief, customer_id=args.customer_id, case_id=args.case_id)
        elif args.cmd == "solve":
            out = sdk_client.solve(args.brief, customer_id=args.customer_id, case_id=args.case_id)
        elif args.cmd == "install-fate":
            out = {"registered": sdk_client.install_fate()}
        else:
            return 2
    except (FateUnavailableError, FateExecutionError) as exc:
        print(json.dumps({"error": type(exc).__name__, "detail": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 3
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
