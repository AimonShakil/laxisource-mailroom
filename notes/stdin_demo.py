import sys

text = sys.stdin.read()
print("got " + str(len(text)) + " characters: " + text.strip())
print("this line goes somewhere else", file=sys.stderr)
