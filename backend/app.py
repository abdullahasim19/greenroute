"""
GreenRoute - Flask API
Sustainable Transportation Mode Recommender
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime
from emissions import (
    calculate_emissions, compare_all_modes, get_recommendation,
    calculate_annual_impact, BADGES, MODE_NAMES
)

app = Flask(__name__)
CORS(app)

# In-memory user data (use database in production)
users_db = {}
trips_db = []

# Lahore locations with coordinates
LAHORE_LOCATIONS = {
    "gulberg": {"name": "Gulberg", "lat": 31.5204, "lng": 74.3587},
    "dha": {"name": "DHA", "lat": 31.4697, "lng": 74.4044},
    "model_town": {"name": "Model Town", "lat": 31.4834, "lng": 74.3258},
    "johar_town": {"name": "Johar Town", "lat": 31.4697, "lng": 74.2728},
    "mall_road": {"name": "Mall Road", "lat": 31.5546, "lng": 74.3239},
    "liberty": {"name": "Liberty Market", "lat": 31.5116, "lng": 74.3419},
    "bahria_town": {"name": "Bahria Town", "lat": 31.3667, "lng": 74.1833},
    "umt": {"name": "UMT", "lat": 31.4504, "lng": 74.2662},
    "fast_nu": {"name": "FAST-NU", "lat": 31.4815, "lng": 74.3030},
    "airport": {"name": "Allama Iqbal Airport", "lat": 31.5216, "lng": 74.4036},
    "data_darbar": {"name": "Data Darbar", "lat": 31.5770, "lng": 74.3076},
    "anarkali": {"name": "Anarkali", "lat": 31.5685, "lng": 74.3105},
}


def calculate_distance(origin: str, destination: str) -> float:
    """Calculate approximate distance between two Lahore locations"""
    from math import radians, sin, cos, sqrt, atan2

    if origin not in LAHORE_LOCATIONS or destination not in LAHORE_LOCATIONS:
        return 5.0  # Default distance

    loc1 = LAHORE_LOCATIONS[origin]
    loc2 = LAHORE_LOCATIONS[destination]

    # Haversine formula
    R = 6371  # Earth's radius in km
    lat1, lon1 = radians(loc1["lat"]), radians(loc1["lng"])
    lat2, lon2 = radians(loc2["lat"]), radians(loc2["lng"])

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * atan2(sqrt(a), sqrt(1-a))

    # Add 30% for road distance vs straight line
    return round(R * c * 1.3, 2)


@app.route('/')
def index():
    return jsonify({
        "name": "GreenRoute API",
        "description": "Sustainable Transportation Mode Recommender",
        "version": "1.0.0",
        "endpoints": {
            "GET /api/locations": "Get available locations",
            "POST /api/route": "Get route comparison",
            "POST /api/recommend": "Get personalized recommendation",
            "POST /api/trip": "Log a completed trip",
            "GET /api/user/<id>/stats": "Get user statistics",
            "GET /api/leaderboard": "Get community leaderboard"
        }
    })


@app.route('/api/locations', methods=['GET'])
def get_locations():
    """Get all available Lahore locations"""
    return jsonify({
        "locations": [
            {"id": k, **v} for k, v in LAHORE_LOCATIONS.items()
        ]
    })


@app.route('/api/route', methods=['POST'])
def get_route():
    """Compare transportation modes for a route"""
    data = request.get_json()

    origin = data.get('origin', '').lower().replace(' ', '_')
    destination = data.get('destination', '').lower().replace(' ', '_')
    distance = data.get('distance')

    # Calculate distance if not provided
    if not distance:
        distance = calculate_distance(origin, destination)

    comparison = compare_all_modes(distance)

    return jsonify({
        "origin": LAHORE_LOCATIONS.get(origin, {"name": origin})["name"],
        "destination": LAHORE_LOCATIONS.get(destination, {"name": destination})["name"],
        "distance_km": distance,
        "comparison": comparison
    })


@app.route('/api/recommend', methods=['POST'])
def get_route_recommendation():
    """Get personalized transportation recommendation"""
    data = request.get_json()

    origin = data.get('origin', '').lower().replace(' ', '_')
    destination = data.get('destination', '').lower().replace(' ', '_')
    distance = data.get('distance')
    weather = data.get('weather', 'clear')

    if not distance:
        distance = calculate_distance(origin, destination)

    recommendation = get_recommendation(distance, weather)

    return jsonify({
        "origin": LAHORE_LOCATIONS.get(origin, {"name": origin})["name"],
        "destination": LAHORE_LOCATIONS.get(destination, {"name": destination})["name"],
        **recommendation
    })


@app.route('/api/trip', methods=['POST'])
def log_trip():
    """Log a completed trip for a user"""
    data = request.get_json()

    user_id = data.get('user_id', 'anonymous')
    mode = data.get('mode')
    distance = data.get('distance', 0)
    origin = data.get('origin', '')
    destination = data.get('destination', '')

    if not mode or mode not in MODE_NAMES:
        return jsonify({"error": "Invalid transportation mode"}), 400

    # Calculate emissions
    emissions = calculate_emissions(distance, mode)

    # Create trip record
    trip = {
        "id": len(trips_db) + 1,
        "user_id": user_id,
        "mode": mode,
        "distance_km": distance,
        "origin": origin,
        "destination": destination,
        "emissions": emissions,
        "timestamp": datetime.now().isoformat()
    }

    trips_db.append(trip)

    # Update user stats
    if user_id not in users_db:
        users_db[user_id] = {
            "total_trips": 0,
            "total_distance_km": 0,
            "total_emissions_saved_g": 0,
            "total_calories": 0,
            "badges": [],
            "streak_days": 0,
            "trips_by_mode": {}
        }

    user = users_db[user_id]
    user["total_trips"] += 1
    user["total_distance_km"] += distance
    user["total_calories"] += emissions["calories_burned"]

    # Calculate emissions saved vs car
    car_emissions = 192 * distance  # g CO2 for car
    saved = car_emissions - emissions["emissions_g"]
    if saved > 0:
        user["total_emissions_saved_g"] += saved

    # Track trips by mode
    user["trips_by_mode"][mode] = user["trips_by_mode"].get(mode, 0) + 1

    # Check for new badges
    new_badges = check_badges(user)

    return jsonify({
        "success": True,
        "trip": trip,
        "user_stats": {
            "total_trips": user["total_trips"],
            "total_emissions_saved_kg": round(user["total_emissions_saved_g"] / 1000, 2),
            "total_calories": user["total_calories"]
        },
        "new_badges": new_badges
    })


def check_badges(user: dict) -> list:
    """Check and award new badges to user"""
    new_badges = []

    # First trip badge
    if user["total_trips"] == 1 and "first_green_trip" not in user["badges"]:
        user["badges"].append("first_green_trip")
        new_badges.append(BADGES["first_green_trip"])

    # Carbon saver badges
    saved_kg = user["total_emissions_saved_g"] / 1000
    if saved_kg >= 1 and "carbon_saver_1kg" not in user["badges"]:
        user["badges"].append("carbon_saver_1kg")
        new_badges.append(BADGES["carbon_saver_1kg"])
    if saved_kg >= 10 and "carbon_saver_10kg" not in user["badges"]:
        user["badges"].append("carbon_saver_10kg")
        new_badges.append(BADGES["carbon_saver_10kg"])

    # Mode-specific badges
    if user["trips_by_mode"].get("metro", 0) >= 10 and "metro_master" not in user["badges"]:
        user["badges"].append("metro_master")
        new_badges.append(BADGES["metro_master"])

    return new_badges


@app.route('/api/user/<user_id>/stats', methods=['GET'])
def get_user_stats(user_id):
    """Get user statistics and achievements"""
    if user_id not in users_db:
        return jsonify({
            "user_id": user_id,
            "message": "No trips logged yet",
            "total_trips": 0
        })

    user = users_db[user_id]

    # Get user's badges
    earned_badges = [BADGES[b] for b in user["badges"] if b in BADGES]

    return jsonify({
        "user_id": user_id,
        "total_trips": user["total_trips"],
        "total_distance_km": round(user["total_distance_km"], 2),
        "total_emissions_saved_kg": round(user["total_emissions_saved_g"] / 1000, 2),
        "total_calories_burned": user["total_calories"],
        "trips_by_mode": {
            MODE_NAMES.get(k, k): v for k, v in user["trips_by_mode"].items()
        },
        "badges": earned_badges,
        "trees_equivalent": round(user["total_emissions_saved_g"] / 21000, 1)
    })


@app.route('/api/leaderboard', methods=['GET'])
def get_leaderboard():
    """Get community leaderboard"""
    if not users_db:
        return jsonify({
            "message": "No users yet",
            "leaderboard": []
        })

    # Sort users by emissions saved
    leaderboard = []
    for user_id, stats in users_db.items():
        leaderboard.append({
            "user_id": user_id,
            "emissions_saved_kg": round(stats["total_emissions_saved_g"] / 1000, 2),
            "total_trips": stats["total_trips"],
            "badges_count": len(stats["badges"])
        })

    leaderboard.sort(key=lambda x: x["emissions_saved_kg"], reverse=True)

    return jsonify({
        "total_users": len(leaderboard),
        "community_emissions_saved_kg": round(
            sum(u["total_emissions_saved_g"] for u in users_db.values()) / 1000, 2
        ),
        "leaderboard": leaderboard[:10]
    })


@app.route('/api/impact', methods=['POST'])
def calculate_impact():
    """Calculate annual impact of mode switch"""
    data = request.get_json()

    daily_distance = data.get('daily_distance', 5)
    current_mode = data.get('current_mode', 'car')
    new_mode = data.get('new_mode', 'metro')
    trips_per_week = data.get('trips_per_week', 10)

    impact = calculate_annual_impact(daily_distance, current_mode, new_mode, trips_per_week)

    return jsonify(impact)


@app.route('/api/badges', methods=['GET'])
def get_all_badges():
    """Get all available badges"""
    return jsonify({
        "badges": [{"id": k, **v} for k, v in BADGES.items()]
    })


if __name__ == '__main__':
    print("=" * 50)
    print("GREENROUTE API")
    print("Sustainable Transportation Recommender")
    print("=" * 50)
    print("\nStarting server on http://localhost:5001")
    print("=" * 50)

    app.run(debug=True, port=5001)
