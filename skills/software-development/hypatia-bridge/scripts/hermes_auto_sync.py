#!/usr/bin/env python3
from pathlib import Path
import runpy

runpy.run_path(str(Path('~/Downloads/hermes-hacks/hermes-hypatia-bridge/hermes_auto_sync.py').expanduser()), run_name='__main__')
