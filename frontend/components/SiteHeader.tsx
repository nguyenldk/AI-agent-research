import Link from "next/link";

export function SiteHeader() {
  return (
    <header className="site-header">
      <div className="site-header-inner">
        <p className="site-title">Fasting Drink Research</p>
        <nav className="site-nav" aria-label="Main">
          <Link href="/">Overview</Link>
          <Link href="/runs">Runs</Link>
        </nav>
        <span className="badge">MOCK MODE</span>
      </div>
    </header>
  );
}
