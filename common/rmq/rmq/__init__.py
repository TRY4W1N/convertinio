from rmq.exchange import ROOT_EXCHANGE
from rmq.func import make_broker, make_publisher, setup_queues

__version__ = "0.1.0"

__all__ = ["ROOT_EXCHANGE", "make_broker", "make_publisher", "setup_queues"]
