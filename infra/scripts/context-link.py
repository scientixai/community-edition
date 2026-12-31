#!/usr/bin/env python3
"""Print the Link header used for compacted reads from Antares Core."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "pipeline" / "lib"))
import corehttp

broker = sys.argv[1] if len(sys.argv) > 1 else corehttp.BROKER_URL
print("Link: " + corehttp.read_link(broker))
