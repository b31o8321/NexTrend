"use client";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

export function HoldingForm({ onSubmit }: { onSubmit: (code: string, shares: number) => Promise<void> }) {
  const [code, setCode] = useState("");
  const [shares, setShares] = useState("");
  const [busy, setBusy] = useState(false);
  return (
    <form
      className="flex gap-3 items-end"
      onSubmit={async (e) => {
        e.preventDefault();
        setBusy(true);
        try {
          await onSubmit(code.trim(), parseFloat(shares) || 0);
          setCode(""); setShares("");
        } finally { setBusy(false); }
      }}
    >
      <div className="grid gap-1.5">
        <Label htmlFor="code">代码</Label>
        <Input id="code" placeholder="如 510300" value={code} onChange={(e) => setCode(e.target.value)} required />
      </div>
      <div className="grid gap-1.5">
        <Label htmlFor="shares">份额</Label>
        <Input id="shares" type="number" step="0.01" value={shares} onChange={(e) => setShares(e.target.value)} />
      </div>
      <Button type="submit" disabled={busy}>{busy ? "添加中…" : "添加"}</Button>
    </form>
  );
}
