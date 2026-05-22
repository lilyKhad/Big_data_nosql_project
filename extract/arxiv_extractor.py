import arxiv
import json
import os
import time
from tqdm import tqdm

def fetch_arxiv_papers(query, max_results=50):
    print(f"\n Fetching papers from arXiv: '{query}'")

    client = arxiv.Client(
        page_size=5,          # very small pages = less chance of 429
        delay_seconds=5,      # 5 seconds between pages
        num_retries=10        # retry many times
    )

    search = arxiv.Search(
        query=query,
        max_results=max_results,
        sort_by=arxiv.SortCriterion.Relevance
    )

    papers = []
    save_path = "output/arxiv_raw.json"
    os.makedirs("output", exist_ok=True)

    # Load already-saved papers if we crashed before (resume support)
    if os.path.exists(save_path):
        with open(save_path, "r", encoding="utf-8") as f:
            papers = json.load(f)
        print(f" Resuming from {len(papers)} already saved papers...")
        
        if len(papers) >= max_results:
            print(f" Target of {max_results} papers already reached. Skipping fetch.")
            return papers[:max_results]

    already_seen = {p["arxiv_id"] for p in papers}

    pbar = tqdm(total=max_results, initial=len(papers))

    for result in client.results(search):
        arxiv_id = result.entry_id.split("/")[-1]

        if arxiv_id in already_seen:
            continue  # skip duplicates when resuming

        paper = {
            "arxiv_id":   arxiv_id,
            "title":      result.title.strip(),
            "abstract":   result.summary.strip().replace("\n", " "),
            "authors":    [a.name for a in result.authors],
            "published":  str(result.published.date()),
            "categories": result.categories,
            "url":        result.entry_id
        }
        papers.append(paper)
        already_seen.add(arxiv_id)

        # Save after EVERY paper so we never lose progress
        with open(save_path, "w", encoding="utf-8") as f:
            json.dump(papers, f, indent=2, ensure_ascii=False)

        pbar.update(1)
        time.sleep(1)  # 1 second between each paper

        if len(papers) >= max_results:
            break

    pbar.close()
    print(f"\n Done! {len(papers)} papers saved to {save_path}")
    return papers

if __name__ == "__main__":
    fetch_arxiv_papers("graph neural networks", max_results=50)