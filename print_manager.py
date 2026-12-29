"""Klipper entrypoint. Keep the existing [print_manager] section."""
if __package__:
    from .kpm.manager import PrintManager
else:
    from kpm.manager import PrintManager


def load_config(config):
    return PrintManager(config)
