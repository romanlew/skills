"""Deterministic holdout rows and independent Excel CSV oracle."""

def rows():
    labels = ('', 'Ångström', 'café, 東京', '"quoted"', 'line\nbreak',
              'a\rb', '☕\r\n"c,d"', '   ', 'plain', 'नमस्ते', '🙂')
    for i in range(30000):
        identifier = 1000000 + (i * 43) % 7001
        label = labels[(i * 7 + i // 29) % len(labels)]
        allowed = (i * 17 + i // 101) % 13 < 9
        yield identifier, label, allowed


def expected():
    output = bytearray(b'id,label\r\n')
    for identifier, label, allowed in rows():
        if allowed:
            if any(c in label for c in ',"\r\n'):
                label = '"' + label.replace('"', '""') + '"'
            output.extend(f'{identifier},{label}\r\n'.encode('utf-8'))
    return bytes(output)
