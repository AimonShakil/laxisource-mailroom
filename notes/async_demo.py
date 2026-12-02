import asyncio
import time


async def send(name: str, wait: float) -> str:
    await asyncio.sleep(wait)
    print("finished " + name)
    return "sent to " + name


async def main() -> None:
    start = time.perf_counter()
    results = await asyncio.gather(send("ana", 0.5), send("ben", 0.1), send("cy", 0.3))
    print(results)
    print("took " + str(time.perf_counter() - start) + " seconds")


asyncio.run(main())
