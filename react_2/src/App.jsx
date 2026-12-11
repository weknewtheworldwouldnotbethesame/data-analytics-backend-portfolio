import React, { useState } from 'react';

const initialJobs = [
  { id: 'PD-1041', name: 'Order fulfillment events', source: 'PostgreSQL', rows: 24800, status: 'Ready' },
  { id: 'PD-1042', name: 'Customer retention cohorts', source: 'CSV upload', rows: 8600, status: 'Queued' },
  { id: 'PD-1043', name: 'Warehouse inventory snapshot', source: 'REST API', rows: 12350, status: 'Needs review' },
];
const statuses = ['All jobs', 'Queued', 'Ready', 'Needs review'];
const sources = ['PostgreSQL', 'REST API', 'CSV upload'];
const number = new Intl.NumberFormat('en-US');

function EmptyState({ filtered, onReset }) {
  return <div className="empty-state">
    <span className="empty-icon" aria-hidden="true">≡</span>
    <h3>{filtered ? 'No matching pipelines' : 'Your workspace is clear'}</h3>
    <p>{filtered ? 'Try another search or clear your filters to see all jobs.' : 'Add your first ingestion job using the form to start tracking data.'}</p>
    {filtered && <button className="secondary" onClick={onReset}>Clear filters</button>}
  </div>;
}

function JobCard({ job, onStatusChange, onRemove }) {
  return <article className="job-card">
    <div className="job-top"><span className="job-id">{job.id}</span><span className={`badge ${job.status.toLowerCase().replaceAll(' ', '-')}`}>{job.status}</span></div>
    <h3>{job.name}</h3>
    <div className="job-details"><span>{job.source}</span><span>{number.format(job.rows)} rows</span></div>
    {job.status === 'Needs review' && <p className="review-note">Review source mappings before marking this job ready.</p>}
    <div className="job-actions">
      <label className="sr-only" htmlFor={`status-${job.id}`}>Status for {job.name}</label>
      <select id={`status-${job.id}`} value={job.status} onChange={event => onStatusChange(job.id, event.target.value)}>
        {statuses.slice(1).map(status => <option key={status}>{status}</option>)}
      </select>
      <button className="text-button" onClick={() => onRemove(job.id)} aria-label={`Remove ${job.name}`}>Remove <span aria-hidden="true">↗</span></button>
    </div>
  </article>;
}

export default function App() {
  const [jobs, setJobs] = useState(initialJobs);
  const [search, setSearch] = useState('');
  const [filter, setFilter] = useState('All jobs');
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');
  const [form, setForm] = useState({ name: '', source: 'PostgreSQL', rows: '' });
  const filtered = search.trim() !== '' || filter !== 'All jobs';
  const visibleJobs = jobs.filter(job =>
    (filter === 'All jobs' || job.status === filter) &&
    `${job.name} ${job.source} ${job.id}`.toLowerCase().includes(search.trim().toLowerCase())
  );
  const ready = jobs.filter(job => job.status === 'Ready').length;
  const review = jobs.filter(job => job.status === 'Needs review').length;
  const totalRows = jobs.reduce((total, job) => total + job.rows, 0);

  function addJob(event) {
    event.preventDefault();
    const name = form.name.trim();
    const rows = Number(form.rows);
    if (!name || form.rows.trim() === '' || !Number.isSafeInteger(rows) || rows < 1 || rows > 1000000000) {
      setError('Enter a pipeline name and a whole row count from 1 to 1,000,000,000.');
      return;
    }
    setJobs(previous => [...previous, { id: `PD-${crypto.randomUUID().slice(0, 8).toUpperCase()}`, name, source: form.source, rows, status: 'Queued' }]);
    setForm({ name: '', source: 'PostgreSQL', rows: '' });
    setError('');
    setSearch('');
    setFilter('All jobs');
    setNotice(`${name} added to the queue.`);
  }

  function changeStatus(id, status) {
    setJobs(previous => previous.map(job => job.id === id ? { ...job, status } : job));
    setNotice(`Pipeline status updated to ${status.toLowerCase()}.`);
  }

  function removeJob(id) {
    setJobs(previous => previous.filter(job => job.id !== id));
    setNotice('Pipeline removed from the workspace.');
  }

  return <div className="app-shell">
    <header className="site-header"><a className="brand" href="./"><span className="brand-mark" aria-hidden="true">▥</span> Pipeline Desk</a><span className="header-label">ANALYTICS / OPERATIONS</span><span className="workspace-pill"><span aria-hidden="true">●</span> Local workspace</span></header>
    <main>
      <section className="hero"><div><p className="eyebrow">DATA IN MOTION, CLARITY IN VIEW</p><h1>A clearer path<br />from source to insight.</h1><p className="hero-copy">Organize ingestion jobs, track readiness, and keep your analytics workflow moving.</p></div><div className="hero-aside"><span className="flow-label">YOUR DATA FLOW</span><div className="flow"><span>01 / Ingest</span><span aria-hidden="true">↓</span><span>02 / Validate</span><span aria-hidden="true">↓</span><span>03 / Analyze</span></div></div></section>
      <section className="metrics" aria-label="Workspace overview">
        {[['Active jobs', jobs.length, 'Pipelines in this workspace'], ['Rows tracked', number.format(totalRows), 'Across all data sources'], ['Ready for analytics', ready, 'Validated and ready to use'], ['Needs attention', review, 'Source mappings to review']].map(([label, value, caption]) => <article className="metric" key={label}><p>{label}</p><strong>{value}</strong><small>{caption}</small></article>)}
      </section>
      <div className="workspace-grid">
        <section className="pipeline-section" aria-labelledby="pipeline-heading">
          <div className="section-heading"><div><p className="eyebrow">THE WORKSPACE</p><h2 id="pipeline-heading">Ingestion pipelines</h2></div><span className="count">{visibleJobs.length} of {jobs.length} jobs</span></div>
          <div className="filters"><div className="search-field"><label className="sr-only" htmlFor="search">Search pipelines</label><input id="search" type="search" placeholder="Search by pipeline, source, or ID…" value={search} onChange={event => setSearch(event.target.value)} /></div><label className="sr-only" htmlFor="filter">Filter by status</label><select id="filter" value={filter} onChange={event => setFilter(event.target.value)}>{statuses.map(status => <option key={status}>{status}</option>)}</select></div>
          <p className="notice" role="status">{notice}</p>
          {visibleJobs.length === 0 ? <EmptyState filtered={filtered} onReset={() => { setSearch(''); setFilter('All jobs'); }} /> : <div className="job-list">{visibleJobs.map(job => <JobCard key={job.id} job={job} onStatusChange={changeStatus} onRemove={removeJob} />)}</div>}
        </section>
        <aside className="create-panel"><p className="eyebrow">START SOMETHING USEFUL</p><h2>New ingestion job</h2><p className="panel-copy">Give your next dataset a place in the pipeline.</p>
          <form onSubmit={addJob}>
            <label htmlFor="name">Pipeline name</label><input id="name" required maxLength={80} placeholder="e.g. Weekly revenue rollup" value={form.name} onChange={event => setForm({ ...form, name: event.target.value })} />
            <label htmlFor="source">Data source</label><select id="source" value={form.source} onChange={event => setForm({ ...form, source: event.target.value })}>{sources.map(source => <option key={source}>{source}</option>)}</select>
            <label htmlFor="rows">Expected rows</label><input id="rows" type="number" required min="1" max="1000000000" step="1" placeholder="e.g. 12500" value={form.rows} onChange={event => setForm({ ...form, rows: event.target.value })} />
            {error && <p className="form-error" role="alert">{error}</p>}
            <button className="primary" type="submit">Add to queue <span aria-hidden="true">↗</span></button>
          </form>
          <div className="panel-note"><strong>A focused frontend workspace.</strong><p>Jobs stay in this session. Refreshing restores the starting data. Source selections are descriptive; no live backend is connected.</p></div>
        </aside>
      </div>
    </main>
    <footer><span>PIPELINE DESK</span><span>Data analytics & backend portfolio · React 02</span></footer>
  </div>;
}
