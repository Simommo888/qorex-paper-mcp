"""Qorex AI Paper MCP 6.0.0 bridge and CLI."""

__version__ = "2.0.0"


def main() -> None:
    from .server import main as run

    run()


__all__ = ["__version__", "main"]
