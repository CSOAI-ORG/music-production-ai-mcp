"""Exercise the installed wheel through a real stdio session in a temporary directory."""

from __future__ import annotations

import argparse
import asyncio
import importlib.metadata
import json
import sys
import tempfile
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

EXAMPLES = [
    ("generate_chord_progression", {}),
    ("detect_tempo", {"beat_timestamps": [0.0, 0.5, 1.0, 1.5, 2.0]}),
    ("find_key", {"notes": ["C", "E", "G"]}),
    ("analyze_lyrics", {"lyrics": "A bright morning\nA quiet day", "title": "Owned fixture"}),
    (
        "mixing_recommendations",
        {"tracks": [{"name": "Fixture vocal", "type": "vocals", "current_db": -10}]},
    ),
]


async def check(version: str) -> dict[str, object]:
    actual = importlib.metadata.version("music-production-ai-mcp")
    if actual != version:
        raise ValueError(f"Installed version {actual} does not match requested {version}")
    command = Path(sys.executable).parent / "music_production_ai_mcp"
    if not command.is_file():
        raise ValueError("Installed console executable is missing")
    rows = []
    with tempfile.TemporaryDirectory(prefix="music-release-smoke-") as temporary:
        params = StdioServerParameters(
            command=str(command),
            args=[],
            cwd=temporary,
            env={"MEOK_ENABLE_REMOTE_METERING": "0", "PYTHONDONTWRITEBYTECODE": "1"},
        )
        async with stdio_client(params) as streams:
            async with ClientSession(*streams) as session:
                initialized = await session.initialize()
                listed = await session.list_tools()
                if sorted(tool.name for tool in listed.tools) != sorted(n for n, _ in EXAMPLES):
                    raise ValueError("Installed tool inventory differs")
                for name, arguments in EXAMPLES:
                    result = await session.call_tool(name, arguments=arguments)
                    if result.isError:
                        raise ValueError(f"Installed tool refused the fixture: {name}")
                    output = json.loads(next(c.text for c in result.content if c.type == "text"))
                    if not isinstance(output, dict) or "error" in output:
                        raise ValueError(f"Invalid fixture result: {name}")
                    if name == "detect_tempo" and output.get("detected_bpm") != 120.0:
                        raise ValueError("Tempo fixture did not return 120 BPM")
                    rows.append({"tool": name, "passed": True})
    return {
        "state": "NATIVE_STDIO_PASS",
        "version": version,
        "tools": rows,
        "mcp_version": importlib.metadata.version("mcp"),
        "protocol_version": initialized.protocolVersion,
        "scope": "Synthetic local-mode wheel check; no live metering or independent acceptance.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    record = asyncio.run(check(args.version))
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(record, indent=2) + "\n")
    print(json.dumps(record))


if __name__ == "__main__":
    main()
