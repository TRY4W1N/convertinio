from faststream.rabbit import ExchangeType, RabbitExchange

ROOT_EXCHANGE = RabbitExchange(
    name="convertinio",
    type=ExchangeType.TOPIC,
    durable=True,
    auto_delete=False,
)
