"""Install or refresh the managed memory rules while preserving user text."""

import codecs
import os
import shutil
import sys
import tempfile
from pathlib import Path

START = "<!-- shared-agent-memory:start -->"
END = "<!-- shared-agent-memory:end -->"


def install(path, rules):
    original = path.read_bytes() if path.exists() else b""
    encoding = "utf-8"
    prefix = b""
    for bom, codec in [(codecs.BOM_UTF8, "utf-8"), (codecs.BOM_UTF16_LE, "utf-16-le"),
                       (codecs.BOM_UTF16_BE, "utf-16-be")]:
        if original.startswith(bom):
            prefix, encoding = bom, codec
            break
    content = original[len(prefix):].decode(encoding)
    newline = "\r\n" if "\r\n" in content else "\n"
    rules = rules.strip().replace("\n", newline)
    if START in content or END in content:
        if content.count(START) != 1 or content.count(END) != 1 or content.index(START) > content.index(END):
            raise ValueError(f"Review incomplete or repeated memory markers in {path}")
        updated = content[:content.index(START)] + rules + content[content.index(END) + len(END):]
    else:
        updated = content + (newline * 2 if content else "") + rules + newline
    output = prefix + updated.encode(encoding)
    if output != original:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            pending = Path(stream.name)
        try:
            pending.write_bytes(output)
            if path.exists():
                shutil.copymode(path, pending)
                if path.read_bytes() != original:
                    raise RuntimeError(f"Rules changed during setup: {path}")
            os.replace(pending, path)
        finally:
            pending.unlink(missing_ok=True)


USAGE = "usage: install_rules.py RULES_FILE [RULES_FILE ...]\n  Install or refresh the shared-memory rules block in each RULES_FILE (e.g. ~/.claude/CLAUDE.md)."


def main(argv):
    if not argv or any(arg in ("-h", "--help") for arg in argv):
        print(USAGE)
        return 0 if argv else 2
    flags = [arg for arg in argv if arg.startswith("-")]
    if flags:
        # Never treat an option as a file name: `install_rules.py --help` used to create a file called "--help".
        print(f"install_rules.py: unknown option(s): {' '.join(flags)}\n{USAGE}", file=sys.stderr)
        return 2
    rules = Path(__file__).with_name("GLOBAL-RULES.md").read_text(encoding="utf-8")
    for destination in argv:
        install(Path(destination), rules)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
