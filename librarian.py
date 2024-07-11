#!/usr/bin/env python

import os
import re
import argparse

LIBRARY_LOCATION = "Articles"
RAW_FILES = "html"
PROCESSED = "md"


def delete_scp(designation):
    pattern = fr".*\D{designation}\D.*"

    if designation == "all":

        for obj in os.listdir(f"{LIBRARY_LOCATION}/{RAW_FILES}"):
            os.remove(f"{LIBRARY_LOCATION}/{RAW_FILES}/{obj}")

        for obj in os.listdir(f"{LIBRARY_LOCATION}/{PROCESSED}"):
            os.remove(f"{LIBRARY_LOCATION}/{PROCESSED}/{obj}")

    for obj in os.listdir(f"{LIBRARY_LOCATION}/{RAW_FILES}"):
        if re.fullmatch(pattern, obj):
            print(f"Deleting: {LIBRARY_LOCATION}/{RAW_FILES}/{obj}")
            os.remove(f"{LIBRARY_LOCATION}/{RAW_FILES}/{obj}")

    for obj in os.listdir(f"{LIBRARY_LOCATION}/{PROCESSED}"):
        if re.fullmatch(pattern, obj):
            print(f"Deleting: {LIBRARY_LOCATION}/{PROCESSED}/{obj}")
            os.remove(f"{LIBRARY_LOCATION}/{PROCESSED}/{obj}")


def list_scps():
    for obj in os.listdir(f"{LIBRARY_LOCATION}/{PROCESSED}"):
        name = obj.lower()
        if "scp" in name:
            print(name.split(".")[0].split("|")[0].strip().strip("[").strip("]"))


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        prog="Librarian",
        description="Various tools handling the SCP library",
    )

    parser.add_argument(
        "-d", "--delete", nargs="+",
        help="Delete one or more SCP designations"
    )
    parser.add_argument(
        "-l", "--list", action="store_true",
        help="List all SCP designations"
    )

    args = parser.parse_args()

    if args.delete:
        for d in args.delete:
            delete_scp(d)
    if args.list:
        list_scps()
