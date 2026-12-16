"""Console entry for inf-vein-swind SDK."""
from __future__ import annotations

import argparse
import json
import sys


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    p = argparse.ArgumentParser(prog="inf-vein-swind", description="inf-vein × s-wind SDK")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("recognize", help="Recognize industry pack from brief")
    r.add_argument("brief")
    r.add_argument("--json", action="store_true")

    s = sub.add_parser("science", help="Science field signals")
    s.add_argument("brief")

    a = sub.add_parser("analyze", help="Recognize + draft IndustryRequest")
    a.add_argument("brief")
    a.add_argument("--customer-id", default="cust-infvein")
    a.add_argument("--case-id", default="case-001")

    i = sub.add_parser("install-fate", help="Register ops into host inf-vein (runtime only)")
    i.add_argument("--swind-bin", default=None)

    args = p.parse_args(argv)
    from .client import Client

    client = Client(swind_bin=getattr(args, "swind_bin", None))
    if args.cmd == "recognize":
        print(json.dumps(client.recognize(args.brief), indent=2, ensure_ascii=False))
        return 0
    if args.cmd == "science":
        print(json.dumps(client.science(args.brief), indent=2, ensure_ascii=False))
        return 0
    if args.cmd == "analyze":
        print(
            json.dumps(
                client.analyze(args.brief, customer_id=args.customer_id, case_id=args.case_id),
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0
    if args.cmd == "install-fate":
        print(json.dumps({"registered": client.install_fate()}, indent=2))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
