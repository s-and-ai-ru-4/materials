"""Deliberate circular-import example for the shop package.

Supported boundary contract:
- Cold import with unseeded ``sys.modules`` (``shop.product -> shop.order ->
  shop.product``) raises ``ImportError`` at ``from shop.product import Product``.
- When ``shop.product`` and ``shop.order`` are already bound without re-entering
  the import cycle, ``Product("Laptop", 1000.0).order(1)`` plus
  ``order.add_shipping()`` computes ``1004.99`` (``SHIPPING_FEE = 4.99``).
"""

from shop.product import Product

laptop = Product("Laptop", 1000.0)
order = laptop.order(1)
order.add_shipping()

print(order.get_total())
