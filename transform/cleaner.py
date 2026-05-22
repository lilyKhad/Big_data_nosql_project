import json
import pandas as pd
import os

def clean_papers(input_path, output_path):
    with open(input_path, 'r', encoding='utf-8') as f:
        papers = json.load(f)

    print(f'Cleaning {len(papers)} papers...')

    cleaned = []
    seen_titles = set()

    for p in papers:
        title_key = p['title'].lower().strip()
        if title_key in seen_titles:
            continue
        seen_titles.add(title_key)

        if not p.get('authors'):
            continue

        abstract = p.get('abstract', '').replace('\n', ' ').strip()

        clean = {
            'arxiv_id':            p.get('arxiv_id', ''),
            'semantic_scholar_id': p.get('semantic_scholar_id'),
            'title':               p['title'].strip(),
            'abstract':            abstract,
            'authors':             p.get('authors', []),
            'published':           p.get('published', ''),
            'categories':          p.get('categories', []),
            'url':                 p.get('url', ''),
            'citation_count':      p.get('citation_count', 0),
            'citations':           p.get('citations', []),
            'references':          p.get('references', []),
        }
        cleaned.append(clean)

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(cleaned, f, indent=2, ensure_ascii=False)

    df = pd.DataFrame([{
        'arxiv_id':       c['arxiv_id'],
        'title':          c['title'],
        'authors':        ', '.join(c['authors'][:3]),
        'published':      c['published'],
        'citation_count': c['citation_count'],
        'num_references': len(c['references']),
    } for c in cleaned])

    csv_path = output_path.replace('.json', '.csv')
    df.to_csv(csv_path, index=False, encoding='utf-8')

    print(f'Done! {len(cleaned)} clean papers saved.')
    print(f'  JSON -> {output_path}')
    print(f'  CSV  -> {csv_path}')
    return cleaned

if __name__ == '__main__':
    clean_papers('output/enriched_raw.json', 'output/clean_papers.json')
