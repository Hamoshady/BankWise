"""Bounded manufacturer lookups and reviewed official bank product evidence.

No user URL is fetched. Failed/challenged pages never become a price or a rate.
"""
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
import httpx

BANK_URL = 'https://www.cibeg.com/en/personal/accounts-and-deposits/deposits/highest-cd'
CARS = {
    'sunny': ('نيسان صني', 'https://en.nissan.com.eg/vehicles/new/sunny.html', ('صني', 'صنى', 'sunny')),
    'sentra': ('نيسان سنترا', 'https://en.nissan.com.eg/vehicles/new/sentra.html', ('سنترا', 'sentra')),
    'arrizo-5': ('شيري أريزو 5', 'https://www.chery-eg.com/en/car/arrizo-5', ('اريزو', 'أريزو', 'arrizo', 'شيري')),
}

class Tables(HTMLParser):
    def __init__(self):
        super().__init__(); self.rows=[]; self.row=[]; self.cell=None
    def handle_starttag(self, tag, attrs):
        if tag == 'tr': self.row=[]
        if tag in ('td','th'): self.cell=[]
    def handle_data(self, data):
        if self.cell is not None: self.cell.append(data)
    def handle_endtag(self, tag):
        if tag in ('td','th') and self.cell is not None:
            self.row.append(' '.join(' '.join(self.cell).split())); self.cell=None
        if tag == 'tr' and self.row: self.rows.append(self.row)


def fetch(url):
    with httpx.Client(timeout=8, follow_redirects=False, trust_env=False) as client:
        with client.stream('GET', url, headers={'User-Agent': 'Mozilla/5.0 BankWiseResearch/1.0'}) as response:
            response.raise_for_status()
            content=bytearray()
            for part in response.iter_bytes():
                content.extend(part)
                if len(content)>3_000_000: raise ValueError('source too large')
            return content.decode('utf-8', errors='replace')


def parse_car(key, html):
    title, url, _ = CARS[key]
    if key in ('sunny','sentra'):
        match=re.search(r'\{"'+key+r'"\s*:', unescape(html))
        if not match: raise ValueError('manufacturer price missing')
        data=json.JSONDecoder().raw_decode(unescape(html)[match.start():])[0][key]
        price=Decimal(data['default']['modelPrice'])
        updated=data.get('Updated_On','')[:10].replace('.','-') or None
        trim='أقل فئة متاحة بالسعر المنشور'
    else:
        # Bind the amount to this model's navigation card, never another car's price.
        match=re.search(r'<li\b[^>]*onclick="location.href=\'/en/car/arrizo-5\'"[^>]*>(.*?)</li>',html,re.S)
        if not match or 'Page not found' in html: raise ValueError('model missing')
        amount=re.search(r'Starting from\s+([\d,]+)\s+EGP',match[1])
        if not amount: raise ValueError('price missing')
        price=Decimal(amount[1].replace(',',''));updated=None;trim='السعر الابتدائي؛ تأكيد الفئة مع الوكيل'
    if not price.is_finite() or not 10000<=price<=100000000: raise ValueError('invalid price')
    return {'id':key,'name':title,'price':str(price.quantize(Decimal('.01'))),'currency':'EGP',
            'trim':trim,'source_url':url,'source_date':updated,'checked_at':date.today().isoformat(),
            'status':'live','price_kind':'manufacturer_starting_price'}


def search_cars(key=None, loader=fetch):
    def one(item):
        try:return parse_car(item,loader(CARS[item][1]))
        except (httpx.HTTPError,ValueError,KeyError,TypeError,ArithmeticError):
            return {'id':item,'name':CARS[item][0],'source_url':CARS[item][1],'status':'unavailable','price':None}
    with ThreadPoolExecutor(max_workers=3) as pool:
        return list(pool.map(one,[key] if key in CARS else list(CARS)))


def products(loader=fetch):
    path=Path(__file__).resolve().parents[3]/'configs'/'advisor_products.json'
    if not path.exists(): path=Path('/app/configs/advisor_products.json')
    rows=json.loads(path.read_text())['products']
    # A live page may verify the curated CD facts only if every required term still matches.
    try:
        parser=Tables();parser.feed(loader(BANK_URL))
        for product in rows:
            if product['source_url']!=BANK_URL: continue
            for cells in parser.rows:
                if len(cells)!=3 or product['match'] not in cells[0]:continue
                rate=re.search(r'(\d+(?:\.\d+)?)\s*%',cells[2])
                minimum=re.search(r'EGP\s*([\d,]+)',cells[0])
                if (rate and minimum and '3-Year' in cells[0] and cells[1]=='Monthly'
                    and 0<=Decimal(rate[1])<=100 and Decimal(minimum[1].replace(',',''))>0):
                    product['annual_rate']=rate[1]
                    product['minimum']=minimum[1].replace(',','')
                    product['verified_at']=date.today().isoformat();product['verification']='live'
                else:
                    product['verification']='source_changed'
            if parser.rows and product.get('verification')!='live':
                product['verification']='source_changed'
    except (httpx.HTTPError,ValueError):pass
    for row in rows:
        age=(date.today()-date.fromisoformat(row['verified_at'])).days
        row['fresh']=0<=age<=7 and row.get('verification')!='source_changed'
        row.setdefault('verification','reviewed_snapshot')
    return rows
