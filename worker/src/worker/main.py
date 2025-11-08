import asyncio

import rmq
import uvloop


async def main() -> None:
    print(rmq.__version__)  # just test for common lib


if __name__ == "__main__":
    uvloop.install()
    asyncio.run(main())
