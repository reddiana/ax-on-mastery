def print_first_n_chars(text, n=100):
    print(text[:n] + ("..." if len(text) > n else ""))

def print_first_n_lines(text, n=10):
    for line in text.splitlines()[:n]:
        print(line)
