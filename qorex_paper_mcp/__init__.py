"""Qorex AI Paper MCP bridge and CLI."""

__version__ = "1.1.0"


def main() -> None:
    from .server import main as run

    run()


__all__ = ["__version__", "main"]
