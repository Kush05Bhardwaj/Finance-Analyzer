'use client';

import { useEffect, useState } from 'react';

interface AnalysisData {
  status: string;
  summary: {
    total_transactions: number;
    total_spent: number;
    total_received: number;
    net_flow: number;
    date_range: {
      start: string;
      end: string;
      days: number;
    };
  };
  breakdown: {
    by_month: Record<string, number>;
  };
  top_merchants: Record<string, number>;
}

interface ClusterData {
  status: string;
  total_clusters: number;
  clusters: Record<string, {
    months: string[];
    count: number;
    metrics: {
      avg_net_flow: number;
      avg_transactions: number;
      avg_unique_merchants: number;
      debit_credit_ratio: number;
    };
  }>;
}

interface ForecastData {
  status: string;
  model_info: {
    type: string;
    lookback_months: number;
    confidence: string;
  };
  historical_data: {
    months: string[];
    values: number[];
  };
  forecast: {
    predicted_next_month: number;
    trend: string;
    interpretation: string;
  };
}

export default function Home() {
  const [analysis, setAnalysis] = useState<AnalysisData | null>(null);
  const [clusters, setClusters] = useState<ClusterData | null>(null);
  const [forecast, setForecast] = useState<ForecastData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const API_BASE = 'http://localhost:8000';

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    
    try {
      const [analysisRes, clustersRes, forecastRes] = await Promise.all([
        fetch(`${API_BASE}/api/analyze`),
        fetch(`${API_BASE}/api/clusters`),
        fetch(`${API_BASE}/api/forecast`)
      ]);

      if (!analysisRes.ok || !clustersRes.ok || !forecastRes.ok) {
        throw new Error('Failed to fetch data from API');
      }

      const [analysisData, clustersData, forecastData] = await Promise.all([
        analysisRes.json(),
        clustersRes.json(),
        forecastRes.json()
      ]);

      setAnalysis(analysisData);
      setClusters(clustersData);
      setForecast(forecastData);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred');
    } finally {
      setLoading(false);
    }
  };

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR',
      maximumFractionDigits: 0
    }).format(amount);
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-indigo-100">
        <div className="text-center">
          <div className="animate-spin rounded-full h-16 w-16 border-b-4 border-indigo-600 mx-auto"></div>
          <p className="mt-4 text-gray-600 text-lg">Loading your financial insights...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-red-50 to-pink-100">
        <div className="bg-white p-8 rounded-lg shadow-xl max-w-md">
          <div className="text-red-600 text-6xl mb-4">⚠️</div>
          <h2 className="text-2xl font-bold text-gray-800 mb-2">Error Loading Data</h2>
          <p className="text-gray-600 mb-4">{error}</p>
          <p className="text-sm text-gray-500 mb-4">Make sure the API server is running at http://localhost:8000</p>
          <button 
            onClick={fetchData}
            className="w-full bg-indigo-600 text-white px-4 py-2 rounded-lg hover:bg-indigo-700 transition"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50">
      {/* Header */}
      <header className="bg-white shadow-md">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">💰 Finance Analyzer</h1>
              <p className="text-gray-600 mt-1">ML-Powered Financial Insights</p>
            </div>
            <button 
              onClick={fetchData}
              className="bg-indigo-600 text-white px-6 py-2 rounded-lg hover:bg-indigo-700 transition flex items-center gap-2"
            >
              <span>🔄</span> Refresh
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Summary Cards */}
        {analysis && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
            <div className="bg-white rounded-xl shadow-lg p-6 border-l-4 border-blue-500">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-gray-600 text-sm font-medium">Total Transactions</p>
                  <p className="text-3xl font-bold text-gray-900 mt-2">
                    {analysis.summary.total_transactions}
                  </p>
                </div>
                <div className="text-4xl">📊</div>
              </div>
              <p className="text-xs text-gray-500 mt-4">
                {analysis.summary.date_range.days} days
              </p>
            </div>

            <div className="bg-white rounded-xl shadow-lg p-6 border-l-4 border-red-500">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-gray-600 text-sm font-medium">Total Spent</p>
                  <p className="text-2xl font-bold text-red-600 mt-2">
                    {formatCurrency(analysis.summary.total_spent)}
                  </p>
                </div>
                <div className="text-4xl">💸</div>
              </div>
              <p className="text-xs text-gray-500 mt-4">Debits</p>
            </div>

            <div className="bg-white rounded-xl shadow-lg p-6 border-l-4 border-green-500">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-gray-600 text-sm font-medium">Total Received</p>
                  <p className="text-2xl font-bold text-green-600 mt-2">
                    {formatCurrency(analysis.summary.total_received)}
                  </p>
                </div>
                <div className="text-4xl">💰</div>
              </div>
              <p className="text-xs text-gray-500 mt-4">Credits</p>
            </div>

            <div className={`bg-white rounded-xl shadow-lg p-6 border-l-4 ${
              analysis.summary.net_flow >= 0 ? 'border-green-500' : 'border-red-500'
            }`}>
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-gray-600 text-sm font-medium">Net Flow</p>
                  <p className={`text-2xl font-bold mt-2 ${
                    analysis.summary.net_flow >= 0 ? 'text-green-600' : 'text-red-600'
                  }`}>
                    {formatCurrency(analysis.summary.net_flow)}
                  </p>
                </div>
                <div className="text-4xl">
                  {analysis.summary.net_flow >= 0 ? '📈' : '📉'}
                </div>
              </div>
              <p className="text-xs text-gray-500 mt-4">
                {analysis.summary.net_flow >= 0 ? 'Surplus' : 'Deficit'}
              </p>
            </div>
          </div>
        )}

        {/* Forecast Section */}
        {forecast && (
          <div className="bg-gradient-to-r from-purple-500 to-indigo-600 rounded-xl shadow-xl p-8 mb-8 text-white">
            <div className="flex items-center justify-between mb-6">
              <div>
                <h2 className="text-2xl font-bold">🔮 Next Month Forecast</h2>
                <p className="text-purple-100 mt-1">{forecast.model_info.type} Model</p>
              </div>
              <div className="bg-white/20 px-4 py-2 rounded-lg">
                <span className="text-sm">Confidence: {forecast.model_info.confidence}</span>
              </div>
            </div>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="bg-white/10 backdrop-blur-sm rounded-lg p-6">
                <h3 className="text-lg font-semibold mb-4">Historical Trend</h3>
                <div className="space-y-3">
                  {forecast.historical_data.months.map((month, idx) => (
                    <div key={month} className="flex justify-between items-center">
                      <span className="text-purple-100">{month}</span>
                      <span className={`font-bold ${
                        forecast.historical_data.values[idx] >= 0 ? 'text-green-300' : 'text-red-300'
                      }`}>
                        {formatCurrency(forecast.historical_data.values[idx])}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="bg-white/10 backdrop-blur-sm rounded-lg p-6">
                <h3 className="text-lg font-semibold mb-4">Prediction</h3>
                <div className="text-center">
                  <div className="text-5xl font-bold mb-3">
                    {formatCurrency(forecast.forecast.predicted_next_month)}
                  </div>
                  <div className={`inline-block px-4 py-2 rounded-full text-sm font-semibold ${
                    forecast.forecast.trend === 'surplus' 
                      ? 'bg-green-400 text-green-900'
                      : forecast.forecast.trend === 'deficit'
                      ? 'bg-red-400 text-red-900'
                      : 'bg-yellow-400 text-yellow-900'
                  }`}>
                    {forecast.forecast.trend.toUpperCase()}
                  </div>
                  <p className="text-purple-100 mt-4 text-sm">
                    {forecast.forecast.interpretation}
                  </p>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Spending Patterns */}
        {clusters && (
          <div className="bg-white rounded-xl shadow-lg p-8 mb-8">
            <h2 className="text-2xl font-bold text-gray-900 mb-6">🎯 Spending Patterns</h2>
            <p className="text-gray-600 mb-6">
              {clusters.total_clusters} distinct behavioral patterns identified using K-Means clustering
            </p>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {Object.entries(clusters.clusters).map(([key, cluster]) => (
                <div key={key} className="border-2 border-gray-200 rounded-lg p-6 hover:border-indigo-400 transition">
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="text-lg font-semibold text-gray-900">
                      {key.replace('_', ' ').toUpperCase()}
                    </h3>
                    <span className="bg-indigo-100 text-indigo-800 px-3 py-1 rounded-full text-sm font-medium">
                      {cluster.count} months
                    </span>
                  </div>
                  
                  <div className="space-y-2 mb-4">
                    <div className="flex justify-between text-sm">
                      <span className="text-gray-600">Months:</span>
                      <span className="font-medium text-gray-900">
                        {cluster.months.join(', ')}
                      </span>
                    </div>
                    <div className="flex justify-between text-sm">
                      <span className="text-gray-600">Avg Net Flow:</span>
                      <span className={`font-bold ${
                        cluster.metrics.avg_net_flow >= 0 ? 'text-green-600' : 'text-red-600'
                      }`}>
                        {formatCurrency(cluster.metrics.avg_net_flow)}
                      </span>
                    </div>
                    <div className="flex justify-between text-sm">
                      <span className="text-gray-600">Avg Transactions:</span>
                      <span className="font-medium text-gray-900">
                        {cluster.metrics.avg_transactions.toFixed(0)}
                      </span>
                    </div>
                    <div className="flex justify-between text-sm">
                      <span className="text-gray-600">D/C Ratio:</span>
                      <span className="font-medium text-gray-900">
                        {cluster.metrics.debit_credit_ratio.toFixed(2)}
                      </span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Monthly Breakdown */}
        {analysis && (
          <div className="bg-white rounded-xl shadow-lg p-8">
            <h2 className="text-2xl font-bold text-gray-900 mb-6">📅 Monthly Breakdown</h2>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b-2 border-gray-200">
                    <th className="text-left py-3 px-4 text-gray-600 font-semibold">Month</th>
                    <th className="text-right py-3 px-4 text-gray-600 font-semibold">Net Flow</th>
                    <th className="text-right py-3 px-4 text-gray-600 font-semibold">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(analysis.breakdown.by_month)
                    .filter(([month]) => month !== 'NaT')
                    .sort(([a], [b]) => a.localeCompare(b))
                    .map(([month, amount]) => (
                    <tr key={month} className="border-b border-gray-100 hover:bg-gray-50">
                      <td className="py-3 px-4 font-medium text-gray-900">{month}</td>
                      <td className={`py-3 px-4 text-right font-bold ${
                        amount >= 0 ? 'text-green-600' : 'text-red-600'
                      }`}>
                        {formatCurrency(amount)}
                      </td>
                      <td className="py-3 px-4 text-right">
                        <span className={`inline-block px-3 py-1 rounded-full text-xs font-semibold ${
                          amount >= 0 
                            ? 'bg-green-100 text-green-800'
                            : 'bg-red-100 text-red-800'
                        }`}>
                          {amount >= 0 ? '📈 Surplus' : '📉 Deficit'}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </main>

      {/* Footer */}
      <footer className="bg-white border-t border-gray-200 mt-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <p className="text-center text-gray-600">
            Powered by Machine Learning • FastAPI Backend • Next.js Frontend
          </p>
        </div>
      </footer>
    </div>
  );
}
