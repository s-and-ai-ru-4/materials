prices = [1.09, 23.56, 57.84, 4.56, 6.78]
TAX_RATE = 0.08


def get_price_with_tax(price):
    # Worst-case O(1) time and O(1) space per call (one addition, one multiply).
    # Mapping over n = len(prices) items is O(n) worst-case time and O(n) output
    # space; observed batch runtimes scale linearly with n (work/R32-T039/).
    return price * (1 + TAX_RATE)


final_prices = map(get_price_with_tax, prices)
print(list(final_prices))
