import time

start = time.perf_counter()
for name in ["ana", "ben", "cy"]:
    time.sleep(0.3)
    print("sent to " + name)
took = time.perf_counter() - start
print("took " + str(took) + " seconds")
