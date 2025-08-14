from pyscihub import SciHub
from habanero import Crossref
from pathlib import Path
import sys, csv

def get_doi_from_crossref(query_title, query_author):
    """
    Retrieves the DOI of a paper from Crossref using its title and author.
    """
    # Initialize Crossref client
    cr = Crossref()
    result = cr.works(query_title="My Paper Title", query_author="Smith")
    doi = result['message']['items'][0]['DOI']
    return doi

def download_paper(doi: str):
    # point at a reliable mirror and your current folder
    sh = SciHub("https://sci-hub.se", output_path=Path("."))
    sh.download([doi])

    # (Optional) Validate via pdf_paths.csv
    csv_path = Path("pdf_paths.csv")
    if not csv_path.exists():
        sys.exit("❌ No pdf_paths.csv—download likely failed.")
    with csv_path.open() as f:
        for row in csv.DictReader(f):
            if row["query"] == doi:
                if not row["pdf_path"]:
                    sys.exit(f"❌ Download failed for {doi}")
                print(f"✅ Downloaded to {row['pdf_path']}")
                return


if __name__ == "__main__":
    download_paper("10.1002/hep.24434")
