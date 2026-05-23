import requests
from bs4 import BeautifulSoup

def explore():
    url = "http://homeoint.org/books/boericmm/a/acon.htm"
    r = requests.get(url)
    soup = BeautifulSoup(r.text, 'html.parser')
    
    print(r.text[:5000])

if __name__ == "__main__":
    explore()
