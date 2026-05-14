"use client";
import type { Holding } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Table, TableHead, TableHeader, TableRow, TableBody, TableCell } from "@/components/ui/table";

export function HoldingsTable({ data, onDelete, onResync }: {
  data: Holding[];
  onDelete: (id: number) => void;
  onResync: (id: number) => void;
}) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>代码</TableHead><TableHead>名称</TableHead><TableHead>份额</TableHead>
          <TableHead>类型</TableHead><TableHead>主要行业</TableHead><TableHead>操作</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {data.map((h) => (
          <TableRow key={h.id}>
            <TableCell className="font-mono">{h.code}</TableCell>
            <TableCell>{h.name}</TableCell>
            <TableCell>{h.shares}</TableCell>
            <TableCell>{h.asset_type}</TableCell>
            <TableCell className="text-xs">
              {h.sector_breakdown
                ? Object.entries(h.sector_breakdown).slice(0, 3)
                    .map(([k, v]) => `${k} ${(v * 100).toFixed(0)}%`).join(" · ")
                : "—"}
            </TableCell>
            <TableCell className="space-x-2">
              <Button size="sm" variant="outline" onClick={() => onResync(h.id)}>同步</Button>
              <Button size="sm" variant="destructive" onClick={() => onDelete(h.id)}>删除</Button>
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
