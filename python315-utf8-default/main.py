import textlib

# FileNotFoundError from read_text propagates when notes.txt is absent.
textlib.read_text("notes.txt")
