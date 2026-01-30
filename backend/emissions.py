"""
Carbon Emissions Calculator for GreenRoute
Calculates CO2 emissions for different transportation modes
"""

from typing import Dict

# CO2 emissions in grams per kilometer
# Source: European Environment Agency, IPCC
EMISSIONS_PER_KM = {
    "car": 192,           # Average petrol car
    "motorcycle": 103,     # Average motorcycle
    "rickshaw": 85,        # CNG auto-rickshaw (estimated)
    "bus": 89,             # Public bus (per passenger)
    "metro": 41,           # Electric metro (per passenger)
    "bicycle": 0,          # Zero emissions
    "walking": 0,          # Zero emissions
    "carpool_2": 96,       # Car with 2 passengers
    "carpool_4": 48,       # Car with 4 passengers
}

# Average speeds in km/h for Lahore traffic conditions
AVERAGE_SPEEDS = {
    "car": 25,             # Heavy traffic considered
    "motorcycle": 30,
    "rickshaw": 20,
    "bus": 18,             # Including stops
    "metro": 35,           # Including stops
    "bicycle": 15,
    "walking": 5,
    "carpool_2": 25,
    "carpool_4": 25,
}

# Cost per km in PKR
COST_PER_KM = {
    "car": 25,             # Fuel + wear
    "motorcycle": 8,
    "rickshaw": 30,        # Average fare
    "bus": 3,              # Public fare
    "metro": 4,            # Metro fare
    "bicycle": 0,
    "walking": 0,
    "carpool_2": 12.5,
    "carpool_4": 6.25,
}

# Calorie burn per km
CALORIES_PER_KM = {
    "car": 0,
    "motorcycle": 0,
    "rickshaw": 0,
    "bus": 10,             # Walking to stop
    "metro": 15,           # Walking to station
    "bicycle": 30,
    "walking": 60,
    "carpool_2": 0,
    "carpool_4": 0,
}

# Display names
MODE_NAMES = {
    "car": "Private Car",
    "motorcycle": "Motorcycle",
    "rickshaw": "Auto Rickshaw",
    "bus": "Public Bus",
    "metro": "Metro/Orange Line",
    "bicycle": "Bicycle",
    "walking": "Walking",
    "carpool_2": "Carpool (2 people)",
    "carpool_4": "Carpool (4 people)",
}

# Eco-friendliness score (0-100)
ECO_SCORES = {
    "walking": 100,
    "bicycle": 100,
    "metro": 85,
    "bus": 75,
    "carpool_4": 70,
    "carpool_2": 55,
    "rickshaw": 50,
    "motorcycle": 35,
    "car": 20,
}


def calculate_emissions(distance_km: float, mode: str) -> Dict:
    """
    Calculate CO2 emissions for a given distance and transport mode
    """
    if mode not in EMISSIONS_PER_KM:
        mode = "car"  # Default to car

    emissions_g = EMISSIONS_PER_KM[mode] * distance_km
    time_hours = distance_km / AVERAGE_SPEEDS[mode]
    time_minutes = int(time_hours * 60)
    cost = COST_PER_KM[mode] * distance_km
    calories = CALORIES_PER_KM[mode] * distance_km

    return {
        "mode": mode,
        "mode_name": MODE_NAMES[mode],
        "distance_km": round(distance_km, 2),
        "emissions_g": round(emissions_g, 1),
        "emissions_kg": round(emissions_g / 1000, 3),
        "time_minutes": time_minutes,
        "cost_pkr": round(cost, 0),
        "calories_burned": round(calories, 0),
        "eco_score": ECO_SCORES[mode]
    }


def compare_all_modes(distance_km: float) -> Dict:
    """
    Compare emissions across all transportation modes for a given distance
    """
    results = []
    baseline_car = EMISSIONS_PER_KM["car"] * distance_km

    for mode in EMISSIONS_PER_KM.keys():
        result = calculate_emissions(distance_km, mode)
        result["savings_vs_car_g"] = round(baseline_car - result["emissions_g"], 1)
        result["savings_vs_car_percent"] = round(
            (1 - result["emissions_g"] / baseline_car) * 100, 1
        ) if baseline_car > 0 else 0
        results.append(result)

    # Sort by eco-score (most sustainable first)
    results.sort(key=lambda x: x["eco_score"], reverse=True)

    return {
        "distance_km": distance_km,
        "baseline_car_emissions_g": round(baseline_car, 1),
        "modes": results
    }


def get_recommendation(distance_km: float, weather: str = "clear", user_preferences: Dict = None) -> Dict:
    """
    Get personalized transportation recommendation based on distance, weather, and preferences
    """
    comparison = compare_all_modes(distance_km)
    modes = comparison["modes"]

    # Filter based on distance
    recommended = []

    for mode in modes:
        # Walking only recommended for short distances
        if mode["mode"] == "walking" and distance_km > 2:
            continue
        # Cycling recommended for medium distances
        if mode["mode"] == "bicycle" and distance_km > 10:
            continue
        # Bad weather reduces cycling/walking recommendations
        if weather in ["rain", "smog", "extreme_heat"]:
            if mode["mode"] in ["walking", "bicycle"]:
                mode["eco_score"] -= 30  # Reduce score
        recommended.append(mode)

    # Re-sort after adjustments
    recommended.sort(key=lambda x: x["eco_score"], reverse=True)

    top_choice = recommended[0] if recommended else modes[0]

    return {
        "distance_km": distance_km,
        "weather": weather,
        "recommended": top_choice,
        "alternatives": recommended[1:4],
        "message": generate_recommendation_message(top_choice, comparison["baseline_car_emissions_g"])
    }


def generate_recommendation_message(choice: Dict, baseline_emissions: float) -> str:
    """
    Generate a friendly recommendation message
    """
    mode = choice["mode"]
    savings = choice["savings_vs_car_g"]

    messages = {
        "walking": f"Walking is perfect for this distance! You'll burn {choice['calories_burned']} calories and save {savings}g of CO2.",
        "bicycle": f"Cycling is ideal! You'll save {savings}g of CO2 and get some exercise ({choice['calories_burned']} calories).",
        "metro": f"The Orange Line is your greenest motorized option! Save {savings}g of CO2 vs driving.",
        "bus": f"Taking the bus saves {savings}g of CO2. A great choice for the environment!",
        "carpool_4": f"Carpooling with 4 people cuts emissions by 75%! You'd save {savings}g of CO2.",
        "carpool_2": f"Even carpooling with 1 friend halves your emissions! Save {savings}g of CO2.",
        "rickshaw": f"A rickshaw is more efficient than driving alone. You'd save {savings}g of CO2.",
        "motorcycle": f"A motorcycle uses less fuel than a car. You'd save {savings}g of CO2.",
        "car": "Driving alone has the highest emissions. Consider carpooling or public transit!"
    }

    return messages.get(mode, f"This option produces {choice['emissions_g']}g of CO2.")


def calculate_annual_impact(daily_distance_km: float, current_mode: str, new_mode: str, trips_per_week: int = 10) -> Dict:
    """
    Calculate annual environmental impact of switching transportation modes
    """
    current = calculate_emissions(daily_distance_km, current_mode)
    new = calculate_emissions(daily_distance_km, new_mode)

    trips_per_year = trips_per_week * 52
    current_annual = current["emissions_g"] * trips_per_year
    new_annual = new["emissions_g"] * trips_per_year
    savings_annual = current_annual - new_annual

    # Equivalents for context
    trees_equivalent = savings_annual / 21000  # 1 tree absorbs ~21kg CO2/year
    km_driven_equivalent = savings_annual / EMISSIONS_PER_KM["car"]
    cost_savings = (current["cost_pkr"] - new["cost_pkr"]) * trips_per_year

    return {
        "current_mode": MODE_NAMES[current_mode],
        "new_mode": MODE_NAMES[new_mode],
        "daily_distance_km": daily_distance_km,
        "trips_per_year": trips_per_year,
        "current_annual_emissions_kg": round(current_annual / 1000, 1),
        "new_annual_emissions_kg": round(new_annual / 1000, 1),
        "annual_savings_kg": round(savings_annual / 1000, 1),
        "equivalent_trees_planted": round(trees_equivalent, 1),
        "equivalent_car_km_avoided": round(km_driven_equivalent, 0),
        "annual_cost_savings_pkr": round(cost_savings, 0)
    }


# Gamification badges
BADGES = {
    "first_green_trip": {
        "name": "First Step",
        "description": "Completed your first eco-friendly trip",
        "icon": "🌱"
    },
    "week_streak": {
        "name": "Week Warrior",
        "description": "7 consecutive days of green commuting",
        "icon": "🔥"
    },
    "carbon_saver_1kg": {
        "name": "Carbon Cutter",
        "description": "Saved 1kg of CO2 emissions",
        "icon": "💨"
    },
    "carbon_saver_10kg": {
        "name": "Climate Champion",
        "description": "Saved 10kg of CO2 emissions",
        "icon": "🏆"
    },
    "metro_master": {
        "name": "Metro Master",
        "description": "Took 10 trips on Orange Line",
        "icon": "🚇"
    },
    "cycle_hero": {
        "name": "Cycle Hero",
        "description": "Cycled 50km total",
        "icon": "🚴"
    },
    "walking_champion": {
        "name": "Walking Champion",
        "description": "Walked 20km total",
        "icon": "🚶"
    }
}


if __name__ == "__main__":
    print("=" * 60)
    print("GREENROUTE - Emissions Calculator Demo")
    print("=" * 60)

    # Demo: 5km commute comparison
    distance = 5
    print(f"\n📍 Route: 5km commute in Lahore\n")

    comparison = compare_all_modes(distance)
    print(f"{'Mode':<20} {'CO2 (g)':<10} {'Time':<10} {'Cost (PKR)':<12} {'Eco Score'}")
    print("-" * 60)

    for mode in comparison["modes"]:
        print(f"{mode['mode_name']:<20} {mode['emissions_g']:<10} {mode['time_minutes']} min{'':<5} {mode['cost_pkr']:<12} {mode['eco_score']}/100")

    # Recommendation
    print("\n" + "=" * 60)
    rec = get_recommendation(distance, weather="clear")
    print(f"\n✅ RECOMMENDED: {rec['recommended']['mode_name']}")
    print(f"💬 {rec['message']}")

    # Annual impact
    print("\n" + "=" * 60)
    print("📊 ANNUAL IMPACT: Switching from Car to Metro")
    print("=" * 60)
    impact = calculate_annual_impact(5, "car", "metro", trips_per_week=10)
    print(f"Annual CO2 Savings: {impact['annual_savings_kg']} kg")
    print(f"Equivalent to planting: {impact['equivalent_trees_planted']} trees")
    print(f"Money saved: PKR {impact['annual_cost_savings_pkr']:,}")
