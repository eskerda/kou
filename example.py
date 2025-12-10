#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "aiohttp",
#     "itemloaders",
#     "lxml",
#     "parsel",
# ]
# ///

from urllib.parse import urljoin

from lxml import html
from parsel import Selector
from itemloaders import ItemLoader
from itemloaders.processors import TakeFirst

from kou import kou, Request


def parse_books(response, data):
    html_data = html.fromstring(data)

    book_urls = html_data.xpath('//article/h3/a/@href')
    for url in book_urls:
        yield Request(urljoin(str(response.url), url),
                      callback=parse_book)

    next_page_url = html_data.xpath("""
        //ul[@class="pager"]/li[@class="next"]/a/@href
    """)

    if next_page_url:
        yield Request(urljoin(str(response.url), next_page_url[0]),
                      callback=parse_books)


class BookLoader(ItemLoader):
    default_output_processor = TakeFirst()


def parse_book(response, data):
    selector = Selector(body=data)
    article = selector.xpath('//article')
    book = BookLoader(selector=article)
    book.add_xpath('title', './/h1/text()')
    book.add_xpath('price', './/p[@class="price_color"]/text()')
    book.add_css('description', 'div#product_description + p::text')

    yield book.load_item()

def crawl():
    urls = [
        ('http://books.toscrape.com/index.html', parse_books),
    ]

    for url, parser in urls:
        yield Request(url, callback=parser)


def print_item(item):
    print(item)
    return item

processors = [
    print_item,
]

if __name__ == "__main__":
    books = kou(crawl(), * processors, concurrent_requests=10)
    print(f"Got {len(books)} books")
