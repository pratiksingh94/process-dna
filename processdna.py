#!/usr/bin/env python3

import argparse

from snapper import start_snapshot_collection
from analyser import analyse_snapshots 

def main():
    p = argparse.ArgumentParser(prog="processdna", description="ProcessDNA - Process vector DNA generator and analyzer")
    sub = p.add_subparsers(dest="cmd")

    c_collect = sub.add_parser('collect')
    c_collect.add_argument("--pid", type=int)
    c_collect.add_argument("--name")
    c_collect.add_argument("--interval", type=float, default=1)
    c_collect.add_argument("--output")
    c_collect.add_argument("--duration", type=int, default=0)

    c_analyse = sub.add_parser("analyse")
    c_analyse.add_argument("--input")
    c_analyse.add_argument("--output")
    c_analyse.add_argument("--verbose", action="store_true")

    args = p.parse_args()

    if args.cmd == "collect":
        start_snapshot_collection(pid=args.pid, name=args.name, destination=args.output, interval=args.interval, duration=args.duration)
    elif args.cmd == "analyse":
        analyse_snapshots(input_file=args.input, output_file=args.output, verbose=args.verbose)
    else:
        p.print_help()


if __name__ == "__main__":
    main()
