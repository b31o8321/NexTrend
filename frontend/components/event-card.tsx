import type { Event } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

const CATEGORY_LABEL: Record<string, string> = {
  policy: "政策", central_bank: "央行", geopolitics: "地缘",
  industry: "行业", company: "公司", macro_data: "宏观数据", breaking: "突发",
};

export function EventCard({ e }: { e: Event }) {
  return (
    <Card>
      <CardHeader className="space-y-1">
        <div className="flex justify-between text-xs text-muted-foreground">
          <span>{CATEGORY_LABEL[e.category] ?? e.category}</span>
          <span>宏观 {e.macro_score.toFixed(1)} · 持仓 {e.personal_score.toFixed(1)}</span>
        </div>
        <CardTitle className="text-base">{e.title}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-2 text-sm">
        <p>{e.summary}</p>
        {e.impact_analysis && (
          <div className="rounded bg-muted/50 p-3 text-xs">
            <p className="font-medium mb-1">持仓影响</p>
            <p>{e.impact_analysis}</p>
          </div>
        )}
        <p className="text-xs text-muted-foreground">{new Date(e.first_seen_at).toLocaleString("zh-CN")}</p>
      </CardContent>
    </Card>
  );
}
