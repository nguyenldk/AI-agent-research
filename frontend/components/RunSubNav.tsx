"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

type Props = { runId: string; isPhase2: boolean };

export function RunSubNav({ runId, isPhase2 }: Props) {
  const pathname = usePathname();
  const base = `/runs/${runId}`;

  const links = [
    { href: base, label: "Overview" },
    { href: `${base}/evidence`, label: "Evidence" },
    ...(isPhase2
      ? [
          { href: `${base}/ranked`, label: "Ranked" },
          { href: `${base}/formulas`, label: "Formulas" },
          { href: `${base}/dossiers`, label: "Dossiers" },
          { href: `${base}/report`, label: "Report" },
        ]
      : []),
  ];

  return (
    <nav className="subnav" aria-label="Run sections">
      {links.map((link) => (
        <Link
          key={link.href}
          href={link.href}
          className={pathname === link.href ? "active" : undefined}
        >
          {link.label}
        </Link>
      ))}
    </nav>
  );
}
