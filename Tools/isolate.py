from pathlib import Path
import sys
source, target = map(Path, sys.argv[1:])
binary = source.read_bytes()
identity = b'DoraSSR\x00IppClub\x00'
if binary.count(identity) != 1:
    raise SystemExit('Unsupported Dora runtime: application identity is ambiguous.')
target.write_bytes(binary.replace(identity, b'DoraH2D\x00IppClub\x00'))

