DEFAULT_PAGE_SIZE = 20
DEFAULT_PAGE_NUM = 1

PRETTY_URL = {
    "/search/products/raw": {
        "keyword": "",
        "type": ["raw"],
        "page_size": DEFAULT_PAGE_SIZE,
        "min_price": "any",
        "max_price": "any",
        "page_num": DEFAULT_PAGE_NUM,
        "sort_by": "newest",
    },
    "/search/products/dehydrated": {
        "keyword": "",
        "type": ["dehydrated"],
        "page_size": DEFAULT_PAGE_SIZE,
        "min_price": "any",
        "max_price": "any",
        "page_num": DEFAULT_PAGE_NUM,
        "sort_by": "newest",
    },
}