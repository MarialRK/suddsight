import React, { useState, useEffect } from 'react'
import { MapContainer, TileLayer, CircleMarker, Popup } from 'react-leaflet'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts'
import { Droplets, TrendingUp, AlertTriangle, CheckCircle, Waves, Compass, ShieldAlert, FileDown } from 'lucide-react'
import jsPDF from 'jspdf'
import { getCounties, predict, getHistory } from './api'
import 'leaflet/dist/leaflet.css'
import PrivacyPolicy from './PrivacyPolicy'

const COUNTY_COORDS = {
  "Bor South": [6.21, 31.56], "Twic East": [7.17, 31.41], "Duk": [7.80, 31.45],
  "Fangak": [9.07, 30.88], "Panyijiar": [8.15, 29.90], "Mayendit": [8.55, 29.75],
  "Leer": [8.30, 30.15], "Baliet": [9.35, 31.95], "Panyikang": [9.75, 31.75],
  "Malakal": [9.53, 31.66]
}

function riskColor(prob) {
  if (prob > 0.6) return '#ef4444'
  if (prob > 0.3) return '#f59e0b'
  return '#22c55e'
}

function buildAdvisory(result, county) {
  const wetSeason = county.wet_season === 1
  const level = result.risk_level
  let horizon, action, upstream

  if (level === 'HIGH') {
    horizon = "Conditions align with patterns that historically preceded flooding within SuddSight's 14-day early-warning window."
    action = "Anticipatory action is warranted now, not after visible flooding begins."
  } else if (level === 'MEDIUM') {
    horizon = "Risk is elevated but not acute. Conditions should be monitored closely over the coming 14 days as rainfall accumulates."
    action = "No immediate evacuation trigger, but pre-positioning of supplies is a reasonable precaution."
  } else {
    horizon = "No indicators currently suggest flood onset within the 14-day horizon."
    action = "Routine monitoring is sufficient at this time."
  }

  upstream = wetSeason
    ? "This is within the May-October wet season, when both local rainfall and Lake Victoria's seasonal outflow historically compound flood risk in the Sudd."
    : "Outside peak wet season, but the Sudd remains sensitive to upstream conditions - Lake Victoria flood pulses can take over a year to reach South Sudan, so dry-season complacency can be misleading."

  return { horizon, action, upstream }
}

function generatePDF(result, advisory, county) {
  const doc = new jsPDF()
  const pageWidth = doc.internal.pageSize.getWidth()
  let y = 20

  doc.setFillColor(14, 165, 233)
  doc.rect(0, 0, pageWidth, 32, 'F')
  doc.setTextColor(255, 255, 255)
  doc.setFontSize(20)
  doc.setFont(undefined, 'bold')
  doc.text('SuddSight', 15, 15)
  doc.setFontSize(9)
  doc.setFont(undefined, 'normal')
  doc.text('Interpretable Flood-Risk Intelligence for the Sudd Wetland, South Sudan', 15, 23)

  y = 45
  doc.setTextColor(20, 20, 20)
  doc.setFontSize(16)
  doc.setFont(undefined, 'bold')
  doc.text(`Flood Risk Assessment: ${result.county}`, 15, y)
  y += 6
  doc.setFontSize(10)
  doc.setFont(undefined, 'normal')
  doc.setTextColor(100, 100, 100)
  doc.text(`Generated: ${new Date().toLocaleString()}`, 15, y)

  y += 14
  const riskRGB = result.risk_level === 'HIGH' ? [239, 68, 68] : result.risk_level === 'MEDIUM' ? [245, 158, 11] : [34, 197, 94]
  doc.setFillColor(...riskRGB)
  doc.roundedRect(15, y, pageWidth - 30, 22, 3, 3, 'F')
  doc.setTextColor(255, 255, 255)
  doc.setFontSize(14)
  doc.setFont(undefined, 'bold')
  doc.text(`${result.risk_level} RISK  —  ${(result.flood_probability * 100).toFixed(1)}% flood probability`, 20, y + 14)

  y += 34
  doc.setTextColor(20, 20, 20)
  doc.setFontSize(12)
  doc.setFont(undefined, 'bold')
  doc.text('SuddSight Advisory', 15, y)
  y += 7
  doc.setFontSize(10)
  doc.setFont(undefined, 'normal')
  const horizonLines = doc.splitTextToSize(advisory.horizon, pageWidth - 30)
  doc.text(horizonLines, 15, y)
  y += horizonLines.length * 5 + 3
  const actionLines = doc.splitTextToSize(`Action: ${advisory.action}`, pageWidth - 30)
  doc.text(actionLines, 15, y)
  y += actionLines.length * 5 + 3
  doc.setTextColor(90, 90, 90)
  const upstreamLines = doc.splitTextToSize(`Upstream context: ${advisory.upstream}`, pageWidth - 30)
  doc.text(upstreamLines, 15, y)
  y += upstreamLines.length * 5 + 10

  doc.setTextColor(20, 20, 20)
  doc.setFontSize(12)
  doc.setFont(undefined, 'bold')
  doc.text('Model Explanation (SHAP)', 15, y)
  y += 8
  doc.setFontSize(9)
  doc.setFont(undefined, 'normal')
  result.explanation.forEach(e => {
    const dir = e.impact > 0 ? 'increases' : 'decreases'
    doc.setTextColor(e.impact > 0 ? 200 : 34, e.impact > 0 ? 40 : 140, e.impact > 0 ? 40 : 70)
    doc.text(`${e.feature}: ${e.value.toFixed(2)} (${dir} risk by ${Math.abs(e.impact).toFixed(3)})`, 18, y)
    y += 6
  })

  y += 8
  if (result.risk_level === 'HIGH') {
    doc.setTextColor(20, 20, 20)
    doc.setFontSize(12)
    doc.setFont(undefined, 'bold')
    doc.text('Recommended Actions', 15, y)
    y += 7
    doc.setFontSize(9)
    doc.setFont(undefined, 'normal')
    const actions = [
      'Alert county-level disaster focal points and local authorities',
      'Begin livestock relocation to higher ground',
      'Pre-position emergency food and medical supplies',
      'Prepare evacuation routes for at-risk households'
    ]
    actions.forEach(a => { doc.text(`- ${a}`, 18, y); y += 6 })
    y += 6
  }

  doc.setDrawColor(200, 200, 200)
  doc.line(15, y, pageWidth - 15, y)
  y += 7
  doc.setFontSize(8)
  doc.setTextColor(120, 120, 120)
  const notice = 'Responsible use notice: SuddSight is a decision-support tool, not a replacement for expert judgment. Predictions carry uncertainty. Final evacuation and response decisions remain under the authority of the Relief and Rehabilitation Commission and humanitarian partners.'
  doc.text(doc.splitTextToSize(notice, pageWidth - 30), 15, y)
  y += 20
  doc.text('SuddSight - BSc Software Engineering Capstone - Daniel Marial Reng Kudum', 15, y)

  doc.save(`SuddSight_${county.county.replace(' ', '_')}_${new Date().toISOString().slice(0,10)}.pdf`)
}

export default function App() {
  const [counties, setCounties] = useState([])
  const [selected, setSelected] = useState(null)
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [history, setHistory] = useState([])
  const [showPrivacy, setShowPrivacy] = useState(false)

  useEffect(() => {
    getCounties().then(setCounties).catch(() => setError('Could not reach SuddSight API. Is the backend running on port 8000?'))
  }, [])

  useEffect(() => {
    getHistory().then(setHistory).catch(() => {})
  }, [result])

  const handlePredict = async (county) => {
    setLoading(true)
    setSelected(county)
    setError(null)
    try {
      const data = await predict({
        county: county.county,
        rainfall_mm: county.rainfall_mm,
        rainfall_60d_cumulative: county.rainfall_60d_cumulative,
        ndvi_lag1: county.ndvi_lag1,
        elevation_m: county.elevation_m,
        dist_to_flood_history_km: county.dist_to_flood_history_km,
        wet_season: county.wet_season
      })
      setResult(data)
    } catch (e) {
      setError('Prediction failed. Check the API is running.')
    }
    setLoading(false)
  }

  const advisory = result && selected ? buildAdvisory(result, selected) : null

  return (
    <div style={{ minHeight: '100vh', padding: '28px 32px', maxWidth: '1280px', margin: '0 auto' }}>
      <header style={{ display: 'flex', alignItems: 'center', gap: '16px', marginBottom: '36px' }}>
        <div style={{
          width: '56px', height: '56px', borderRadius: '16px',
          background: 'linear-gradient(135deg, #0ea5e9, #0369a1)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          boxShadow: '0 8px 20px rgba(14,165,233,0.35)'
        }}>
          <Waves size={30} color="#fff" />
        </div>
        <div>
          <h1 style={{ fontSize: '30px', fontWeight: 800, color: '#f8fafc', letterSpacing: '-0.5px' }}>SuddSight</h1>
          <p style={{ fontSize: '14px', color: '#94a3b8' }}>Interpretable Flood-Risk Intelligence for the Sudd Wetland, South Sudan</p>
          <p style={{ fontSize: '11px', color: '#475569', marginTop: '3px', letterSpacing: '0.3px' }}>DECISION-SUPPORT FOR RRC - WFP - UNICEF - IFRC — REAL SATELLITE DATA — 14-DAY EARLY WARNING</p>
        </div>
      </header>

      {error && (
        <div className="card" style={{ background: '#7f1d1d55', color: '#fecaca', padding: '14px 18px', marginBottom: '24px' }}>
          {error}
        </div>
      )}

      <div style={{ display: 'grid', gridTemplateColumns: '1.1fr 1fr', gap: '24px' }}>
        <div>
          <div className="card" style={{ overflow: 'hidden', marginBottom: '16px' }}>
            <MapContainer center={[8.0, 31.0]} zoom={7} style={{ height: '400px', width: '100%' }}>
              <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" attribution="&copy; OpenStreetMap contributors" />
              {counties.map(c => (
                <CircleMarker
                  key={c.county}
                  center={COUNTY_COORDS[c.county] || [8, 31]}
                  radius={11}
                  pathOptions={{ color: '#38bdf8', fillColor: '#38bdf8', fillOpacity: 0.65, weight: 2 }}
                  eventHandlers={{ click: () => handlePredict(c) }}
                >
                  <Popup>{c.county}, {c.state}</Popup>
                </CircleMarker>
              ))}
            </MapContainer>
          </div>

          <div className="card" style={{ padding: '18px' }}>
            <h3 style={{ fontSize: '13px', color: '#94a3b8', marginBottom: '14px', textTransform: 'uppercase', letterSpacing: '0.8px', fontWeight: 600 }}>
              Select a county
            </h3>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '8px' }}>
              {counties.map(c => (
                <button
                  key={c.county}
                  onClick={() => handlePredict(c)}
                  style={{
                    padding: '11px', borderRadius: '10px', border: selected?.county === c.county ? '2px solid #38bdf8' : '1px solid #1c3a56',
                    background: selected?.county === c.county ? 'linear-gradient(135deg, #164865, #0d2b45)' : '#0a1929', color: '#e2e8f0',
                    cursor: 'pointer', fontSize: '13px', fontWeight: 500
                  }}
                >
                  {c.county}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="card" style={{ padding: '26px' }}>
          {!result && !loading && (
            <div style={{ textAlign: 'center', color: '#64748b', paddingTop: '110px' }}>
              <Droplets size={48} style={{ opacity: 0.35, marginBottom: '14px' }} />
              <p>Click a county on the map or list to see its flood-risk intelligence</p>
            </div>
          )}

          {loading && <p style={{ color: '#94a3b8' }}>Analyzing satellite indicators...</p>}

          {result && !loading && (
            <div>
              <h2 style={{ fontSize: '22px', fontWeight: 700, marginBottom: '2px' }}>{result.county}</h2>
              <p style={{ color: '#64748b', fontSize: '13px', marginBottom: '18px' }}>Latest available satellite-derived conditions</p>

              <div style={{
                display: 'flex', alignItems: 'center', gap: '16px', padding: '20px',
                background: riskColor(result.flood_probability) + '1c', borderRadius: '14px',
                border: `1px solid ${riskColor(result.flood_probability)}55`, marginBottom: '20px'
              }}>
                {result.risk_level === 'HIGH' ? <AlertTriangle size={32} color={riskColor(result.flood_probability)} /> : <CheckCircle size={32} color={riskColor(result.flood_probability)} />}
                <div>
                  <div style={{ fontSize: '24px', fontWeight: 800, color: riskColor(result.flood_probability), letterSpacing: '-0.3px' }}>
                    {result.risk_level} RISK
                  </div>
                  <div style={{ color: '#94a3b8', fontSize: '14px' }}>
                    {(result.flood_probability * 100).toFixed(1)}% flood probability
                  </div>
                </div>
              </div>

              {advisory && (
                <div style={{ background: '#0a1929', border: '1px solid #1c3a56', borderRadius: '14px', padding: '16px', marginBottom: '20px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '10px' }}>
                    <Compass size={16} color="#38bdf8" />
                    <span style={{ fontSize: '13px', fontWeight: 700, color: '#38bdf8', letterSpacing: '0.3px' }}>SUDDSIGHT ADVISORY</span>
                  </div>
                  <p style={{ fontSize: '13px', color: '#e2e8f0', lineHeight: '1.6', marginBottom: '8px' }}>{advisory.horizon}</p>
                  <p style={{ fontSize: '13px', color: '#cbd5e1', lineHeight: '1.6', marginBottom: '8px' }}><strong>Action:</strong> {advisory.action}</p>
                  <p style={{ fontSize: '12px', color: '#64748b', lineHeight: '1.6', borderTop: '1px solid #1c3a56', paddingTop: '8px', marginTop: '4px' }}>
                    <strong style={{ color: '#94a3b8' }}>Upstream context:</strong> {advisory.upstream}
                  </p>
                </div>
              )}

              <h3 style={{ fontSize: '13px', color: '#94a3b8', marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '6px', fontWeight: 600, letterSpacing: '0.3px' }}>
                <TrendingUp size={16} /> WHY THIS PREDICTION? (SHAP EXPLANATION)
              </h3>
              <ResponsiveContainer width="100%" height={210}>
                <BarChart data={result.explanation} layout="vertical" margin={{ left: 20 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1c3a56" />
                  <XAxis type="number" stroke="#64748b" fontSize={11} />
                  <YAxis type="category" dataKey="feature" stroke="#64748b" fontSize={11} width={140} />
                  <Tooltip contentStyle={{ background: '#0f2438', border: '1px solid #1c3a56', borderRadius: '8px' }} />
                  <Bar dataKey="impact" radius={[0, 4, 4, 0]}>
                    {result.explanation.map((entry, i) => (
                      <Cell key={i} fill={entry.impact > 0 ? '#ef4444' : '#22c55e'} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
              <p style={{ fontSize: '12px', color: '#64748b', marginTop: '10px', marginBottom: '20px' }}>
                Red bars increase flood risk, green bars decrease it - based on real satellite data (CHIRPS, MODIS, SRTM) and historical flood records (OCHA).
              </p>

              {result.risk_level === 'HIGH' && (
                <div style={{ background: '#7f1d1d33', border: '1px solid #ef444455', borderRadius: '14px', padding: '16px', marginBottom: '16px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '10px' }}>
                    <ShieldAlert size={16} color="#fca5a5" />
                    <span style={{ fontSize: '13px', fontWeight: 700, color: '#fca5a5' }}>RECOMMENDED ACTIONS</span>
                  </div>
                  <ul style={{ fontSize: '12px', color: '#cbd5e1', margin: 0, paddingLeft: '18px', lineHeight: '1.7' }}>
                    <li>Alert county-level disaster focal points and local authorities</li>
                    <li>Begin livestock relocation to higher ground</li>
                    <li>Pre-position emergency food and medical supplies</li>
                    <li>Prepare evacuation routes for at-risk households</li>
                  </ul>
                </div>
              )}

              <div style={{ background: '#0a1929', border: '1px solid #1c3a56', borderRadius: '12px', padding: '13px', fontSize: '11px', color: '#64748b', lineHeight: '1.6' }}>
                <strong style={{ color: '#94a3b8' }}>Responsible use notice:</strong> SuddSight is a decision-support tool, not a replacement for expert judgment. Predictions carry uncertainty - final evacuation and response decisions remain under the authority of the Relief and Rehabilitation Commission and humanitarian partners.
              </div>

              <button
                onClick={() => generatePDF(result, advisory, selected)}
                style={{
                  width: '100%', marginTop: '14px', padding: '13px', borderRadius: '10px',
                  border: 'none', background: 'linear-gradient(135deg, #0ea5e9, #0369a1)', color: '#fff',
                  fontSize: '13px', fontWeight: 700, cursor: 'pointer',
                  display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px',
                  boxShadow: '0 6px 18px rgba(14,165,233,0.3)'
                }}
              >
                <FileDown size={16} /> Download PDF Situation Report
              </button>
            </div>
          )}
        </div>
      </div>

      {history.length > 0 && (
        <div className="card" style={{ padding: '22px', marginTop: '24px' }}>
          <h3 style={{ fontSize: '13px', color: '#94a3b8', marginBottom: '14px', textTransform: 'uppercase', letterSpacing: '0.8px', fontWeight: 600 }}>
            Recent Risk Assessments - Live Activity Log
          </h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            {history.slice(0, 8).map((h) => (
              <div key={h.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '10px 14px', background: '#0a1929', borderRadius: '10px', fontSize: '13px' }}>
                <span style={{ color: '#e2e8f0', fontWeight: 500 }}>{h.county}</span>
                <span style={{ color: riskColor(h.flood_probability), fontWeight: 700 }}>{(h.flood_probability * 100).toFixed(1)}%</span>
                <span style={{ color: '#64748b', fontSize: '11px' }}>{new Date(h.timestamp).toLocaleString()}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      <footer style={{ textAlign: 'center', color: '#475569', fontSize: '12px', marginTop: '44px', paddingBottom: '20px' }}>
        SuddSight - BSc Software Engineering Capstone - Daniel Marial Reng Kudum - Real satellite data, real ML, real explanations
        <div style={{ marginTop: '10px' }}>
          <button
            onClick={() => setShowPrivacy(true)}
            style={{ background: 'none', border: 'none', color: '#38bdf8', cursor: 'pointer', textDecoration: 'underline', fontSize: '12px', padding: 0 }}
          >
            Privacy Policy & Responsible Use Notice
          </button>
        </div>
      </footer>

      {showPrivacy && <PrivacyPolicy onClose={() => setShowPrivacy(false)} />}
    </div>
  )
}