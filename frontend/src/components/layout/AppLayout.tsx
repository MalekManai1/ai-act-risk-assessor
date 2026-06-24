import { Link, Outlet } from "react-router-dom";

export function AppLayout() {
  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="header-inner">
          <Link to="/" className="brand">
            AI Act Compliance Analyzer — EY MVP
          </Link>
          <nav className="nav-links">
            <Link to="/">Home</Link>
            <Link to="/assessments/new">New Assessment</Link>
          </nav>
        </div>
      </header>
      <main className="app-main">
        <Outlet />
      </main>
      <footer className="app-footer">
        <p>Decision-support prototype — not legal advice.</p>
      </footer>
    </div>
  );
}
