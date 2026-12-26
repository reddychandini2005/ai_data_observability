
import { useCallback, useEffect, useState } from 'react'
import axios from 'axios'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts'
import './App.css'

const API = 'http://127.0.0.1:8000'

function App() {
  const [summary, setSummary] = useState(null)
  const [recordCounts, setRecordCounts] = useState(null)
  const [runs, setRuns] = useState([])
  const [qualityMetrics, setQualityMetrics] = useState([])
  const [qualityIssues, setQualityIssues] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [lastRefreshed, setLastRefreshed] = useState(null)
  const [apiStatus, setApiStatus] = useState('Checking')

  const fetchMonitoringData = useCallback(async () => {
    setRefreshing(true)

    try {
      const [
        summaryResponse,
        runsResponse,
        metricsResponse,
        issuesResponse,
        countsResponse,
      ] = await Promise.all([
        axios.get(`${API}/monitoring/summary`),
        axios.get(`${API}/monitoring/recent-runs?limit=10`),
        axios.get(`${API}/monitoring/quality-metrics`),
        axios.get(`${API}/monitoring/quality-issues`),
        axios.get(`${API}/monitoring/current-record-counts`),
      ])

      setSummary(summaryResponse.data)
      setRuns(runsResponse.data)
      setQualityMetrics(metricsResponse.data)
      setQualityIssues(issuesResponse.data)
      setRecordCounts(countsResponse.data)

      setApiStatus('Connected')
      setLastRefreshed(new Date())
      setError('')
    } catch (err) {
      setApiStatus('Disconnected')
      setError('Unable to connect to the monitoring API.')
      console.error(err)
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }, [])

  useEffect(() => {
    fetchMonitoringData()

    const interval = setInterval(fetchMonitoringData, 30000)

    return () => clearInterval(interval)
  }, [fetchMonitoringData])

  const currentStats = recordCounts
    ? [
        ['Current Customers', recordCounts.customers],
        ['Current Orders', recordCounts.orders],
        ['Current Payments', recordCounts.payments],
        ['Total Current Records', recordCounts.total_records],
      ]
    : []

  const stats = summary
    ? [
        ['Total Pipeline Runs', summary.total_runs],
        ['Successful Pipeline Runs', summary.successful_runs],
        ['Failed Pipeline Runs', summary.failed_runs],
        ['Pipeline Success Rate', `${summary.pipeline_success_rate}%`],
        ['Successful Dataset Runs', summary.successful_dataset_runs],
        ['Failed Dataset Runs', summary.failed_dataset_runs],
        ['Historical Source Records', summary.total_source_records],
        ['Historical Loaded Records', summary.total_loaded_records],
        ['Historical Deleted Records', summary.total_deleted_records],
      ]
    : []

  const latestRunData = runs.length > 0
    ? runs
        .filter((run) => run.run_id === runs[0].run_id)
        .map((run) => ({
          dataset: run.dataset_name,
          source: Number(run.source_records),
          loaded: Number(run.loaded_records),
        }))
    : []

  return (
    <main className="dashboard">
      <header className="header">
        <div>
          <h1>AI Data Observability</h1>
          <p>Data pipeline monitoring and quality management</p>
        </div>

        <div>
          <span
            className="live-status"
            style={{
              color:
                apiStatus === 'Connected'
                  ? '#16a34a'
                  : apiStatus === 'Disconnected'
                    ? '#dc2626'
                    : '#d97706',
            }}
          >
            ● {apiStatus === 'Connected'
              ? 'API Connected'
              : apiStatus === 'Disconnected'
                ? 'API Disconnected'
                : 'Checking API'}
          </span>

          <button
            onClick={fetchMonitoringData}
            disabled={refreshing}
            style={{
              marginLeft: '15px',
              padding: '10px 16px',
              border: 'none',
              borderRadius: '6px',
              background: refreshing ? '#94a3b8' : '#2563eb',
              color: 'white',
              cursor: refreshing ? 'not-allowed' : 'pointer',
            }}
          >
            {refreshing ? 'Refreshing...' : '↻ Refresh Now'}
          </button>
        </div>
      </header>

      {lastRefreshed && (
        <p>
          Last refreshed: {lastRefreshed.toLocaleTimeString()}
        </p>
      )}

      {loading && <p>Loading monitoring data...</p>}
      {error && <p className="error">{error}</p>}

      {summary && (
        <>
          <section className="table-section">
            <h2>Current Database Records</h2>

            <div className="stats-grid">
              {currentStats.map(([label, value]) => (
                <article className="stat-card" key={label}>
                  <p>{label}</p>
                  <h2>{Number(value).toLocaleString()}</h2>
                </article>
              ))}
            </div>
          </section>

          <section className="stats-grid">
            {stats.map(([label, value]) => (
              <article className="stat-card" key={label}>
                <p>{label}</p>
                <h2>
                  {typeof value === 'number'
                    ? value.toLocaleString()
                    : value}
                </h2>
              </article>
            ))}
          </section>

          <section className="chart-section">
            <h2>Latest Ingestion Run</h2>

            {latestRunData.length > 0 ? (
              <ResponsiveContainer width="100%" height={320}>
                <BarChart data={latestRunData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="dataset" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Bar
                    dataKey="source"
                    name="Source Records"
                    fill="#6366f1"
                  />
                  <Bar
                    dataKey="loaded"
                    name="Loaded Records"
                    fill="#16a34a"
                  />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <p>No ingestion data available.</p>
            )}
          </section>

          <section className="table-section">
            <h2>Data Quality Overview</h2>

            <div className="table-wrapper">
              <table>
                <thead>
                  <tr>
                    <th>Dataset</th>
                    <th>Total Records</th>
                    <th>Completeness</th>
                    <th>Uniqueness</th>
                    <th>Validity</th>
                    <th>Consistency</th>
                  </tr>
                </thead>

                <tbody>
                  {qualityMetrics.map((metric) => (
                    <tr key={metric.dataset}>
                      <td>{metric.dataset}</td>
                      <td>
                        {Number(metric.total_records).toLocaleString()}
                      </td>
                      <td>{metric.completeness_pct}%</td>
                      <td>{metric.uniqueness_pct}%</td>
                      <td>{metric.validity_pct}%</td>
                      <td>
                        {metric.consistency_pct === null
                          ? 'N/A'
                          : `${metric.consistency_pct}%`}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="table-section issues-section">
            <h2>Data Quality Issues</h2>

            <p>
              Total warnings: <strong>{qualityIssues.length}</strong>
            </p>

            {qualityIssues.length > 0 ? (
              <div className="table-wrapper">
                <table>
                  <thead>
                    <tr>
                      <th>Dataset</th>
                      <th>Rule ID</th>
                      <th>Severity</th>
                      <th>Payment Type</th>
                      <th>Actual Value</th>
                      <th>Payment Value</th>
                      <th>Message</th>
                    </tr>
                  </thead>

                  <tbody>
                    {qualityIssues.map((issue, index) => (
                      <tr key={`${issue.record_identifier}-${index}`}>
                        <td>{issue.dataset}</td>
                        <td>{issue.rule_id}</td>
                        <td>
                          <span className="warning-status">
                            {issue.severity}
                          </span>
                        </td>
                        <td>{issue.payment_type}</td>
                        <td>{issue.actual_value}</td>
                        <td>{issue.payment_value}</td>
                        <td>{issue.message}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p>No quality issues found.</p>
            )}
          </section>

          <section className="table-section">
            <h2>Recent Ingestion Runs</h2>

            <div className="table-wrapper">
              <table>
                <thead>
                  <tr>
                    <th>Dataset</th>
                    <th>Source Records</th>
                    <th>Loaded Records</th>
                    <th>Deleted Records</th>
                    <th>Status</th>
                    <th>Duration (s)</th>
                  </tr>
                </thead>

                <tbody>
                  {runs.map((run, index) => (
                    <tr
                      key={`${run.run_id}-${run.dataset_name}-${index}`}
                    >
                      <td>{run.dataset_name}</td>
                      <td>
                        {Number(run.source_records).toLocaleString()}
                      </td>
                      <td>
                        {Number(run.loaded_records).toLocaleString()}
                      </td>
                      <td>
                        {Number(run.deleted_records).toLocaleString()}
                      </td>
                      <td>
                        <span className="status">{run.status}</span>
                      </td>
                      <td>
                        {Number(run.duration_seconds).toFixed(2)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </main>
  )
}

export default App
