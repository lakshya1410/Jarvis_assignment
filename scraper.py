import os
import re
import json
import time
import string
import requests
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from typing import List, Dict, Optional

BASE_URL = "http://homeoint.org/books/boericmm/"
OUTPUT_FILE = "boericke_remedies.json"
FAILED_LOG = "failed_urls.txt"
DELAY = 0.5  # seconds between requests

def clean_text(text: str) -> str:
    """Strip HTML, clean whitespace, and fix punctuation spacing."""
    if not text:
        return ""
    text = re.sub(r'\s+', ' ', text).strip()
    text = re.sub(r'\s+([.,;:?!])', r'\1', text)
    text = re.sub(r'\(\s+', '(', text)
    text = re.sub(r'\s+\)', ')', text)
    return text

def fetch_letter_index(letter: str) -> str:
    """Fetch the index page for a given letter."""
    url = f"{BASE_URL}{letter}.htm"
    print(f"Fetching index for {letter.upper()}...")
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        response.encoding = response.apparent_encoding
        return response.text
    except Exception as e:
        print(f"Error fetching index {url}: {e}")
        return ""

def parse_remedy_links(html: str, letter: str) -> List[Dict[str, str]]:
    """Parse the letter index page to extract remedy abbreviations and source URLs."""
    soup = BeautifulSoup(html, 'html.parser')
    links = []
    
    for a in soup.find_all('a'):
        href = a.get('href', '')
        # Valid links are like 'a/abies-c.htm'
        if href and href.startswith(f"{letter.lower()}/") and href.endswith('.htm'):
            abbreviation = a.text.strip().upper()
            if abbreviation:
                url = urljoin(BASE_URL, href)
                links.append({"abbreviation": abbreviation, "url": url})
                
    # Deduplicate links mapping
    unique_links = []
    seen_urls = set()
    for item in links:
        if item["url"] not in seen_urls:
            seen_urls.add(item["url"])
            unique_links.append(item)
            
    return unique_links

def scrape_remedy_page(url: str, abbreviation: str, letter: str) -> Optional[Dict]:
    """Fetch a remedy page and extract structured data."""
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        response.encoding = response.apparent_encoding
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        full_name_font = soup.find('font', {'color': '#800000', 'size': '5'})
        full_name = clean_text(full_name_font.text) if full_name_font else ""
        
        common_name = ""
        if full_name_font and full_name_font.parent and full_name_font.parent.name == 'b':
            parent_text = clean_text(full_name_font.parent.text)
            if parent_text.startswith(full_name):
                possible_common = parent_text[len(full_name):].strip()
                if possible_common:
                    common_name = possible_common
                    
        raw_text = clean_text(soup.get_text(separator=' '))
        copy_idx = raw_text.find("Copyright ©")
        if copy_idx != -1:
            raw_text = raw_text[:copy_idx]
            
        start_idx = -1
        if common_name and common_name in raw_text:
            start_idx = raw_text.find(common_name) + len(common_name)
        elif full_name in raw_text:
            start_idx = raw_text.find(full_name) + len(full_name)
            
        content_text = raw_text[start_idx:].strip() if start_idx != -1 else raw_text
        
        b_tags = soup.find_all('b')
        sections_found = []
        for b in b_tags:
            bt = clean_text(b.text)
            if bt.endswith('.--') or bt.endswith('--'):
                sections_found.append(bt)
                
        data = {
            "abbreviation": abbreviation,
            "full_name": full_name or abbreviation,
            "common_name": common_name if common_name else None,
            "source_url": url,
            "letter": letter.upper(),
            "general": "",
            "sections": {},
            "relationships": None
        }

        indices = []
        for s in sections_found:
            idx = content_text.find(s)
            if idx != -1:
                indices.append((idx, s))
                
        # To avoid substring matching issues (e.g. "Head" matched within a word), 
        # but `.find()` finds the first match.
        indices.sort()
        
        # Remove nested headers overlapping
        valid_indices = []
        last_idx = -1
        for idx, s in indices:
            if idx >= last_idx:
                valid_indices.append((idx, s))
                last_idx = idx + len(s)
        indices = valid_indices

        if indices:
            data["general"] = content_text[:indices[0][0]].strip()
            for i in range(len(indices)):
                start = indices[i][0] + len(indices[i][1])
                end = len(content_text)
                if i + 1 < len(indices):
                    end = indices[i+1][0]
                
                section_name = indices[i][1].replace('.--', '').replace('--', '').strip()
                section_content = content_text[start:end].strip()
                
                if section_name.lower().startswith('relationship'):
                    data['relationships'] = section_content
                else:
                    data['sections'][section_name] = section_content
        else:
            data["general"] = content_text.strip()
            
        return data

    except Exception as e:
        print(f"Error scraping {url}: {e}")
        log_failed_url(url)
        return None

def log_failed_url(url: str):
    """Log failed URLs to a text file."""
    with open(FAILED_LOG, 'a', encoding='utf-8') as f:
        f.write(url + '\n')

def save_output(data: List[Dict], filename: str):
    """Save combined outputs to JSON."""
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def load_existing(filename: str) -> List[Dict]:
    """Load already scraped data to support resuming."""
    if os.path.exists(filename):
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            pass
    return []

def main():
    existing_data = load_existing(OUTPUT_FILE)
    scraped_urls = {item['source_url'] for item in existing_data}
    all_remedies = existing_data[:]
    
    letters = string.ascii_lowercase
    for letter in letters:
        html = fetch_letter_index(letter)
        if not html:
            time.sleep(DELAY)
            continue
            
        remedy_links = parse_remedy_links(html, letter)
        
        for i, item in enumerate(remedy_links, 1):
            url = item["url"]
            abbr = item["abbreviation"]
            
            if url in scraped_urls:
                continue
                
            print(f"[{letter.upper()}] Scraped {i}/{len(remedy_links)} - {abbr}")
            remedy_data = scrape_remedy_page(url, abbr, letter)
            
            if remedy_data:
                all_remedies.append(remedy_data)
                scraped_urls.add(url)
                # Save aggressively
                save_output(all_remedies, OUTPUT_FILE)
                
                if not os.path.exists("sample_output.json") and len(all_remedies) >= 5:
                    save_output(all_remedies[:5], "sample_output.json")
                    
            time.sleep(DELAY)
            
    print(f"Scraping complete. Total remedies: {len(all_remedies)}")

if __name__ == "__main__":
    main()