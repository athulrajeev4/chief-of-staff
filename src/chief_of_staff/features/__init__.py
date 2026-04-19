"""Feature plugins — each sub-package registers its own CLI commands.

Feature modules are loaded dynamically by cli.py based on config feature flags.
Every feature package must export a ``register_commands(subparsers, config)``
function that adds its CLI subcommands to the argparse subparsers.
"""
