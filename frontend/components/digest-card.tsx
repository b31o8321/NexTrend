import Link from "next/link";
import type { Digest } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function DigestCard({ d }: { d: Digest }) {
  const firstLine = d.content_md.split("\n").find((l) => l.trim()) ?? d.date;
  return (
    <Link href={`/digests/${d.id}`}>
      <Card className="hover:bg-muted/40 transition-colors">
        <CardHeader><CardTitle>{d.date}</CardTitle></CardHeader>
        <CardContent className="text-sm text-muted-foreground">{firstLine.replace(/^#+\s*/, "")}</CardContent>
      </Card>
    </Link>
  );
}
