"""Category listing page at /category/<slug>."""
from Pages.product_grid_page import ProductGridPage


class CategoryPage(ProductGridPage):
    URL_PATH = "/category"
    LOADED_MARKER = "sort"