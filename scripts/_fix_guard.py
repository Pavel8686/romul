p = 'scripts/_merge_v3251b.py'
s = open(p, encoding='utf-8').read()
old = 'assert 400 <= len(final_lines) <= 420'
new = 'assert 405 <= len(final_lines) <= 407'
if old in s:
    s = s.replace(old, new)
    open(p, 'w', encoding='utf-8').write(s)
    print('guard fixed')
else:
    print('OLD NOT FOUND')
