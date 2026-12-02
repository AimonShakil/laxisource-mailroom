import asyncio
import time

counts = {"now": 0, "most": 0}  # how many are running now, and the most at once


async def send(gate: asyncio.Semaphore, name: str) -> str:
    async with gate:
        counts["now"] += 1
        if counts["now"] > counts["most"]:
            counts["most"] = counts["now"]
        await asyncio.sleep(0.3)
        counts["now"] -= 1
    return "sent to " + name


async def main() -> None:
    gate = asyncio.Semaphore(2)
    start = time.perf_counter()
    results = await asyncio.gather(
        send(gate, "ana"),
        send(gate, "ben"),
        send(gate, "cy"),
        send(gate, "dee"),
        send(gate, "eli"),
        send(gate, "fay"),
    )
    print(results)
    print("most at once: " + str(counts["most"]))
    print("took " + str(time.perf_counter() - start) + " seconds")


asyncio.run(main())
