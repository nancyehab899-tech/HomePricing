import runpy
import sys

from app.notebook_runtime import install


def main():
    commands = {"activate", "audit_model", "monitoring", "report"}
    if len(sys.argv) < 2 or sys.argv[1] not in commands:
        raise SystemExit("Usage: python -m app {activate,audit_model,monitoring,report}")
    command = sys.argv.pop(1)
    install()
    runpy.run_module("src." + command, run_name="__main__", alter_sys=True)


if __name__ == "__main__":
    main()
