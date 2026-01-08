"""
Minimal ConvLSTM stub.

The real ConvLSTM model is out of scope for this prompt; this module only
provides a placeholder training function so the CLI and server can import it.
"""

import logging


def train_convlstm_stub() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    )
    logging.getLogger(__name__).info(
        "ConvLSTM stub training called. No model is actually trained."
    )


