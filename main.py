#!/usr/bin/env python3
"""
main.py — Entry point for the Leave Request CLI.
Keeps this file thin: init DB, build parser, dispatch command.
"""

import sys
from src.db.schema import init_db
from src.cli.parser import build_parser


def main() -> None:
    init_db()                       # Idempotent — creates tables if not exist
    parser = build_parser()
    args   = parser.parse_args()
    args.func(args)                 # Dispatch to the matching command handler


if __name__ == "__main__":
    main()
