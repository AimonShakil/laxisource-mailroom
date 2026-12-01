import sys

rejected = 2

print("checking...")
if rejected > 0:
    print("some rows were rejected")
    sys.exit(1)
print("all rows accepted")
