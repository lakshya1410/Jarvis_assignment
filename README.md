# Boericke's Materia Medica Web Scraper

This is a Python-based web scraper that extracts data from [Boericke's Homoeopathic Materia Medica](http://homeoint.org/books/boericmm/index.htm).

It crawls through the index pages for all letters (A-Z), retrieves each remedy document, and produces a structured JSON array containing details parsed systematically.

## Requirements
- Python 3.9+

To install the required dependencies, run:
```bash
pip install -r requirements.txt
```

## Running the Scraper
To start the scraping process, run the main script:
```bash
python scraper.py
```

The script is robust and resumable:
- It respects the server by adding a 0.5-second delay between requests.
- Failed URLs, if any occur during network requests, will be logged to `failed_urls.txt`.
- Data is saved aggressively to `boericke_remedies.json`. If you stop the script midway and restart it later, it will resume from where it left off, parsing the file to pick up on URLs that haven't been scraped yet.

## Outputs
- `boericke_remedies.json`: This is the final JSON output comprising an array of all remedy objects.
- `sample_output.json`: A subset containing the first 5 scraped remedies, suitable for quick validation and testing.
- `failed_urls.txt`: Contains references to any remedy pages that couldn't be loaded successfully (will be empty if all runs complete with HTTP 200).

## JSON Schema Details
Each JSON object in the array follows this schema:
- `abbreviation` (String): Normalized abbreviation based on the index.
- `full_name` (String): Full Latin name extracted directly from heading items.
- `common_name` (String | null): Recognized common name if provided on the title line.
- `source_url` (String): Direct URL to the remedy detail page.
- `letter` (String): Section letter.
- `general` (String): Opening content blocks preceding specific sub-sections.
- `sections` (Map/Dict): The body categorized logically by explicit sub-headers, e.g., "Stomach", "Fever".
- `relationships` (String | null): Cross-referenced symptoms and remedy comparisons found at the bottom of standard listings.