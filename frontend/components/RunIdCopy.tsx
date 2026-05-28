"use client";

import { useState } from "react";

type Props = { runId: string };

export function RunIdCopy({ runId }: Props) {
  const [copied, setCopied] = useState(false);

  async function copy() {
    try {
      await navigator.clipboard.writeText(runId);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  }

  return (
    <div className="run-id-row">
      <span>{runId}</span>
      <button type="button" className="btn btn-secondary" onClick={copy}>
        {copied ? "Copied" : "Copy run ID"}
      </button>
    </div>
  );
}
