"""Startet das Backend lokal auf http://localhost:8000."""

import logging

from api.app import create_app

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    create_app().run(host="127.0.0.1", port=8000)
