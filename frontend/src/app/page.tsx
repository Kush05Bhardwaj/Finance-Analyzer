'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import {
  Activity,
  ArrowDownLeft,
  ArrowUpRight,
  Bell,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  CircleHelp,
  CreditCard,
  Download,
  FileUp,
  Filter,
  LayoutDashboard,
  MoreHorizontal,
  RefreshCw,
  Search,
  Settings2,
  ShieldCheck,
  Sparkles,
  Wallet,
  X,
} from 'lucide-react';

interface MerchantDetail {
  merchant: string;
  count: number;
  total_spent: number;
}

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
    by_category: Record<string, number>;
    spending_by_category?: Record<string, number>;
    by_month: Record<string, number>;
  };
  top_merchants: Record<string, number>;
  merchant_details?: MerchantDetail[];
}

interface ClusterData {
  status: string;
  total_clusters: number;
  clusters: Record<
    string,
    {
      label?: string;
      months: string[];
      count: number;
      metrics: {
        avg_net_flow: number;
        avg_transactions: number;
        avg_unique_merchants: number;
        debit_credit_ratio: number;
      };
    }
  >;
}

interface ForecastData {
  status: string;
  model_info: {
    type: string;
    lookback_months: number;
    confidence: string;
    mae?: number;
  };
  historical_data: {
    months: string[];
    values: number[];
  };
  forecast: {
    predicted_next_month: number;
    range_low?: number;
    range_high?: number;
    trend: string;
    interpretation: string;
  };
}

interface TransactionItem {
  date: string;
  merchant: string;
  description: string;
  amount: number;
  category: string;
}

interface UploadPipelineSummary {
  transactions_processed: number;
  months_aggregated: number;
  clusters_created: number;
  forecast_model: {
    mode: string;
    training_samples: number;
    total_months: number;
  };
}

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const money = (n: number) => `${n < 0 ? '−' : ''}₹${Math.abs(Math.round(n)).toLocaleString('en-IN')}`;

const shortMonth = (ym: string) => {
  const [y, m] = ym.split('-');
  const names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const idx = Number(m) - 1;
  return names[idx] ? `${names[idx]} '${y.slice(2)}` : ym;
};

export default function Home() {
  const [active, setActive] = useState('Overview');
  const [range, setRange] = useState<'6m' | 'all'>('6m');
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState('All');
  const [showAll, setShowAll] = useState(false);

  const [analysis, setAnalysis] = useState<AnalysisData | null>(null);
  const [clusters, setClusters] = useState<ClusterData | null>(null);
  const [forecast, setForecast] = useState<ForecastData | null>(null);
  const [transactions, setTransactions] = useState<TransactionItem[]>([]);
  const [categories, setCategories] = useState<string[]>([]);
  const [txTotal, setTxTotal] = useState(0);

  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [uploadModalOpen, setUploadModalOpen] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [pdfPassword, setPdfPassword] = useState('');
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');

  const overviewRef = useRef<HTMLDivElement>(null);
  const analyticsRef = useRef<HTMLElement>(null);
  const clustersRef = useRef<HTMLElement>(null);
  const ledgerRef = useRef<HTMLElement>(null);

  const fetchTransactions = useCallback(async (search: string, cat: string, limit: number) => {
    const params = new URLSearchParams({ limit: String(limit) });
    if (search.trim()) params.set('search', search.trim());
    if (cat && cat !== 'All') params.set('category', cat);

    const res = await fetch(`${API_BASE}/api/transactions?${params.toString()}`);
    if (res.ok) {
      const data = await res.json();
      setTransactions(data.transactions || []);
      setCategories(data.categories || []);
      setTxTotal(data.total || 0);
    }
  }, []);

  const fetchData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [analysisRes, clustersRes, forecastRes] = await Promise.all([
        fetch(`${API_BASE}/api/analyze`),
        fetch(`${API_BASE}/api/clusters`),
        fetch(`${API_BASE}/api/forecast`),
      ]);

      if (analysisRes.status === 404) {
        setAnalysis(null);
        setClusters(null);
        setForecast(null);
        setTransactions([]);
        return;
      }

      if (!analysisRes.ok || !clustersRes.ok || !forecastRes.ok) {
        throw new Error('Failed to fetch analytics from backend API');
      }

      const [analysisData, clustersData, forecastData] = await Promise.all([
        analysisRes.json(),
        clustersRes.json(),
        forecastRes.json(),
      ]);

      setAnalysis(analysisData);
      setClusters(clustersData);
      setForecast(forecastData);
      await fetchTransactions('', 'All', 10);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to reach backend API');
    } finally {
      setLoading(false);
    }
  }, [fetchTransactions]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const handleNav = (label: string) => {
    setActive(label);
    if (label === 'Overview') overviewRef.current?.scrollIntoView({ behavior: 'smooth' });
    if (label === 'Analytics') analyticsRef.current?.scrollIntoView({ behavior: 'smooth' });
    if (label === 'AI Insights') clustersRef.current?.scrollIntoView({ behavior: 'smooth' });
    if (label === 'Transactions') ledgerRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const handleUploadSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) return;

    setUploading(true);
    setError('');

    try {
      const formData = new FormData();
      formData.append('file', selectedFile);
      if (pdfPassword.trim()) {
        formData.append('password', pdfPassword.trim());
      }

      const res = await fetch(`${API_BASE}/api/upload?auto_process=true`, {
        method: 'POST',
        body: formData,
      });

      const payload = await res.json();
      if (!res.ok) {
        throw new Error(payload.detail || 'Upload failed');
      }

      const p: UploadPipelineSummary | undefined = payload.pipeline;
      setNotice(
        p
          ? `Processed ${p.transactions_processed} transactions across ${p.months_aggregated} months (${p.clusters_created} clusters, model: ${p.forecast_model.mode}).`
          : `${selectedFile.name} uploaded and processed.`
      );
      setUploadModalOpen(false);
      setSelectedFile(null);
      setPdfPassword('');
      await fetchData();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed');
    } finally {
      setUploading(false);
    }
  };

  const exportReport = () => {
    if (!transactions.length) {
      setNotice('No transactions available to export.');
      return;
    }
    const header = 'date,merchant,description,category,amount\n';
    const rows = transactions
      .map(
        (t) =>
          `"${t.date}","${t.merchant.replace(/"/g, '""')}","${t.description.replace(/"/g, '""')}","${t.category}",${t.amount}`
      )
      .join('\n');
    const blob = new Blob([header + rows], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'finance-analyzer-report.csv';
    a.click();
    URL.revokeObjectURL(url);
    setNotice(`Exported ${transactions.length} transactions to finance-analyzer-report.csv`);
  };

  const spendingCategories = analysis?.breakdown.spending_by_category
    ? Object.entries(analysis.breakdown.spending_by_category).sort(([, a], [, b]) => b - a)
    : [];
  const totalOutflow = analysis ? Math.abs(analysis.summary.total_spent) : 1;
  const maxCategorySpend = spendingCategories.length ? spendingCategories[0][1] : 1;

  const monthlyEntries = analysis
    ? Object.entries(analysis.breakdown.by_month)
        .filter(([m]) => m !== 'NaT')
        .sort(([a], [b]) => a.localeCompare(b))
    : [];
  const visibleMonths = range === '6m' ? monthlyEntries.slice(-6) : monthlyEntries;
  const maxChartVal = Math.max(
    1,
    ...visibleMonths.map(([, v]) => Math.abs(v)),
    forecast ? Math.abs(forecast.forecast.predicted_next_month) : 0
  );

  const nav = [
    { label: 'Overview', icon: LayoutDashboard },
    { label: 'Transactions', icon: CreditCard },
    { label: 'Analytics', icon: Activity },
    { label: 'AI Insights', icon: Sparkles },
  ];

  if (loading) {
    return (
      <div className="app-shell flex items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <div className="h-9 w-9 animate-spin rounded-full border-2 border-[#2a3449] border-t-[#8d79ff]" />
          <p className="text-xs text-[#8c98ae]">Loading financial intelligence...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">
            <Activity size={19} />
          </div>
          <div>
            <b>finwise</b>
            <span>FINANCE INTELLIGENCE</span>
          </div>
        </div>

        <div className="workspace">
          <div className="avatar">K</div>
          <div>
            <b>Personal workspace</b>
            <small>ML Pipeline Active</small>
          </div>
          <ChevronDown size={15} />
        </div>

        <div className="nav-label">WORKSPACE</div>
        <nav>
          {nav.map((n) => (
            <button
              key={n.label}
              className={active === n.label ? 'nav-item active' : 'nav-item'}
              onClick={() => handleNav(n.label)}
            >
              <n.icon size={17} />
              {n.label}
              {n.label === 'AI Insights' && clusters && <i>{clusters.total_clusters}</i>}
            </button>
          ))}
        </nav>

        <div className="nav-label tools-label">MANAGE</div>
        <button className="nav-item" onClick={() => setUploadModalOpen(true)}>
          <FileUp size={17} />
          Import Statement
        </button>
        <button className="nav-item" onClick={exportReport}>
          <Wallet size={17} />
          Export CSV
        </button>

        <div className="sidebar-bottom">
          <div className="upgrade">
            <div className="upgrade-icon">
              <Sparkles size={17} />
            </div>
            <b>Automated ML Engine</b>
            <p>K-Means clustering & Ridge cash-flow forecasting retrain on every upload.</p>
            <button onClick={() => setUploadModalOpen(true)}>
              Upload new statement <ArrowUpRight size={13} />
            </button>
          </div>
          <button className="nav-item" onClick={fetchData}>
            <Settings2 size={17} />
            Refresh Data
          </button>
          <div className="profile">
            <div className="avatar">K</div>
            <div>
              <b>Kush</b>
              <small>Personal account</small>
            </div>
            <MoreHorizontal size={17} />
          </div>
        </div>
      </aside>

      <main className="main" ref={overviewRef}>
        <header className="topbar">
          <div className="crumb">
            <span>Workspace</span>
            <ChevronRight size={13} />
            <b>{active}</b>
          </div>
          <div className="top-actions">
            <div className="sync">
              <span />
              {analysis ? 'Backend synced' : 'Awaiting statement'}
            </div>
            <button className="icon-btn" title="Refresh" onClick={fetchData}>
              <RefreshCw size={15} />
            </button>
            <button
              className="icon-btn"
              title="Notifications"
              onClick={() => setNotice('All ML models and statement metrics are up to date.')}
            >
              <Bell size={16} />
            </button>
            <button
              className="help-btn"
              onClick={() =>
                setNotice(
                  'Supported formats: CSV, Excel (.xlsx/.xls), and PDF (including password-protected bank statements).'
                )
              }
            >
              <CircleHelp size={15} /> Help
            </button>
            <div className="avatar small">K</div>
          </div>
        </header>

        <div className="content">
          <div className="page-heading">
            <div>
              <div className="eyebrow">
                {analysis
                  ? `${analysis.summary.date_range.start} TO ${analysis.summary.date_range.end}`
                  : 'NO STATEMENT LOADED'}
                <span className="live-dot" />
                {analysis ? 'LIVE ML ANALYTICS' : 'READY FOR UPLOAD'}
              </div>
              <h1>Your financial overview</h1>
              <p>Bank statement parsing, K-Means behavioral clustering, and Ridge cash-flow forecasting.</p>
            </div>
            <div className="heading-actions">
              <button className="secondary-btn" onClick={exportReport}>
                <Download size={15} /> Export report
              </button>
              <button
                className="primary-btn"
                onClick={() => {
                  setError('');
                  setUploadModalOpen(true);
                }}
              >
                <FileUp size={16} /> Upload statement
              </button>
            </div>
          </div>

          {notice && (
            <div className="notice">
              <span>{notice}</span>
              <button onClick={() => setNotice('')}>
                <X size={15} />
              </button>
            </div>
          )}

          {error && !uploadModalOpen && (
            <div className="notice error">
              <span>
                {error} ({API_BASE})
              </span>
              <button onClick={() => setError('')}>
                <X size={15} />
              </button>
            </div>
          )}

          {!analysis ? (
            <section className="panel" style={{ padding: '42px 24px', textAlign: 'center' }}>
              <h2 style={{ fontSize: '16px', marginBottom: '8px' }}>No Bank Statement Processed Yet</h2>
              <p style={{ maxWidth: '460px', margin: '0 auto 18px', fontSize: '12px' }}>
                Upload a CSV, Excel (.xlsx/.xls), or PDF bank statement to clean transactions, extract UPI merchants,
                cluster spending patterns, and train the forecast model.
              </p>
              <button className="primary-btn" style={{ margin: '0 auto' }} onClick={() => setUploadModalOpen(true)}>
                <FileUp size={16} /> Upload statement
              </button>
            </section>
          ) : (
            <>
              {/* 4 Summary KPI Cards */}
              <div className="summary-row">
                <div className="summary-card">
                  <div className="card-top">
                    <span>Total transactions</span>
                    <span className="metric-icon">
                      <CreditCard size={16} />
                    </span>
                  </div>
                  <div className="metric">{analysis.summary.total_transactions.toLocaleString()}</div>
                  <div className="metric-foot">
                    <span className="muted">Across {analysis.summary.date_range.days} days</span>
                    <span className="trend neutral">Statement data</span>
                  </div>
                </div>

                <div className="summary-card">
                  <div className="card-top">
                    <span>Total outflow</span>
                    <span className="metric-icon red-bg">
                      <ArrowUpRight size={16} />
                    </span>
                  </div>
                  <div className="metric red">{money(Math.abs(analysis.summary.total_spent))}</div>
                  <div className="metric-foot">
                    <span className="muted">Cumulative debits</span>
                    <span className="trend down">Expenses</span>
                  </div>
                </div>

                <div className="summary-card">
                  <div className="card-top">
                    <span>Total inflow</span>
                    <span className="metric-icon green-bg">
                      <ArrowDownLeft size={16} />
                    </span>
                  </div>
                  <div className="metric green">{money(analysis.summary.total_received)}</div>
                  <div className="metric-foot">
                    <span className="muted">Cumulative credits</span>
                    <span className="trend up">Income</span>
                  </div>
                </div>

                <div className="summary-card">
                  <div className="card-top">
                    <span>Net cash flow</span>
                    <span className="metric-icon purple-bg">
                      <Activity size={16} />
                    </span>
                  </div>
                  <div className={`metric ${analysis.summary.net_flow >= 0 ? 'green' : 'red'}`}>
                    {money(analysis.summary.net_flow)}
                  </div>
                  <div className="metric-foot">
                    <span className="muted">
                      {analysis.summary.net_flow >= 0 ? 'Overall surplus' : 'Overall deficit'}
                    </span>
                    <span className={`trend ${analysis.summary.net_flow >= 0 ? 'up' : 'down'}`}>
                      {analysis.summary.net_flow >= 0 ? 'Healthy' : 'Needs attention'}
                    </span>
                  </div>
                </div>
              </div>

              {/* Monthly Cash Flow + Next Month Forecast */}
              <div className="grid-main">
                <section className="panel cash-panel">
                  <div className="panel-head">
                    <div>
                      <h2>Monthly cash flow</h2>
                      <p>Track income, expenses and your next-month ML projection</p>
                    </div>
                    <div className="panel-tools">
                      <div className="legend">
                        <span className="lg green-dot" />
                        Surplus
                        <span className="lg red-dot" />
                        Deficit
                        <span className="lg violet-dot" />
                        Forecast
                      </div>
                      <button
                        className="select-btn"
                        onClick={() => setRange(range === '6m' ? 'all' : '6m')}
                      >
                        {range === '6m' ? 'Last 6 months' : 'All months'}
                        <ChevronDown size={13} />
                      </button>
                    </div>
                  </div>

                  <div className="bar-chart">
                    {visibleMonths.map(([month, val]) => (
                      <div className="bar-col" key={month}>
                        <span className={val < 0 ? 'bar-value negative' : 'bar-value positive'}>
                          {money(val)}
                        </span>
                        <div className="bar-track">
                          <div
                            className={val < 0 ? 'bar negative' : 'bar positive'}
                            style={{ height: `${Math.max(7, (Math.abs(val) / maxChartVal) * 100)}%` }}
                          />
                        </div>
                        <span className="bar-label">{shortMonth(month)}</span>
                      </div>
                    ))}
                    {forecast && (
                      <div className="bar-col">
                        <span
                          className={
                            forecast.forecast.predicted_next_month < 0
                              ? 'bar-value negative'
                              : 'bar-value positive'
                          }
                        >
                          {money(forecast.forecast.predicted_next_month)}
                        </span>
                        <div className="bar-track">
                          <div
                            className="bar forecast-bar"
                            style={{
                              height: `${Math.max(
                                7,
                                (Math.abs(forecast.forecast.predicted_next_month) / maxChartVal) * 100
                              )}%`,
                            }}
                          />
                        </div>
                        <span className="bar-label">Next</span>
                      </div>
                    )}
                  </div>

                  <div className="chart-footer">
                    <span>
                      <span className="legend-line" />
                      Historical net cash flow
                    </span>
                    {forecast && (
                      <span>
                        Next month forecast{' '}
                        <b className={forecast.forecast.predicted_next_month >= 0 ? 'positive' : ''}>
                          {money(forecast.forecast.predicted_next_month)}
                        </b>
                      </span>
                    )}
                  </div>
                </section>

                {forecast && (
                  <section className="panel forecast-panel">
                    <div className="panel-head">
                      <div>
                        <h2>Next month forecast</h2>
                        <p>{forecast.model_info.type}</p>
                      </div>
                      <span className="confidence">● {forecast.model_info.confidence} confidence</span>
                    </div>
                    <div
                      className={`forecast-value ${
                        forecast.forecast.predicted_next_month >= 0 ? 'green' : 'red'
                      }`}
                    >
                      {money(forecast.forecast.predicted_next_month)}
                    </div>
                    <div className="forecast-status">
                      <span className={forecast.forecast.trend === 'surplus' ? 'surplus' : ''}>
                        {forecast.forecast.trend}
                      </span>
                      {forecast.forecast.interpretation}
                    </div>
                    <div className="forecast-divider" />
                    {forecast.forecast.range_low !== undefined &&
                      forecast.forecast.range_high !== undefined && (
                        <div className="forecast-detail">
                          <span>Expected range</span>
                          <b>
                            {money(forecast.forecast.range_low)} to {money(forecast.forecast.range_high)}
                          </b>
                        </div>
                      )}
                    {forecast.model_info.mae !== undefined && (
                      <div className="forecast-detail">
                        <span>In-sample MAE</span>
                        <b>{money(forecast.model_info.mae)}</b>
                      </div>
                    )}
                    <div className="forecast-detail">
                      <span>Lookback window</span>
                      <b>{forecast.model_info.lookback_months} months</b>
                    </div>
                  </section>
                )}
              </div>

              {/* Spending by Category + Top Merchants */}
              <div className="grid-secondary" ref={analyticsRef as React.RefObject<HTMLDivElement>}>
                <section className="panel">
                  <div className="panel-head">
                    <div>
                      <h2>Spending by category</h2>
                      <p>ML-assisted categorization across debit transactions</p>
                    </div>
                    <button
                      className="dots-btn"
                      onClick={() =>
                        setNotice('Categories combine keyword rules with TF-IDF Logistic Regression.')
                      }
                    >
                      <MoreHorizontal size={18} />
                    </button>
                  </div>
                  <div className="category-list">
                    {spendingCategories.map(([name, value]) => (
                      <div className="category-row" key={name}>
                        <div className="category-meta">
                          <span>{name}</span>
                          <b>
                            {money(value)}{' '}
                            <small>{((value / Math.max(1, totalOutflow)) * 100).toFixed(1)}%</small>
                          </b>
                        </div>
                        <div className="progress">
                          <span
                            style={{
                              width: `${Math.min(100, (value / Math.max(1, maxCategorySpend)) * 100)}%`,
                              background: '#8b78ff',
                            }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </section>

                <section className="panel">
                  <div className="panel-head">
                    <div>
                      <h2>Top merchants & payees</h2>
                      <p>Most frequent counterparties extracted from narration</p>
                    </div>
                    <button
                      className="dots-btn"
                      onClick={() => setNotice('Merchant rankings are ordered by transaction frequency.')}
                    >
                      <MoreHorizontal size={18} />
                    </button>
                  </div>
                  <div className="merchant-table">
                    <div className="merchant-head">
                      <span>Merchant</span>
                      <span>Transactions</span>
                      <span>Total spend</span>
                    </div>
                    {(analysis.merchant_details ||
                      Object.entries(analysis.top_merchants).map(([merchant, count]) => ({
                        merchant,
                        count,
                        total_spent: 0,
                      }))
                    ).map((m) => (
                      <div className="merchant-row" key={m.merchant}>
                        <span>{m.merchant}</span>
                        <span>{m.count}</span>
                        <b>{m.total_spent > 0 ? money(m.total_spent) : '—'}</b>
                      </div>
                    ))}
                  </div>
                </section>
              </div>

              {/* Behavioral Spending Clusters */}
              {clusters && (
                <section className="panel clusters-panel" ref={clustersRef}>
                  <div className="panel-head">
                    <div>
                      <h2>
                        Behavioral spending clusters <span className="method-tag">K-MEANS</span>
                      </h2>
                      <p>
                        {clusters.total_clusters} monthly spending regimes segmented by cash flow, volume, and
                        merchant diversity
                      </p>
                    </div>
                    <button className="text-btn" onClick={() => handleNav('Transactions')}>
                      View ledger <ArrowUpRight size={14} />
                    </button>
                  </div>
                  <div className="cluster-grid">
                    {Object.entries(clusters.clusters).map(([key, c]) => {
                      const positive = c.metrics.avg_net_flow >= 0;
                      return (
                        <div className="cluster-card" key={key}>
                          <div className="cluster-top">
                            <div>
                              <b>{c.label || key.replace('_', ' ').toUpperCase()}</b>
                              <small>{key.replace('_', ' ').toUpperCase()}</small>
                            </div>
                            <span>{c.count} mo</span>
                          </div>
                          <div className="cluster-period">
                            {c.months.map((m) => (
                              <i key={m}>{m}</i>
                            ))}
                          </div>
                          <div className="cluster-stats">
                            <span>Avg. net flow</span>
                            <b className={positive ? 'green' : 'red'}>
                              {positive ? '+' : ''}
                              {money(c.metrics.avg_net_flow)}
                            </b>
                            <span>Avg. transactions</span>
                            <b>{c.metrics.avg_transactions.toFixed(0)}</b>
                            <span>Debit/credit ratio</span>
                            <b>{c.metrics.debit_credit_ratio.toFixed(2)}</b>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </section>
              )}

              {/* Transaction Ledger */}
              <section className="panel ledger-panel" ref={ledgerRef}>
                <div className="panel-head ledger-title">
                  <div>
                    <h2>Transaction ledger</h2>
                    <p>
                      Showing {transactions.length} of {txTotal} cleaned transactions
                    </p>
                  </div>
                  <div className="ledger-controls">
                    <div className="search-box">
                      <Search size={15} />
                      <input
                        placeholder="Search merchant or narration..."
                        value={query}
                        onChange={(e) => {
                          const val = e.target.value;
                          setQuery(val);
                          fetchTransactions(val, category, showAll ? 100 : 10);
                        }}
                      />
                      {query && (
                        <button
                          onClick={() => {
                            setQuery('');
                            fetchTransactions('', category, showAll ? 100 : 10);
                          }}
                        >
                          <X size={13} />
                        </button>
                      )}
                    </div>
                    <div className="filter-select">
                      <Filter size={14} />
                      <select
                        value={category}
                        onChange={(e) => {
                          const val = e.target.value;
                          setCategory(val);
                          fetchTransactions(query, val, showAll ? 100 : 10);
                        }}
                      >
                        <option value="All">All categories</option>
                        {categories.map((c) => (
                          <option key={c} value={c}>
                            {c}
                          </option>
                        ))}
                      </select>
                      <ChevronDown size={13} />
                    </div>
                  </div>
                </div>

                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Date</th>
                        <th>Merchant / narration</th>
                        <th>Category</th>
                        <th className="amount-col">Amount</th>
                      </tr>
                    </thead>
                    <tbody>
                      {transactions.map((t, i) => (
                        <tr key={`${t.date}-${t.merchant}-${i}`}>
                          <td className="date-cell">{t.date}</td>
                          <td>
                            <div className="merchant-cell">
                              <span className="merchant-avatar">{t.merchant.slice(0, 1).toUpperCase()}</span>
                              <div>
                                <b>{t.merchant}</b>
                                <small>{t.description}</small>
                              </div>
                            </div>
                          </td>
                          <td>
                            <span className="category-pill">{t.category}</span>
                          </td>
                          <td className={t.amount > 0 ? 'amount positive' : 'amount'}>
                            {t.amount > 0 ? '+' : ''}
                            {money(t.amount)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  {transactions.length === 0 && (
                    <div className="empty-state">No transactions match your filters.</div>
                  )}
                </div>

                <div className="ledger-footer">
                  <span>Showing {transactions.length} results</span>
                  <div>
                    <button disabled>
                      <ChevronLeft size={15} />
                    </button>
                    <button className="page-current">1</button>
                    <button
                      onClick={() => {
                        const next = !showAll;
                        setShowAll(next);
                        fetchTransactions(query, category, next ? 100 : 10);
                      }}
                    >
                      {showAll ? 'Show less' : 'Show all'} <ChevronRight size={14} />
                    </button>
                  </div>
                </div>
              </section>
            </>
          )}

          <footer>
            <span>
              Finwise Finance Intelligence <b>•</b> FastAPI + Scikit-learn + Next.js
            </span>
            <span>
              <ShieldCheck size={13} /> Your financial data stays local & private
            </span>
          </footer>
        </div>
      </main>

      {/* Upload Statement Modal */}
      {uploadModalOpen && (
        <div className="modal-backdrop">
          <div className="modal-card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h3>Upload Bank Statement</h3>
              <button
                onClick={() => setUploadModalOpen(false)}
                style={{ border: 0, background: 'none', color: '#8c98ae' }}
              >
                <X size={16} />
              </button>
            </div>
            <p>
              Supports CSV, Excel (.xlsx, .xls), and PDF statements. Uploading automatically cleans transactions and
              retrains the ML models.
            </p>

            <form onSubmit={handleUploadSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <input
                type="file"
                accept=".csv,.xlsx,.xls,.pdf"
                onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
                className="modal-input"
                required
              />

              <div>
                <label style={{ display: 'block', fontSize: '11px', color: '#9ca8bc', marginBottom: '6px' }}>
                  PDF Password <span style={{ color: '#69758e' }}>(optional, if file is locked)</span>
                </label>
                <input
                  type="password"
                  value={pdfPassword}
                  onChange={(e) => setPdfPassword(e.target.value)}
                  placeholder="Enter statement password"
                  className="modal-input"
                />
              </div>

              {error && (
                <div className="notice error" style={{ marginBottom: 0 }}>
                  <span>{error}</span>
                </div>
              )}

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px', marginTop: '4px' }}>
                <button type="button" className="secondary-btn" onClick={() => setUploadModalOpen(false)}>
                  Cancel
                </button>
                <button type="submit" className="primary-btn" disabled={!selectedFile || uploading}>
                  <FileUp size={15} />
                  {uploading ? 'Processing & Training...' : 'Upload & Analyze'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
