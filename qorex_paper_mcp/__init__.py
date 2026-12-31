"""Qorex AI Paper MCP 6.0.0 bridge and CLI."""

__version__ = "2.1.0"


def main() -> None:
    from .server import main as run

    run()


__all__ = ["__version__", "main"]
