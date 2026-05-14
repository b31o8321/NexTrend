"use client";
import { useQuery, useMutation, useQueryClient, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { HoldingsTable } from "@/components/holdings-table";
import { HoldingForm } from "@/components/holding-form";

const qc = new QueryClient();

function HoldingsView() {
  const queryClient = useQueryClient();
  const { data = [], isLoading } = useQuery({ queryKey: ["holdings"], queryFn: api.listHoldings });
  const create = useMutation({
    mutationFn: ({ code, shares }: { code: string; shares: number }) => api.createHolding(code, shares),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["holdings"] }),
  });
  const del = useMutation({
    mutationFn: (id: number) => api.deleteHolding(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["holdings"] }),
  });
  const resync = useMutation({
    mutationFn: (id: number) => api.resyncHolding(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["holdings"] }),
  });

  return (
    <div className="space-y-6 max-w-5xl mx-auto p-6">
      <h1 className="text-2xl font-semibold">持仓管理</h1>
      <HoldingForm onSubmit={async (code, shares) => { await create.mutateAsync({ code, shares }); }} />
      {isLoading ? <p>加载中…</p> :
        <HoldingsTable data={data} onDelete={(id) => del.mutate(id)} onResync={(id) => resync.mutate(id)} />}
    </div>
  );
}

export default function Page() {
  return <QueryClientProvider client={qc}><HoldingsView /></QueryClientProvider>;
}
