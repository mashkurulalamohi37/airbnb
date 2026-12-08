"""Demo content for scripts/seed.py: hosts, stays, guests, reviews and messages for a client walkthrough.

Prices are in cents. Photos live in apps/marketplace/public/photos (Unsplash License, see CREDITS.json there).
"""

ADMIN = ("admin@xactnest.app", "admin12345")
PASSWORD = "demo12345"

RULES = "No parties or events. Quiet hours 22:00 to 07:00. No smoking indoors."
CHECK_IN = "Self check-in with a smart lock. The code arrives by message on the morning of arrival."

HOSTS = [
    {
        "user": ("demo-host@xactnest.app", "Harbor & Pine Team"),
        "tenant": {"name": "Harbor & Pine Stays", "slug": "harbor-and-pine", "business_type": "property_manager", "plan_code": "growth"},
        "branding": {"primary_color": "#0F5C63", "accent_color": "#E0A458", "tagline": "Coastal homes and tea-country hideaways, looked after properly"},
        "team": [("rafi.ahmed@example.com", "Rafi Ahmed", "front_desk"), ("nadia.islam@example.com", "Nadia Islam", "finance"),
                 ("tanvir.hasan@example.com", "Tanvir Hasan", "manager")],
        "listings": [
            dict(title="Lantern House by the harbour", photos="beachhouse", room=1, property_type="house", city="Cox's Bazar",
                 country="Bangladesh", lat=21.43, lng=91.98, base_price=9500, cleaning_fee=1500, max_guests=6, bedrooms=3, beds=4,
                 bathrooms=2, cancellation_policy="moderate",
                 amenities=["wifi", "kitchen", "sea_view", "air_conditioning", "free_parking", "balcony", "beach_access", "bbq_grill"],
                 description="A three-bedroom harbour house two minutes from the longest sea beach in the world. Wake up to fishing boats "
                             "heading out, cook the morning catch in a full kitchen, and watch the sunset from the wraparound balcony."),
            dict(title="Driftwood studio with sunset deck", photos="studio", room=2, property_type="apartment", city="Cox's Bazar",
                 country="Bangladesh", lat=21.42, lng=91.97, base_price=4200, cleaning_fee=800, max_guests=2,
                 amenities=["wifi", "air_conditioning", "workspace", "sea_view", "self_check_in"], cancellation_policy="flexible",
                 description="A bright studio for two with a private deck facing the sea. Fast fibre wifi and a proper desk make it a "
                             "favourite with remote workers; the beach cafes are a short barefoot walk away."),
            dict(title="Tea-garden bungalow", photos="bungalow", room=3, property_type="cottage", city="Sreemangal", country="Bangladesh",
                 lat=24.31, lng=91.73, base_price=6800, cleaning_fee=1000, max_guests=4, bedrooms=2, beds=2, cancellation_policy="moderate",
                 amenities=["wifi", "kitchen", "garden", "breakfast", "bbq_grill", "free_parking"],
                 description="A colonial-era bungalow wrapped in tea estates. Breakfast is served on the veranda, the rainforest trail "
                             "starts at the gate, and evenings are for seven-layer tea and birdsong."),
            dict(title="Gulshan skyline loft", photos="loft", room=4, property_type="apartment", city="Dhaka", country="Bangladesh",
                 lat=23.79, lng=90.41, base_price=7500, cleaning_fee=1200, max_guests=3, cancellation_policy="strict",
                 amenities=["wifi", "gym", "workspace", "air_conditioning", "self_check_in", "tv", "washer"],
                 description="A double-height loft above Gulshan Avenue with floor-to-ceiling windows, a gym downstairs and a 24-hour "
                             "concierge. Ideal for business trips: embassies, offices and the best restaurants are minutes away."),
            dict(title="Treetop hideaway in the tea hills", photos="treehouse", room=5, property_type="unique_stay", city="Sreemangal",
                 country="Bangladesh", lat=24.29, lng=91.75, base_price=8900, cleaning_fee=1200, max_guests=2, cancellation_policy="moderate",
                 amenities=["wifi", "breakfast", "garden", "balcony", "first_aid_kit"],
                 description="A cedar treehouse eight metres up in a lychee grove, with a rope bridge, a hammock deck and a skylight "
                             "over the bed. Breakfast arrives by basket pulley."),
        ],
    },
    {
        "user": ("sunrise@xactnest.app", "Sunrise Resorts"),
        "tenant": {"name": "Sunrise Resorts", "slug": "sunrise-resorts", "business_type": "resort", "plan_code": "enterprise"},
        "branding": {"primary_color": "#9D174D", "accent_color": "#FACC15", "tagline": "Wake up somewhere better"},
        "team": [("maya.putri@example.com", "Maya Putri", "manager"), ("eleni.kosta@example.com", "Eleni Kosta", "front_desk")],
        "listings": [
            dict(title="Lagoon villa with private pool", photos="villa", room=5, property_type="villa", city="Bali", country="Indonesia",
                 lat=-8.65, lng=115.13, base_price=21000, cleaning_fee=3500, max_guests=6, bedrooms=3, beds=3, bathrooms=3,
                 amenities=["wifi", "pool", "kitchen", "air_conditioning", "breakfast", "garden", "free_parking"], cancellation_policy="strict",
                 description="A three-bedroom Balinese villa around a 14-metre private pool, with an open-air living pavilion, daily "
                             "breakfast and a villa host on call. Seminyak's beach clubs are ten minutes away."),
            dict(title="Cliffside suite", photos="suite", room=6, property_type="resort_room", city="Uluwatu", country="Indonesia",
                 lat=-8.83, lng=115.09, base_price=14500, cleaning_fee=0, max_guests=2,
                 amenities=["wifi", "pool", "sea_view", "breakfast", "gym", "air_conditioning"], cancellation_policy="moderate",
                 description="Perched above the Indian Ocean with a glass-walled bedroom and a plunge pool on the terrace. Watch surfers "
                             "on the reef below, then walk to the clifftop temple for sunset."),
            dict(title="Caldera cave suite", photos="santorini", room=2, property_type="resort_room", city="Oia", country="Greece",
                 lat=36.46, lng=25.38, base_price=26500, cleaning_fee=0, max_guests=2,
                 amenities=["wifi", "hot_tub", "sea_view", "breakfast", "air_conditioning"], cancellation_policy="strict",
                 description="A whitewashed cave suite carved into the caldera cliff, with a heated plunge pool and the most famous "
                             "sunset in the Aegean straight from your terrace."),
            dict(title="Overwater villa on the house reef", photos="overwater", room=6, property_type="villa", city="Baa Atoll",
                 country="Maldives", lat=5.12, lng=73.05, base_price=48000, cleaning_fee=0, max_guests=3, bedrooms=1, beds=1, bathrooms=1,
                 amenities=["wifi", "pool", "sea_view", "beach_access", "breakfast", "air_conditioning"], cancellation_policy="strict",
                 description="A thatched villa on stilts over a UNESCO biosphere lagoon. Glass floor panels, a ladder straight into the "
                             "house reef, and manta rays passing by in season."),
        ],
    },
    {
        "user": ("atlas@xactnest.app", "Atlas Heritage Hotels"),
        "tenant": {"name": "Atlas Heritage Hotels", "slug": "atlas-heritage", "business_type": "hotel", "plan_code": "growth"},
        "branding": {"primary_color": "#7C2D12", "accent_color": "#D4A373", "tagline": "Historic houses, quietly restored"},
        "team": [("youssef.amrani@example.com", "Youssef Amrani", "manager")],
        "listings": [
            dict(title="Old-town courtyard rooms", photos="courtyard", room=1, property_type="guesthouse", city="Lisbon", country="Portugal",
                 lat=38.71, lng=-9.13, base_price=11800, cleaning_fee=2500, max_guests=4, bedrooms=2, beds=2,
                 amenities=["wifi", "kitchen", "washer", "heating", "step_free_access"], cancellation_policy="flexible",
                 description="Two rooms opening onto a tiled Alfama courtyard with a lemon tree. Tram 28 stops at the corner and the "
                             "fado houses come alive after dark."),
            dict(title="Riad with rooftop terrace", photos="riad", room=3, property_type="guesthouse", city="Marrakech", country="Morocco",
                 lat=31.63, lng=-7.99, base_price=13200, cleaning_fee=2000, max_guests=6, bedrooms=3, beds=3, bathrooms=3,
                 amenities=["wifi", "pool", "breakfast", "air_conditioning", "garden", "heating"], cancellation_policy="moderate",
                 description="A restored 18th-century riad in the medina with a courtyard plunge pool, zellige tiles and a rooftop "
                             "terrace looking over to the Atlas mountains. Mint tea on arrival, always."),
            dict(title="Ryokan garden room", photos="ryokan", room=4, property_type="hotel_room", city="Kyoto", country="Japan",
                 lat=35.0, lng=135.77, base_price=19500, cleaning_fee=0, max_guests=2, amenities=["wifi", "breakfast", "garden", "heating"],
                 cancellation_policy="moderate",
                 description="A tatami room overlooking a moss garden in Higashiyama, with a cedar soaking tub and a kaiseki breakfast. "
                             "Kiyomizu-dera is a ten-minute stroll through lantern-lit lanes."),
            dict(title="Le Marais townhouse apartment", photos="townhouse", room=2, property_type="apartment", city="Paris", country="France",
                 lat=48.86, lng=2.36, base_price=16800, cleaning_fee=3000, max_guests=4, bedrooms=2, beds=2,
                 amenities=["wifi", "kitchen", "washer", "heating", "workspace", "tv"], cancellation_policy="moderate",
                 description="Herringbone floors, tall windows and a marble fireplace in a 17th-century hôtel particulier. Bakeries, "
                             "galleries and Place des Vosges are on your doorstep."),
        ],
    },
    {
        "user": ("nordic@xactnest.app", "Nordic & Alpine Lodges"),
        "tenant": {"name": "Nordic & Alpine Lodges", "slug": "nordic-alpine", "business_type": "property_manager", "plan_code": "growth"},
        "branding": {"primary_color": "#1E3A5F", "accent_color": "#9CC5A1", "tagline": "Cabins with a view and a fire going"},
        "team": [],
        "listings": [
            dict(title="Fjord cabin with sauna", photos="cabin", room=2, property_type="cabin", city="Bergen", country="Norway",
                 lat=60.39, lng=5.32, base_price=18900, cleaning_fee=4000, max_guests=5, bedrooms=2, beds=3,
                 amenities=["wifi", "fireplace", "kitchen", "lake_access", "hot_tub", "free_parking"], cancellation_policy="moderate",
                 description="A turf-roofed cabin on the water's edge with a wood-fired sauna and a rowing boat. Jump into the fjord, "
                             "then warm up by the fire with the northern lights overhead in winter."),
            dict(title="Ski-in chalet above Zermatt", photos="chalet", room=3, property_type="house", city="Zermatt", country="Switzerland",
                 lat=46.02, lng=7.75, base_price=38000, cleaning_fee=6000, max_guests=8, bedrooms=4, beds=5, bathrooms=3,
                 amenities=["wifi", "fireplace", "kitchen", "ski_in_out", "hot_tub", "heating", "washer"], cancellation_policy="strict",
                 description="A larch-wood chalet with Matterhorn views from every bedroom, ski-in access, a boot room and an outdoor hot "
                             "tub for après-ski. Breakfast hampers delivered daily."),
            dict(title="Lake house with private dock", photos="lakehouse", room=1, property_type="house", city="Bled", country="Slovenia",
                 lat=46.36, lng=14.09, base_price=15400, cleaning_fee=3500, max_guests=6, bedrooms=3, beds=4, bathrooms=2,
                 amenities=["wifi", "kitchen", "lake_access", "fireplace", "free_parking", "bbq_grill"], cancellation_policy="moderate",
                 description="Glass-fronted lake house with a private dock, paddleboards and a view of the island church. Swim in the "
                             "morning, hike Vintgar Gorge in the afternoon."),
        ],
    },
    {
        "user": ("skyline@xactnest.app", "Skyline Urban Suites"),
        "tenant": {"name": "Skyline Urban Suites", "slug": "skyline-suites", "business_type": "agency", "plan_code": "starter"},
        "branding": {"primary_color": "#111827", "accent_color": "#C9A063", "tagline": "High-floor living in the world's big cities"},
        "team": [],
        "listings": [
            dict(title="Marina penthouse with skyline views", photos="penthouse", room=4, property_type="apartment", city="Dubai",
                 country="United Arab Emirates", lat=25.08, lng=55.14, base_price=32000, cleaning_fee=5000, max_guests=4, bedrooms=2,
                 beds=2, bathrooms=2, amenities=["wifi", "pool", "gym", "air_conditioning", "sea_view", "self_check_in", "workspace"],
                 cancellation_policy="strict",
                 description="A 62nd-floor penthouse wrapped in glass, with an infinity pool and gym downstairs and the marina lights "
                             "below. Five minutes to JBR beach."),
            dict(title="Desert dome under the stars", photos="desert", room=6, property_type="unique_stay", city="Dubai",
                 country="United Arab Emirates", lat=24.83, lng=55.6, base_price=22500, cleaning_fee=2500, max_guests=2,
                 amenities=["air_conditioning", "breakfast", "first_aid_kit", "free_parking"], cancellation_policy="moderate",
                 description="A climate-controlled dome among the dunes with a transparent ceiling for stargazing, a private fire pit "
                             "and a sunrise camel walk. Dinner is cooked over coals under the open sky."),
        ],
    },
]

GUESTS = [
    ("guest@xactnest.app", "Ayesha Rahman"),
    ("liam.carter@example.com", "Liam Carter"),
    ("sofia.martins@example.com", "Sofia Martins"),
    ("kenji.watanabe@example.com", "Kenji Watanabe"),
    ("emma.larsen@example.com", "Emma Larsen"),
    ("arjun.mehta@example.com", "Arjun Mehta"),
    ("chloe.dubois@example.com", "Chloé Dubois"),
    ("noah.williams@example.com", "Noah Williams"),
]

# Review history imported for each stay (from the host's previous channel).
REVIEWERS = [
    ("Hannah", "London, UK"), ("Mateo", "Buenos Aires, Argentina"), ("Priya", "Bengaluru, India"), ("Lucas", "Lyon, France"),
    ("Aiko", "Osaka, Japan"), ("Omar", "Doha, Qatar"), ("Isabella", "Milan, Italy"), ("Daniel", "Toronto, Canada"),
    ("Fatima", "Dhaka, Bangladesh"), ("Jonas", "Hamburg, Germany"), ("Grace", "Sydney, Australia"), ("Ethan", "Austin, USA"),
    ("Mei", "Singapore"), ("Rahul", "Mumbai, India"), ("Sara", "Stockholm, Sweden"), ("Tomás", "Madrid, Spain"),
    ("Leila", "Istanbul, Turkey"), ("Ben", "Cape Town, South Africa"), ("Nora", "Oslo, Norway"), ("Karim", "Casablanca, Morocco"),
]
REVIEW_TEXTS = [
    (5, "Even better than the photos. Spotless, beautifully designed and the host thought of every little detail."),
    (5, "One of the best stays we've had anywhere. The view alone is worth it, and check-in was effortless."),
    (5, "Quiet, comfortable and full of character. We extended by two nights because we didn't want to leave."),
    (5, "The host answered every message within minutes and the local tips were spot on. Would book again in a heartbeat."),
    (4, "Lovely place in a great location. The bed was very comfortable; the wifi dipped a couple of times in the evening."),
    (5, "Exactly what we needed for a slow week away. The kitchen had everything and the light in the mornings is magical."),
    (5, "Price shown was the price we paid, no surprises. The place itself is stunning and very well kept."),
    (4, "Great stay overall. A little tricky to find at night, but the host walked us through it on the phone."),
    (5, "Perfect for our anniversary. The little welcome basket was a lovely touch."),
    (5, "Clean, calm and stylish. Felt like staying with a friend who happens to have impeccable taste."),
    (5, "Our kids loved it and so did we. Plenty of space, safe and walking distance to everything."),
    (4, "Beautiful home with great amenities. Street noise on Saturday night, otherwise faultless."),
]
REVIEW_COUNTS = [24, 11, 18, 9, 7, 31, 14, 6, 12, 19, 8, 16, 13, 22, 10, 5, 15, 9]

# Messages exchanged on some confirmed stays: (guest says, host replies).
CHATS = [
    ("Hi! We land around 9pm. Is late check-in okay?", "Of course. The smart lock code works any time after 3pm, and I'll leave the porch light on for you."),
    ("Could you recommend somewhere for dinner on our first night?", "Absolutely. There's a family-run place two streets away; tell them you're staying with us and they'll look after you."),
    ("Is there parking for a small car?", "Yes, there's a free private spot right by the entrance. It's yours for the whole stay."),
    ("We're celebrating our anniversary. Anything special nearby?", "Congratulations! I'll arrange a sunset table for you and leave a little surprise in the room."),
    ("Is the kitchen stocked with basics like oil and coffee?", "Yes: coffee, tea, oil, salt, spices and fresh milk on arrival. The market is a five-minute walk."),
]
