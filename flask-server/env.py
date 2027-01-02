"""Reads the settings from the file .env in this folder, see .env.example. It is read again for every use, so a change needs no restart."""
import os

ENV_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")


def read_env():
    """Returns the KEY=value lines of the file .env."""
    values = {}
    if os.path.exists(ENV_FILE):
        with open(ENV_FILE, encoding="utf-8") as f:
            for line in f:
                key, separator, value = line.strip().partition("=")
                if separator and not key.startswith("#"):
                    value = value.strip()
                    if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
                        value = value[1:-1]
                    values[key.strip()] = value
    return values
