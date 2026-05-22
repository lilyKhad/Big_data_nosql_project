import json
with open('output/clean_papers.json') as f:
    data = json.load(f)
print('Total papers:', len(data))
print('First paper:', data[0]['title'])
print('Authors:', data[0]['authors'][:3])
print('Citations found:', sum(1 for p in data if p['citation_count'] > 0))
print('With references:', sum(1 for p in data if len(p['references']) > 0))
