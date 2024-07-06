import os
import re
import sys

LIBRARY_LOCATION = "Articles"
RAW_FILES = "html"
PROCESSED = "md"


def delete_scp(designation):
    pattern = fr"(?<!\d){designation}(?!\d)"

    for obj in os.listdir(f"{LIBRARY_LOCATION}/{RAW_FILES}"):
        if re.search(pattern, obj):
            print(f"Deleting: {LIBRARY_LOCATION}/{RAW_FILES}/{obj}")
            os.remove(f"{LIBRARY_LOCATION}/{RAW_FILES}/{obj}")

    for obj in os.listdir(f"{LIBRARY_LOCATION}/{PROCESSED}"):
        if re.search(pattern, obj):
            print(f"Deleting: {LIBRARY_LOCATION}/{PROCESSED}/{obj}")
            os.remove(f"{LIBRARY_LOCATION}/{PROCESSED}/{obj}")


if __name__ == "__main__":
    for des in sys.argv[1:]:
        delete_scp(des)
