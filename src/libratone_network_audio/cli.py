from __future__ import annotations

import argparse
import logging
import tomllib
from pathlib import Path

from .server import run_server


def main() -> None:
    parser = argparse.ArgumentParser(description="Libratone Network Audio prototype")
    parser.add_argument("--config", type=Path, default=Path("config.example.toml"))
    args = parser.parse_args()

    with args.config.open("rb") as stream:
        config = tomllib.load(stream)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    server = config.get("server", {})
    run_server(server.get("host", "127.0.0.1"), int(server.get("port", 8765)))


if __name__ == "__main__":
    main()
