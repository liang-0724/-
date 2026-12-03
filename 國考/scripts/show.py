import json, sys
d = json.load(open(sys.argv[1]))
print('NOTE', d['note'])
for q in d['questions']:
    print(f"{q['n']}|{q['ans']}|p{q['page']}{'[圖]' if q['fig'] else ''}|{q['text']}")
