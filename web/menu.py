"""The stall menu. Change a price here for Task 1, step 5."""

MENU = [
    # id, name, price (RM), description, kind
    ("nasi-lemak", "Nasi Lemak Biasa", 5.00, "Coconut rice, sambal, egg, ikan bilis, peanuts", "food"),
    ("nasi-lemak-ayam", "Nasi Lemak Ayam Berempah", 9.00, "The classic with a spiced fried drumstick", "food"),
    ("mee-goreng", "Mee Goreng Mamak", 7.00, "Yellow noodles, tofu, potato, squeeze of lime", "food"),
    ("nasi-goreng", "Nasi Goreng Kampung", 7.50, "Anchovy fried rice, kangkung, fried egg", "food"),
    ("char-kuey-teow", "Char Kuey Teow", 8.50, "Flat noodles, prawns, cockles, chives", "food"),
    ("roti-canai", "Roti Canai (2 pcs)", 3.60, "Flaky flatbread with dhal", "food"),
    ("satay", "Satay Ayam (6 sticks)", 8.40, "Charcoal grilled, with kuah kacang", "food"),
    ("keropok-lekor", "Keropok Lekor", 5.00, "Terengganu fish crackers, sweet chilli dip", "food"),
    ("teh-tarik", "Teh Tarik", 2.50, "Pulled hot tea with a thick froth", "drink"),
    ("sirap-bandung", "Sirap Bandung", 3.00, "Rose syrup and milk over ice", "drink"),
    ("milo-ais", "Milo Ais", 3.80, "Iced, with extra Milo on top", "drink"),
    ("limau-ais", "Limau Ais", 2.80, "Fresh calamansi lime over ice", "drink"),
    ("kopi-o", "Kopi O", 2.20, "Black coffee, lightly sweet", "drink"),
]

ITEMS = [dict(zip(("id", "name", "price", "desc", "kind"), row)) for row in MENU]
BY_ID = {item["id"]: item for item in ITEMS}
