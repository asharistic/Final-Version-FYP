import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { ArrowLeft, BarChart3 } from 'lucide-react'
import { voteAPI } from '../services/api'
import './Results.css'

function Results() {
  const [results, setResults] = useState({ results: [], total_votes: 0 })
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadResults()
  }, [])

  const loadResults = async () => {
    try {
      const res = await voteAPI.getResults()
      setResults(res.data)
    } catch (error) {
      console.error('Failed to load results:', error)
    } finally {
      setLoading(false)
    }
  }

  if (loading) return <div className="results-loading">Loading results...</div>

  const totalVotes = results.total_votes || 0
  const resultsList = results.results || []

  return (
    <div className="results-page">
      <div className="animated-background"></div>
      <div className="container">
        <Link to="/" className="go-back-btn">
          <ArrowLeft size={18} /> Go Back to Home
        </Link>
        <div className="results-section">
          <h2><BarChart3 size={32} /> Voting Results</h2>
          <p>View the current voting results. All votes are stored on the blockchain.</p>

          <div className="results-card card glass-card">
            <div className="results-header">
              <h3>Total Votes: {totalVotes}</h3>
            </div>
            <div className="results-list">
              {resultsList.length === 0 ? (
                <p className="no-results">No votes cast yet.</p>
              ) : (
                resultsList.map((result, index) => {
                  const percentage = totalVotes > 0
                    ? ((result.votes / totalVotes) * 100).toFixed(1)
                    : 0
                  return (
                    <div key={result.candidate_id} className="result-item">
                      <div className="result-header">
                        <span className="result-rank">#{index + 1}</span>
                        <span className="result-name">{result.name}</span>
                        <span className="result-votes">{result.votes} votes</span>
                      </div>
                      <div className="result-bar">
                        <div
                          className="result-bar-fill"
                          style={{ width: `${percentage}%` }}
                        ></div>
                      </div>
                      <div className="result-percentage">{percentage}%</div>
                    </div>
                  )
                })
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default Results
