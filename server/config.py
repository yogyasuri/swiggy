"""Every tunable commercial or operational assumption lives here.

All values are illustrative demo assumptions, not Swiggy figures.
"""

# --- customer pricing (rupees) -------------------------------------------
PLATFORM_FEE = 6
PACKING_FEE = 5
FOOD_GST = 0.05
DELIVERY_BASE = 19            # covers the first DELIVERY_BASE_KM
DELIVERY_BASE_KM = 2.5
DELIVERY_PER_KM = 7
IM_DELIVERY = 16
IM_FREE_OVER = 149

# --- student value ---------------------------------------------------------
STAMPS_FOR_REWARD = 5         # one stamp per delivered order
STAMP_REWARD = 60             # rupees off the next order
GROUP_FREE_DELIVERY_PEOPLE = 3

# --- delivery-time model ------------------------------------------------------
ROAD_FACTOR = 1.3             # straight line -> road distance (no road graph here)
RIDER_KMPH = 20.0
HANDOVER_MIN = 3              # pick-up plus drop-off handling
ETA_BUFFER_MIN = 4

# --- fulfilment cost model (used for pooling and ops metrics) ----------------
COST_PER_KM = 5.5             # fuel and wear
COST_PER_RIDER_MIN = 1.6      # rider time
DEADHEAD_KM = 1.5             # riding to the restaurant and between jobs (close to what the engine measures)
PICKUP_WAIT_MIN = 1.4         # same source
POOL_CUSTOMER_SHARE = 0.5     # share of the computed saving passed to the customer
POOL_MIN_SAVING = 4           # below this, no discount is offered

# --- order simulation --------------------------------------------------------
DEMO_SPEED = 20               # simulated minutes pass this many times faster
MODIFY_PREP_FRACTION = 0.5    # changes allowed until half the prep time has gone

HUBS = {                      # fictional campus handover counters, one per area; optional, never a condition of ordering
    "Koramangala": ("Hostel Gate counter", "Beside the main gate, 5th Block"),
    "BTM Layout": ("North Block counter", "Ground floor, North Block"),
    "HSR Layout": ("Library Gate counter", "Library Gate, Sector 1"),
    "Ejipura": ("East Gate counter", "East Gate security desk"),
    "Jayanagar": ("College Road counter", "College Road entrance"),
    "Bommanahalli": ("South Hostel counter", "South Hostel reception"),
}
AREAS = {                     # approximate neighbourhood centres, Bengaluru
    "Koramangala": (12.9345, 77.6200),
    "BTM Layout": (12.9166, 77.6101),
    "HSR Layout": (12.9121, 77.6446),
    "Ejipura": (12.9390, 77.6290),
    "Jayanagar": (12.9308, 77.5838),
    "Bommanahalli": (12.9030, 77.6240),
}
