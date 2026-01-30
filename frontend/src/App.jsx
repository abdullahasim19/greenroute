import React, { useState, useEffect } from 'react'

const API_URL = 'http://localhost:5001/api'

const MODE_ICONS = {
  walking: '🚶',
  bicycle: '🚴',
  metro: '🚇',
  bus: '🚌',
  carpool_4: '🚗👥',
  carpool_2: '🚗',
  rickshaw: '🛺',
  motorcycle: '🏍️',
  car: '🚗'
}

function App() {
  const [locations, setLocations] = useState([])
  const [origin, setOrigin] = useState('')
  const [destination, setDestination] = useState('')
  const [results, setResults] = useState(null)
  const [recommendation, setRecommendation] = useState(null)
  const [loading, setLoading] = useState(false)
  const [userStats, setUserStats] = useState(null)
  const [userId] = useState('demo_user')

  useEffect(() => {
    fetchLocations()
    fetchUserStats()
  }, [])

  const fetchLocations = async () => {
    try {
      const res = await fetch(`${API_URL}/locations`)
      const data = await res.json()
      setLocations(data.locations || [])
    } catch (error) {
      console.error('Error fetching locations:', error)
    }
  }

  const fetchUserStats = async () => {
    try {
      const res = await fetch(`${API_URL}/user/${userId}/stats`)
      const data = await res.json()
      setUserStats(data)
    } catch (error) {
      console.error('Error fetching stats:', error)
    }
  }

  const handleSearch = async (e) => {
    e.preventDefault()
    if (!origin || !destination) return

    setLoading(true)
    try {
      const [routeRes, recRes] = await Promise.all([
        fetch(`${API_URL}/route`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ origin, destination })
        }),
        fetch(`${API_URL}/recommend`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ origin, destination, weather: 'clear' })
        })
      ])

      const routeData = await routeRes.json()
      const recData = await recRes.json()

      setResults(routeData)
      setRecommendation(recData)
    } catch (error) {
      console.error('Error:', error)
    }
    setLoading(false)
  }

  const logTrip = async (mode) => {
    if (!results) return

    try {
      const res = await fetch(`${API_URL}/trip`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: userId,
          mode,
          distance: results.distance_km,
          origin: results.origin,
          destination: results.destination
        })
      })

      const data = await res.json()
      if (data.success) {
        fetchUserStats()
        if (data.new_badges?.length > 0) {
          alert(`🎉 New Badge Earned: ${data.new_badges[0].name}!`)
        }
      }
    } catch (error) {
      console.error('Error logging trip:', error)
    }
  }

  return (
    <div className="app">
      {/* Header */}
      <header className="header">
        <h1>🌱 GreenRoute</h1>
        <p>Choose sustainable transport for Lahore</p>
      </header>

      {/* User Stats */}
      {userStats && userStats.total_trips > 0 && (
        <div className="card">
          <div className="card-header">🏆 Your Impact</div>
          <div className="card-body">
            <div className="impact-highlight">
              <div className="big-number">{userStats.total_emissions_saved_kg}</div>
              <div className="unit">kg CO₂ saved</div>
            </div>
            <div className="stats-grid" style={{ marginTop: '1rem' }}>
              <div className="stat-box">
                <div className="icon">🚶</div>
                <div className="value">{userStats.total_trips}</div>
                <div className="label">Green Trips</div>
              </div>
              <div className="stat-box">
                <div className="icon">🌳</div>
                <div className="value">{userStats.trees_equivalent}</div>
                <div className="label">Trees Equivalent</div>
              </div>
            </div>
            {userStats.badges?.length > 0 && (
              <div style={{ marginTop: '1rem' }}>
                <div style={{ fontSize: '0.85rem', color: '#558b2f', marginBottom: '0.5rem' }}>Badges</div>
                <div className="badges-container">
                  {userStats.badges.map((badge, i) => (
                    <span key={i} className="badge earned">
                      {badge.icon} {badge.name}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Route Search */}
      <div className="card">
        <div className="card-header">📍 Plan Your Route</div>
        <div className="card-body">
          <form className="route-form" onSubmit={handleSearch}>
            <div className="form-group">
              <label>From</label>
              <select value={origin} onChange={(e) => setOrigin(e.target.value)}>
                <option value="">Select origin...</option>
                {locations.map((loc) => (
                  <option key={loc.id} value={loc.id}>{loc.name}</option>
                ))}
              </select>
            </div>
            <div className="form-group">
              <label>To</label>
              <select value={destination} onChange={(e) => setDestination(e.target.value)}>
                <option value="">Select destination...</option>
                {locations.map((loc) => (
                  <option key={loc.id} value={loc.id}>{loc.name}</option>
                ))}
              </select>
            </div>
            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? 'Finding routes...' : 'Compare Options'}
            </button>
          </form>
        </div>
      </div>

      {/* Results */}
      {recommendation && (
        <div className="card">
          <div className="card-header">
            ✅ Recommended: {recommendation.recommended.mode_name}
          </div>
          <div className="card-body">
            <div className="recommendation-message">
              💬 {recommendation.message}
            </div>

            <div className="stats-grid" style={{ marginTop: '1rem' }}>
              <div className="stat-box">
                <div className="icon">🌍</div>
                <div className="value">{recommendation.recommended.emissions_g}g</div>
                <div className="label">CO₂ Emissions</div>
              </div>
              <div className="stat-box">
                <div className="icon">⏱️</div>
                <div className="value">{recommendation.recommended.time_minutes}</div>
                <div className="label">Minutes</div>
              </div>
              <div className="stat-box">
                <div className="icon">💰</div>
                <div className="value">₨{recommendation.recommended.cost_pkr}</div>
                <div className="label">Cost</div>
              </div>
              <div className="stat-box">
                <div className="icon">🔥</div>
                <div className="value">{recommendation.recommended.calories_burned}</div>
                <div className="label">Calories</div>
              </div>
            </div>

            <button
              className="btn btn-primary"
              style={{ width: '100%', marginTop: '1rem' }}
              onClick={() => logTrip(recommendation.recommended.mode)}
            >
              ✓ I took this route!
            </button>
          </div>
        </div>
      )}

      {/* All Options */}
      {results && (
        <div className="card">
          <div className="card-header">
            🚗 All Options ({results.distance_km} km)
          </div>
          <div className="card-body">
            <div className="modes-list">
              {results.comparison.modes.map((mode, idx) => (
                <div
                  key={mode.mode}
                  className={`mode-card ${idx === 0 ? 'recommended' : ''}`}
                  onClick={() => logTrip(mode.mode)}
                  style={{ position: 'relative' }}
                >
                  <span className="mode-icon">{MODE_ICONS[mode.mode]}</span>
                  <div className="mode-info">
                    <div className="mode-name">{mode.mode_name}</div>
                    <div className="mode-details">
                      {mode.time_minutes} min • ₨{mode.cost_pkr}
                    </div>
                    <div className="eco-score-bar">
                      <div
                        className="eco-score-fill"
                        style={{ width: `${mode.eco_score}%` }}
                      />
                    </div>
                  </div>
                  <div className="mode-stats">
                    <div className="mode-emissions">{mode.emissions_g}g</div>
                    {mode.savings_vs_car_percent > 0 && (
                      <div className="mode-savings">
                        -{mode.savings_vs_car_percent}% CO₂
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Footer */}
      <footer className="footer">
        <p>Built by <a href="https://github.com/abdullahasim19">Abdullah Asim</a></p>
        <p>AISS Portfolio • AI for Sustainable Societies</p>
      </footer>
    </div>
  )
}

export default App
